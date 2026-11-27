"""#142 (DEL-02-02 follow-up): the worker runtime entrypoint `python -m app.worker`.

Offline and synthetic only: injected components stand in for the database client (#168), the
provider factory (#99) and the attempt watchdog (#167). No MongoDB, AWS or provider call is made.
"""

import logging
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from app import worker
from app.worker import (
    EXIT_CONFIG,
    EXIT_DISABLED,
    EXIT_RETRY,
    WorkerComponents,
    main,
    run_loop,
)
from app.worker_policy import INITIAL_MVP_POLICY
from tests.application_support import synthetic_settings

SECRET_URI = "mongodb://synthetic-user:synthetic-password@db.example.test/hiretrack"


def enabled_settings(**overrides):
    values = {
        "worker_enabled": True,
        "s3_region": "eu-north-1",
        "s3_resume_bucket": "synthetic-private-bucket",
    }
    values.update(overrides)
    return synthetic_settings(**values)


class Recorder:
    """Injected components that record what the entrypoint built and called."""

    def __init__(self, *, provider_error=None, database_error=None, watchdog_error=None):
        self.provider_error = provider_error
        self.database_error = database_error
        self.watchdog_error = watchdog_error
        self.closed = False
        self.watchdogs = []

    def open_database(self, settings):
        if self.database_error is not None:
            raise self.database_error
        recorder = self

        class Client:
            def close(self):
                recorder.closed = True

        return Client(), "synthetic-db"

    def build_provider(self, settings):
        if self.provider_error is not None:
            raise self.provider_error
        return "synthetic-provider"

    def make_watchdog(self):
        recorder = self

        class Watchdog:
            def ensure_ready(self):
                if recorder.watchdog_error is not None:
                    raise recorder.watchdog_error

        watchdog = Watchdog()
        self.watchdogs.append(watchdog)
        return watchdog

    def components(self, *, watchdog=True):
        return WorkerComponents(
            open_database=self.open_database,
            build_provider=self.build_provider,
            make_watchdog=self.make_watchdog if watchdog else None,
        )


class Process:
    """Stands in for process_one_assessment; scripted results, stop after the script ends."""

    def __init__(self, stop, results):
        self.stop = stop
        self.results = list(results)
        self.calls = []

    def __call__(self, db, store, provider, **kwargs):
        self.calls.append((db, store, provider, kwargs))
        if not self.results:
            self.stop.set()
            return None
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result


@pytest.fixture
def store(monkeypatch):
    built = []

    def fake_store(settings):
        built.append(settings)
        return "synthetic-store"

    monkeypatch.setattr(worker, "configured_resume_store", fake_store)
    return built


def run_main(settings, recorder, *, components=..., process=None, stop=None):
    stop = stop or threading.Event()
    return main(
        settings=settings,
        components=recorder.components() if components is ... else components,
        stop=stop,
        install_signals=False,
        process=process or Process(stop, []),
    )


# --- fail closed before any claim -------------------------------------------------------------


def test_disabled_by_default_exits_zero_without_building_anything(store, caplog):
    caplog.set_level(logging.INFO)
    recorder = Recorder()
    process = Process(threading.Event(), [])
    settings = synthetic_settings()
    assert settings.worker_enabled is False
    assert run_main(settings, recorder, process=process) == EXIT_DISABLED == 0
    assert process.calls == [] and store == [] and recorder.watchdogs == []
    assert "disabled" in caplog.text


@pytest.mark.parametrize(
    ("overrides", "missing"),
    [
        ({"mongodb_uri": None}, "MONGODB_URI"),
        ({"s3_region": None, "s3_resume_bucket": None}, "S3_REGION, S3_RESUME_BUCKET"),
    ],
)
def test_missing_configuration_names_only_the_setting(store, caplog, overrides, missing):
    process = Process(threading.Event(), [])
    assert run_main(enabled_settings(**overrides), Recorder(), process=process) == EXIT_CONFIG == 78
    assert process.calls == []
    assert missing in caplog.text
    assert "synthetic-password" not in caplog.text


def test_half_configured_storage_fails_closed(store, caplog):
    process = Process(threading.Event(), [])
    assert run_main(enabled_settings(s3_resume_bucket=None), Recorder(), process=process) == EXIT_CONFIG
    assert process.calls == [] and store == []


def test_without_runtime_components_a_real_start_fails_closed(store, caplog, monkeypatch):
    monkeypatch.setattr(worker, "default_components", lambda: None)
    process = Process(threading.Event(), [])
    assert run_main(enabled_settings(), Recorder(), components=None, process=process) == EXIT_CONFIG
    assert process.calls == []
    assert "components" in caplog.text


def test_unavailable_storage_fails_closed(monkeypatch, caplog):
    monkeypatch.setattr(worker, "configured_resume_store", lambda settings: None)
    process = Process(threading.Event(), [])
    assert run_main(enabled_settings(), Recorder(), process=process) == EXIT_CONFIG
    assert process.calls == []


@pytest.mark.parametrize(
    "recorder",
    [
        Recorder(provider_error=ValueError(f"key for {SECRET_URI}")),
        Recorder(watchdog_error=RuntimeError(f"pid 1 {SECRET_URI}")),
        Recorder(database_error=ValueError(f"bad uri {SECRET_URI}")),
    ],
    ids=["provider", "watchdog", "database"],
)
def test_component_failures_fail_closed_without_leaking(store, caplog, recorder):
    process = Process(threading.Event(), [])
    assert run_main(enabled_settings(mongodb_uri=SECRET_URI), recorder, process=process) == EXIT_CONFIG
    assert process.calls == []
    assert "synthetic-password" not in caplog.text and SECRET_URI not in caplog.text


def test_watchdog_is_checked_before_the_database_is_opened(store):
    recorder = Recorder(watchdog_error=RuntimeError("SIGALRM handler installed"))
    opened = []
    recorder.open_database = lambda settings: opened.append(settings)
    assert run_main(enabled_settings(), recorder) == EXIT_CONFIG
    assert opened == []


# --- the claim loop ---------------------------------------------------------------------------


def test_runs_only_the_assessment_worker_with_the_unchanged_policy(store):
    recorder = Recorder()
    stop = threading.Event()
    result = {"application_id": "app-1", "run_id": "run-1", "processing_status": "completed",
              "assessment_id": "a-1", "committed": True}
    process = Process(stop, [result])
    assert run_main(enabled_settings(), recorder, process=process, stop=stop) == 0
    db, built_store, provider, kwargs = process.calls[0]
    assert (db, built_store, provider) == ("synthetic-db", "synthetic-store", "synthetic-provider")
    assert kwargs["policy"] is INITIAL_MVP_POLICY
    assert kwargs["real_data"] is False
    assert kwargs["watchdog"] is recorder.watchdogs[0]
    assert "embedder" not in kwargs
    assert recorder.closed is True


def test_passes_provider_embed_when_callable(store):
    class EmbeddingProvider:
        def embed(self, profile):
            return [0.1]

    provider = EmbeddingProvider()
    recorder = Recorder()
    recorder.build_provider = lambda settings: provider
    stop = threading.Event()
    process = Process(stop, [None])
    assert run_main(enabled_settings(), recorder, process=process, stop=stop) == 0
    _, _, received_provider, kwargs = process.calls[0]
    assert received_provider is provider
    assert kwargs["embedder"] == provider.embed


def test_omits_embedder_when_provider_embed_is_not_callable(store):
    class NonCallableEmbedProvider:
        embed = "not-callable"

    provider = NonCallableEmbedProvider()
    recorder = Recorder()
    recorder.build_provider = lambda settings: provider
    stop = threading.Event()
    process = Process(stop, [None])
    assert run_main(enabled_settings(), recorder, process=process, stop=stop) == 0
    assert "embedder" not in process.calls[0][3]


def test_watchdog_is_not_passed_when_none_is_configured(store):
    recorder = Recorder()
    stop = threading.Event()
    process = Process(stop, [None])
    assert run_main(enabled_settings(), recorder, components=recorder.components(watchdog=False),
                    process=process, stop=stop) == 0
    assert "watchdog" not in process.calls[0][3]


def test_idle_waits_on_the_stop_event_and_stops_at_once():
    stop = threading.Event()
    waits = []

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            waits.append(seconds)
            stop.set()  # SIGTERM arrives while idle
            return True

    process = Process(stop, [None, None])
    code = run_loop("db", "store", "provider", stop=Stop(), policy=INITIAL_MVP_POLICY,
                    poll_seconds=7.0, process=process)
    assert code == 0
    assert waits == [7.0] and len(process.calls) == 1


def test_stop_during_an_attempt_finishes_it_and_claims_nothing_more():
    stop = threading.Event()
    calls = []

    def process(db, store, provider, **kwargs):
        calls.append(1)
        stop.set()  # SIGTERM arrives while the attempt runs; the attempt still completes
        return {"application_id": "a", "run_id": "r", "processing_status": "completed",
                "assessment_id": None, "committed": True}

    assert run_loop("db", "store", "provider", stop=stop, policy=INITIAL_MVP_POLICY,
                    poll_seconds=1.0, process=process) == 0
    assert calls == [1]


def test_attempt_errors_back_off_and_exit_for_restart_after_repeated_failures(caplog):
    stop = threading.Event()
    waits = []

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            waits.append(seconds)
            return False

    failure = RuntimeError(f"driver detail {SECRET_URI}")
    process = Process(stop, [failure] * 10)
    code = run_loop("db", "store", "provider", stop=Stop(), policy=INITIAL_MVP_POLICY,
                    poll_seconds=1.0, process=process, max_consecutive_failures=3,
                    failure_backoff_seconds=2.0)
    assert code == EXIT_RETRY == 75
    assert len(process.calls) == 3 and waits == [2.0, 2.0]
    assert "RuntimeError" in caplog.text
    assert SECRET_URI not in caplog.text and "driver detail" not in caplog.text


def test_a_success_resets_the_failure_count():
    stop = threading.Event()

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            return False

    ok = {"application_id": "a", "run_id": "r", "processing_status": "completed",
          "assessment_id": None, "committed": True}
    process = Process(stop, [RuntimeError(), RuntimeError(), ok, RuntimeError(), RuntimeError()])
    assert run_loop("db", "store", "provider", stop=Stop(), policy=INITIAL_MVP_POLICY,
                    poll_seconds=1.0, process=process, max_consecutive_failures=3,
                    failure_backoff_seconds=0.0) == 0
    assert len(process.calls) == 6


def test_attempt_log_has_identifiers_and_status_only(caplog):
    caplog.set_level(logging.INFO)
    stop = threading.Event()
    process = Process(stop, [{"application_id": "app-9", "run_id": "run-9",
                              "processing_status": "uncertain", "assessment_id": "x",
                              "committed": False, "profile": "candidate free text"}])
    run_loop("db", "store", "provider", stop=stop, policy=INITIAL_MVP_POLICY,
             poll_seconds=1.0, process=process)
    assert "app-9" in caplog.text and "run-9" in caplog.text and "uncertain" in caplog.text
    assert "candidate free text" not in caplog.text


def test_sigterm_during_the_expired_claim_scan_writes_no_new_lease():
    """A real SIGTERM while the claim path closes expired leases: no new claim is submitted."""
    from datetime import UTC, datetime, timedelta

    import mongomock

    from app.ai.provider import MockProvider
    from app.ai.schemas import CandidateProfile
    from app.assessment_worker import process_one_assessment

    now = datetime.now(UTC)
    db = mongomock.MongoClient(tz_aware=True)["synthetic"]
    resume = {"object_key": "synthetic/key", "verified_at": now, "attempt": 1}
    db.applications.insert_many([
        {"_id": "app-expired", "resume": {**resume, "processing_status": "processing",
                                          "lease_id": "old", "lease_expires_at": now - timedelta(minutes=1)}},
        {"_id": "app-pending", "resume": {**resume, "processing_status": "pending", "attempt": 0}},
    ])

    class Applications:
        """Delivers SIGTERM inside the expired-claim scan and records claim writes."""

        def __init__(self, inner):
            self.inner = inner
            self.claims = []

        def find(self, *args, **kwargs):
            signal.raise_signal(signal.SIGTERM)
            return self.inner.find(*args, **kwargs)

        def find_one_and_update(self, *args, **kwargs):
            self.claims.append(args)
            return self.inner.find_one_and_update(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.inner, name)

    class Db:
        applications = Applications(db.applications)

    stop = worker.StopFlag()
    previous = {signum: signal.getsignal(signum) for signum in (signal.SIGTERM, signal.SIGINT)}
    worker.install_stop_handlers(stop)
    try:
        code = run_loop(Db(), "synthetic-store", MockProvider(CandidateProfile(
                            skills=["python"], experience=[], education=[], total_experience_years=1)),
                        stop=stop, policy=INITIAL_MVP_POLICY, poll_seconds=0.01,
                        process=process_one_assessment)
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)

    assert code == EXIT_DISABLED and stop.is_set()
    assert Db.applications.claims == []
    pending = db.applications.find_one({"_id": "app-pending"})["resume"]
    assert pending["processing_status"] == "pending" and pending["attempt"] == 0
    # The scan itself still closes the expired lease.
    assert db.applications.find_one({"_id": "app-expired"})["resume"]["processing_status"] == "failed"


def test_sigterm_during_claim_preparation_writes_no_new_lease(monkeypatch):
    """A real SIGTERM while the lease ID is generated: the claim is not submitted."""
    from datetime import UTC, datetime

    import mongomock

    from app import resume_processing
    from app.ai.provider import MockProvider
    from app.ai.schemas import CandidateProfile
    from app.assessment_worker import process_one_assessment

    now = datetime.now(UTC)
    db = mongomock.MongoClient(tz_aware=True)["synthetic"]
    db.applications.insert_one({"_id": "app-pending", "resume": {
        "object_key": "synthetic/key", "verified_at": now, "attempt": 0, "processing_status": "pending",
    }})
    token_hex = resume_processing.secrets.token_hex

    def token_hex_with_sigterm(nbytes):
        signal.raise_signal(signal.SIGTERM)
        return token_hex(nbytes)

    monkeypatch.setattr(resume_processing.secrets, "token_hex", token_hex_with_sigterm)

    class Applications:
        """Records claim writes."""

        def __init__(self, inner):
            self.inner = inner
            self.claims = []

        def find_one_and_update(self, *args, **kwargs):
            self.claims.append(args)
            return self.inner.find_one_and_update(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.inner, name)

    class Db:
        applications = Applications(db.applications)

    stop = worker.StopFlag()
    previous = {signum: signal.getsignal(signum) for signum in (signal.SIGTERM, signal.SIGINT)}
    worker.install_stop_handlers(stop)
    try:
        code = run_loop(Db(), "synthetic-store", MockProvider(CandidateProfile(
                            skills=["python"], experience=[], education=[], total_experience_years=1)),
                        stop=stop, policy=INITIAL_MVP_POLICY, poll_seconds=0.01,
                        process=process_one_assessment)
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)

    assert code == EXIT_DISABLED and stop.is_set()
    assert Db.applications.claims == []
    pending = db.applications.find_one({"_id": "app-pending"})["resume"]
    assert pending["processing_status"] == "pending" and pending["attempt"] == 0
    assert "lease_id" not in pending


# --- cooldown after a provider failure (#142) ------------------------------------------------


def _finished(status, anomaly=None, committed=True):
    result = {"application_id": "a", "run_id": "r", "processing_status": status,
              "assessment_id": None, "committed": committed}
    if anomaly is not None:
        result["anomaly_code"] = anomaly
    return result


def _waits_for(results, **options):
    """The cooldown waits of a loop that processes `results` and stops when they run out (idle polls left out)."""

    stop = threading.Event()
    waits = []

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            waits.append(seconds)
            return False

    process = Process(stop, list(results))
    assert run_loop("db", "store", "provider", stop=Stop(), policy=INITIAL_MVP_POLICY,
                    poll_seconds=1.0, process=process, **options) == 0
    return [seconds for seconds in waits if seconds != 1.0], process


@pytest.mark.parametrize("anomaly", ["PROVIDER_ERROR", "PROVIDER_TIMEOUT"])
def test_a_provider_failure_waits_before_the_next_claim(anomaly):
    waits, process = _waits_for([_finished("failed", anomaly), _finished("completed")])
    assert waits == [60.0]
    assert len(process.calls) == 3  # both jobs and the empty claim: the loop goes on after the wait


def test_repeated_provider_failures_wait_longer_up_to_the_limit():
    waits, _ = _waits_for([_finished("failed", "PROVIDER_ERROR")] * 6)
    assert waits == [60.0, 120.0, 240.0, 300.0, 300.0, 300.0]


@pytest.mark.parametrize(
    "answered",
    [_finished("completed"), _finished("uncertain", "LOW_CONFIDENCE"), _finished("failed", "SCHEMA_MISMATCH")],
    ids=["completed", "uncertain", "schema-mismatch"],
)
def test_an_answer_from_the_provider_resets_the_cooldown(answered):
    failure = _finished("failed", "PROVIDER_ERROR")
    waits, _ = _waits_for([failure, failure, answered, failure])
    assert waits == [60.0, 120.0, 60.0]


@pytest.mark.parametrize(
    "unrelated",
    [
        _finished("failed", "PDF_CORRUPT"),
        _finished("failed", "PROCESSING_INTERRUPTED"),
        _finished("processing", committed=False),  # the lease was lost
        None,  # nothing to claim
    ],
    ids=["pdf", "interrupted", "lease-lost", "idle"],
)
def test_a_job_that_says_nothing_about_the_provider_neither_waits_longer_nor_resets(unrelated):
    failure = _finished("failed", "PROVIDER_ERROR")
    waits, _ = _waits_for([failure, unrelated, failure])
    assert waits == [60.0, 120.0]


def test_a_provider_failure_that_published_nothing_still_cools_down():
    waits, _ = _waits_for([_finished("failed", "PROVIDER_TIMEOUT", committed=False)])
    assert waits == [60.0]


def test_the_cooldown_values_are_configurable_for_the_loop():
    failure = _finished("failed", "PROVIDER_ERROR")
    waits, _ = _waits_for([failure] * 3, provider_cooldown_seconds=2.0, max_provider_cooldown_seconds=3.0)
    assert waits == [2.0, 3.0, 3.0]


def test_a_stop_during_the_cooldown_claims_nothing_more():
    stop = threading.Event()

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            stop.set()  # SIGTERM arrives during the cooldown
            return True

    process = Process(stop, [_finished("failed", "PROVIDER_ERROR"), _finished("completed")])
    assert run_loop("db", "store", "provider", stop=Stop(), policy=INITIAL_MVP_POLICY,
                    poll_seconds=1.0, process=process) == 0
    assert len(process.calls) == 1


def test_the_cooldown_is_logged_with_the_code_and_the_seconds(caplog):
    caplog.set_level(logging.INFO)
    _waits_for([{**_finished("failed", "PROVIDER_ERROR"), "profile": "candidate free text"}])
    assert "PROVIDER_ERROR" in caplog.text and "60" in caplog.text
    assert "candidate free text" not in caplog.text


# --- settings and signals ---------------------------------------------------------------------


@pytest.mark.parametrize("value", [0, -1, 61])
def test_poll_interval_is_bounded(value):
    with pytest.raises(ValueError):
        synthetic_settings(worker_poll_seconds=value)


def test_signal_handlers_cover_sigterm_and_sigint_and_leave_sigalrm_alone(monkeypatch):
    installed = {}
    monkeypatch.setattr(worker.signal, "signal", lambda signum, handler: installed.setdefault(signum, handler))
    stop = threading.Event()
    worker.install_stop_handlers(stop)
    assert set(installed) == {signal.SIGTERM, signal.SIGINT}
    installed[signal.SIGTERM](signal.SIGTERM, None)
    assert stop.is_set()


def test_stop_flag_wait_is_bounded_and_returns_at_once_when_set():
    flag = worker.StopFlag()
    started = time.monotonic()
    assert flag.wait(0.05) is False
    assert time.monotonic() - started < 1
    flag.set()
    started = time.monotonic()
    assert flag.wait(60) is True and flag.is_set()
    assert time.monotonic() - started < 0.1


# --- the real CLI entrypoint in a subprocess ---------------------------------------------------

BACKEND = Path(__file__).resolve().parents[1]
POSIX_SIGNALS = pytest.mark.skipif(sys.platform == "win32", reason="needs real POSIX SIGTERM delivery")

# Synthetic child: the real main() with injected offline components, so it reaches the wait calls.
CHILD = """
import logging, sys
from app import worker
logging.basicConfig(level=logging.INFO, stream=sys.stderr)
class Client:
    def close(self):
        pass
def process(db, store, provider, **kwargs):
    print("claimed", flush=True)
    if sys.argv[1] == "backoff":
        raise RuntimeError("synthetic attempt error")
    return None
worker.configured_resume_store = lambda settings: "synthetic-store"
components = worker.WorkerComponents(
    open_database=lambda settings: (Client(), "synthetic-db"),
    build_provider=lambda settings: "synthetic-provider",
)
raise SystemExit(worker.main(components=components, process=process))
"""


def worker_env(**values):
    # Only what the interpreter needs; no ambient HireTrack, AWS or MongoDB settings.
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT") if key in os.environ}
    env.update({"PYTHONPATH": str(BACKEND), "WORKER_ENABLED": "true", "MONGODB_URI": SECRET_URI})
    env.update(values)
    return env


@pytest.mark.parametrize(
    "values",
    [{"WORKER_POLL_SECONDS": "not-a-number"}, {"S3_REGION": "eu-north-1"}],
    ids=["invalid-setting", "half-configured-s3"],
)
def test_cli_entrypoint_fails_closed_without_a_traceback(tmp_path, values):
    done = subprocess.run(
        [sys.executable, "-m", "app.worker"], cwd=tmp_path, env=worker_env(**values),
        capture_output=True, text=True, timeout=120,
    )
    output = done.stdout + done.stderr
    assert done.returncode == EXIT_CONFIG, output
    assert "Worker not started" in output
    assert "Traceback" not in output
    assert "synthetic-password" not in output and "not-a-number" not in output


@POSIX_SIGNALS
@pytest.mark.parametrize("mode", ["idle", "backoff"])
def test_real_sigterm_during_a_wait_stops_the_worker(tmp_path, mode):
    env = worker_env(S3_REGION="eu-north-1", S3_RESUME_BUCKET="synthetic-private-bucket",
                     WORKER_POLL_SECONDS="0.05")
    for _ in range(5):
        child = subprocess.Popen(
            [sys.executable, "-c", CHILD, mode], cwd=tmp_path, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        try:
            assert child.stdout.readline().strip() == "claimed"
            time.sleep(0.1)  # now inside the idle or the 10 s backoff wait
            child.send_signal(signal.SIGTERM)
            _, err = child.communicate(timeout=5)  # far below the backoff: the wait is bounded
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate()
        assert child.returncode == 0, err
        assert "Worker stopped." in err and "Traceback" not in err


# --- the real runtime components (#167, #168, #99) ---------------------------------------------


def test_default_components_wire_the_reviewed_builders(monkeypatch):
    from app.ai import provider_factory
    from app.attempt_watchdog import AttemptWatchdog

    opened = []

    class Client(dict):
        def __getitem__(self, name):
            return f"database:{name}"

    def fake_builder(uri):
        opened.append(uri)
        return Client()

    monkeypatch.setattr(worker, "build_worker_mongo_client", fake_builder)
    components = worker.default_components()
    assert isinstance(components, WorkerComponents)
    assert components.build_provider is provider_factory.build_provider
    assert components.make_watchdog is AttemptWatchdog

    settings = enabled_settings(mongodb_uri=SECRET_URI, mongodb_database="synthetic-db")
    client, db = components.open_database(settings)
    assert isinstance(client, Client) and db == "database:synthetic-db"
    assert [uri.get_secret_value() for uri in opened] == [SECRET_URI]  # passed as SecretStr, unwrapped by #168


def test_a_real_start_with_an_invalid_provider_fails_closed_before_any_claim(store, caplog):
    process = Process(threading.Event(), [])
    settings = enabled_settings(mongodb_uri=SECRET_URI, ai_provider=None)
    assert run_main(settings, Recorder(), components=worker.default_components(), process=process) == EXIT_CONFIG
    assert process.calls == []
    assert "AI provider configuration invalid" in caplog.text
    assert "synthetic-password" not in caplog.text


def test_a_watchdog_prerequisite_lost_after_start_up_exits_78_without_retrying(store, caplog):
    # Start-up passes; the signal state changes later. A configuration error, not a transient one.
    checks = []

    class Watchdog:
        def ensure_ready(self):
            checks.append(1)
            if len(checks) > 1:
                raise RuntimeError(f"SIGALRM handler installed {SECRET_URI}")

    recorder = Recorder()
    components = WorkerComponents(recorder.open_database, recorder.build_provider, Watchdog)
    stop = threading.Event()
    process = Process(stop, [None, None])
    assert run_main(enabled_settings(), recorder, components=components, process=process, stop=stop) == EXIT_CONFIG
    assert process.calls == [] and len(checks) == 2
    assert "attempt watchdog unavailable" in caplog.text
    assert "synthetic-password" not in caplog.text
    assert recorder.closed is True


def test_mongo_timeouts_that_do_not_fit_the_lease_fail_closed_before_connecting(store, monkeypatch):
    from app.worker_mongo import MongoTimeouts

    opened = []
    monkeypatch.setattr(worker, "build_worker_mongo_client", lambda uri: opened.append(uri))
    # 120 s per operation does not fit the 35 s left of the 180 s lease after a 145 s provider stage.
    monkeypatch.setattr(worker, "INITIAL_WORKER_MONGO_TIMEOUTS", MongoTimeouts(operation_ms=120_000))
    recorder = Recorder()
    components = WorkerComponents(worker.default_components().open_database, recorder.build_provider)
    assert run_main(enabled_settings(mongodb_uri=SECRET_URI), recorder, components=components) == EXIT_CONFIG
    assert opened == []


# --- semantic matching embedding metadata and idle job embedding sync (#100 Phase B) ----------


def _matching_metadata(index_version: str = "idx-v1"):
    from app.ai.embeddings import (
        MATCHING_DIMENSIONS,
        MATCHING_MODEL,
        MATCHING_NORMALIZATION,
        MATCHING_TEXT_PREP_VERSION,
        EmbeddingMetadata,
    )

    return EmbeddingMetadata(
        model=MATCHING_MODEL,
        dimensions=MATCHING_DIMENSIONS,
        normalization=MATCHING_NORMALIZATION,
        text_prep_version=MATCHING_TEXT_PREP_VERSION,
        index_version=index_version,
    )


class JobSyncProvider:
    def embed(self, profile):
        return [0.1]

    def embed_job(self, qualifications):
        return [0.1]


def test_main_wires_configured_embedding_metadata_and_omits_it_when_unconfigured(store):
    recorder = Recorder()
    stop_unconfigured = threading.Event()
    process_unconfigured = Process(stop_unconfigured, [None])
    assert run_main(enabled_settings(), recorder, process=process_unconfigured, stop=stop_unconfigured) == 0
    assert "embedding_metadata" not in process_unconfigured.calls[0][3]

    stop_configured = threading.Event()
    process_configured = Process(stop_configured, [None])
    settings = enabled_settings(
        atlas_vector_index_version="idx-v2",
        gemini_embedding_model_id="gemini-embedding-001",
    )
    assert run_main(settings, recorder, process=process_configured, stop=stop_configured) == 0
    assert process_configured.calls[0][3]["embedding_metadata"] == _matching_metadata("idx-v2")


def test_run_loop_leaves_process_kwargs_unchanged_and_skips_job_sync_when_metadata_is_none():
    stop = threading.Event()
    waits = []
    synced = []

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            waits.append(seconds)
            stop.set()
            return True

    process = Process(stop, [None])
    code = run_loop(
        "db",
        "store",
        JobSyncProvider(),
        stop=Stop(),
        policy=INITIAL_MVP_POLICY,
        poll_seconds=3.0,
        process=process,
        sync_job_embedding=lambda *args, **kwargs: synced.append((args, kwargs)),
    )
    assert code == 0
    assert "embedding_metadata" not in process.calls[0][3]
    assert synced == []
    assert waits == [3.0]


def test_run_loop_syncs_job_embeddings_on_idle_ticks_resets_cooldown_and_continues_without_poll_sleep(caplog):
    caplog.set_level(logging.INFO)
    stop = threading.Event()
    waits = []
    sync_calls = []
    sync_results = [
        {"job_id": "job-1", "job_criteria_version": "jc1-0123456789abcdef", "status": "completed", "vector": [9.9]},
        None,
    ]

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            if stop.is_set():
                return True
            waits.append(seconds)
            return False

    def fake_sync(db, provider, *, embedding_metadata, real_data, retry_after):
        sync_calls.append((db, provider, embedding_metadata, real_data))
        return sync_results.pop(0)

    metadata = _matching_metadata()
    provider = JobSyncProvider()
    # 1) provider failure -> 60 s cooldown
    # 2) idle -> sync completes -> resets cooldown, no poll sleep
    # 3) idle -> sync returns None -> poll sleep (1.0 s)
    # 4) provider failure -> 60 s cooldown (proving step 2 reset cooldown instead of doubling to 120 s)
    process = Process(
        stop,
        [
            _finished("failed", "PROVIDER_ERROR"),
            None,
            None,
            _finished("failed", "PROVIDER_ERROR"),
        ],
    )
    code = run_loop(
        "db",
        "store",
        provider,
        stop=Stop(),
        policy=INITIAL_MVP_POLICY,
        poll_seconds=1.0,
        embedding_metadata=metadata,
        process=process,
        sync_job_embedding=fake_sync,
    )
    assert code == 0
    assert len(sync_calls) == 2
    assert sync_calls[0] == ("db", provider, metadata, False)
    assert all(call[3]["embedding_metadata"] == metadata for call in process.calls)
    assert waits == [60.0, 1.0, 60.0]
    assert "job=job-1" in caplog.text and "status=completed" in caplog.text
    assert "9.9" not in caplog.text


@pytest.mark.parametrize("anomaly", ["PROVIDER_ERROR", "PROVIDER_TIMEOUT"])
def test_run_loop_applies_provider_cooldown_on_job_embedding_provider_failures(anomaly, caplog):
    caplog.set_level(logging.INFO)
    stop = threading.Event()
    waits = []
    sync_results = [
        {"job_id": "job-1", "status": "failed", "anomaly_code": anomaly},
        {"job_id": "job-1", "status": "failed", "anomaly_code": anomaly},
    ]

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            if stop.is_set():
                return True
            waits.append(seconds)
            return False

    process = Process(stop, [None, None])
    code = run_loop(
        "db",
        "store",
        JobSyncProvider(),
        stop=Stop(),
        policy=INITIAL_MVP_POLICY,
        poll_seconds=1.0,
        embedding_metadata=_matching_metadata(),
        process=process,
        sync_job_embedding=lambda *args, **kwargs: sync_results.pop(0),
    )
    assert code == 0
    assert waits == [60.0, 120.0]
    assert anomaly in caplog.text


def test_run_loop_waits_poll_seconds_on_non_provider_job_embedding_failure():
    stop = threading.Event()
    waits = []

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            if stop.is_set():
                return True
            waits.append(seconds)
            return False

    process = Process(stop, [None])
    code = run_loop(
        "db",
        "store",
        JobSyncProvider(),
        stop=Stop(),
        policy=INITIAL_MVP_POLICY,
        poll_seconds=4.0,
        embedding_metadata=_matching_metadata(),
        process=process,
        sync_job_embedding=lambda *args, **kwargs: {
            "job_id": "job-1",
            "status": "failed",
            "anomaly_code": "EMBEDDING_FAILED",
        },
    )
    assert code == 0
    assert waits == [4.0]


def test_run_loop_handles_unexpected_sync_job_embedding_exception_through_loop_backoff(caplog):
    stop = threading.Event()
    waits = []

    class Stop:
        def is_set(self):
            return stop.is_set()

        def wait(self, seconds):
            waits.append(seconds)
            return False

    def exploding_sync(*args, **kwargs):
        raise RuntimeError(f"driver detail {SECRET_URI}")

    process = Process(stop, [None, None, None])
    code = run_loop(
        "db",
        "store",
        JobSyncProvider(),
        stop=Stop(),
        policy=INITIAL_MVP_POLICY,
        poll_seconds=1.0,
        embedding_metadata=_matching_metadata(),
        process=process,
        sync_job_embedding=exploding_sync,
        max_consecutive_failures=2,
        failure_backoff_seconds=2.5,
    )
    assert code == EXIT_RETRY == 75
    assert waits == [2.5]
    assert "RuntimeError" in caplog.text
    assert SECRET_URI not in caplog.text and "driver detail" not in caplog.text
