"""KAA-02 / #98: a real worker process is ended by the watchdog and a second process reclaims its job.

Opt-in against an isolated local MongoDB (HIRETRACK_TEST_MONGO_URI, one unauthenticated loopback seed, a
writable standalone server). Two real operating-system processes run the real ``process_one_assessment``
and the real ``AttemptWatchdog`` against that server, with a worker policy scaled down so that a lease
takes 11 seconds (tests/worker_process_support.py). Synthetic records, the mock provider and a file-based
resume store; no outside connection and no real provider.

What it shows, for three ways an attempt can hang (a sleeping call, interpreter-lock-holding work and a
worker stuck after its assessment insert): the watchdog ends the process by SIGALRM after the lease and
before the attempt ceiling, nothing is committed, a second process closes the expired claim and reclaims
the job under the same logical run, exactly one result is published, and nothing a human decides changes.
In CI the two file-store tests run in the offline backend job and every test runs in the real-MongoDB job
(.github/workflows/ci.yml, ``backend-mongodb``); the hang scenarios skip without HIRETRACK_TEST_MONGO_URI.
Each hang records that the worker entered the hanging code path, and a hang that returns on its own ends
the process with exit code 70 instead of by signal, so a scenario that does not hang cannot pass. Timing is
measured against the persisted claim (``started_at``, latest ``lease_expires_at``), not against when the
test first noticed it.
It does not show the container, the restart policy, Atlas, or timing on the target host.
"""

import json
import os
import secrets
import signal
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.main import create_app
from app.runtime_indexes import prepare_application_indexes
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import accepted_resume, synthetic_settings
from tests.mongo_isolation import require_isolated_local_mongo_uri
from tests.worker_process_support import GRACE_SECONDS, POLICY, FileStore

BACKEND = Path(__file__).resolve().parents[1]
POLL_SECONDS = 0.02
HUMAN_FIELDS = ("state", "_transitions", "_notification_events")


# --- the file store (connection-free; runs without MongoDB) -----------------------------------------


def test_the_file_store_keeps_versions_and_reads_the_one_asked_for(tmp_path):
    store = FileStore(tmp_path)
    first = store.put("resumes/a.pdf", b"first")
    second = store.put("resumes/a.pdf", b"second", "application/pdf")
    assert (first, second) != (None, None) and first != second
    assert store.read("resumes/a.pdf", first).data == b"first"
    assert store.read("resumes/a.pdf").data == b"second" and store.read("resumes/a.pdf").version == second


def test_the_file_store_refuses_what_is_not_there_and_keeps_hostile_keys_inside_the_root(tmp_path):
    from app.resume_storage import StorageUnavailable

    store = FileStore(tmp_path / "root")
    for key, version in (("missing", None), ("missing", "v9")):
        with pytest.raises(StorageUnavailable):
            store.read(key, version)
    store.put("../../escape.pdf", b"x")
    assert list((tmp_path).rglob("escape*")) == []  # the key is hashed; nothing is written outside the root


# --- the opt-in fixture -------------------------------------------------------------------------------


def _uri():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    require_isolated_local_mongo_uri(uri)
    if "?" in uri:
        pytest.fail("Worker integration requires a plain unauthenticated localhost MongoDB URI")
    return uri.rstrip("/") + "/?directConnection=true"  # never follow advertised members


def _require_writable_standalone(mongo):
    hello = mongo.admin.command("hello")
    if (
        hello.get("isWritablePrimary") is not True
        or "setName" in hello
        or hello.get("isreplicaset")
        or hello.get("msg") == "isdbgrid"
        or "serviceId" in hello
    ):
        pytest.fail("Worker integration requires a writable standalone MongoDB server")


@contextmanager
def real_database(tmp_path):
    uri = _uri()
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    try:
        _require_writable_standalone(mongo)
        name = "hiretrack_synthetic_watchdog_" + secrets.token_hex(8)
        try:
            db = mongo[name]
            prepare_application_indexes(db.applications)
            store = FileStore(tmp_path / "objects")
            job_id = db.job_requisitions.insert_one(
                {
                    "status": "published",
                    "title": "Synthetic opening",
                    "qualifications": {"required": ["Python experience"], "preferred": ["FastAPI knowledge"]},
                }
            ).inserted_id
            settings = synthetic_settings(
                mongodb_uri=SecretStr(uri), mongodb_database=name, s3_region=None, s3_resume_bucket=None,
                ses_region=None, ses_sender_email=None, candidate_access_enabled=False,
            )
            with TestClient(create_app(settings, resume_store=store)) as api:
                yield SimpleNamespace(api=api, db=db, store=store, job_id=str(job_id), uri=uri, name=name)
        finally:
            mongo.drop_database(name)
    finally:
        mongo.close()


def accepted(env):
    app_id, _, _ = accepted_resume(env.api, env.store, env.job_id, make_pdf([LONG_EN]))
    return app_id


def resume_of(env, app_id):
    return env.db.applications.find_one({"_id": app_id})["resume"]


def human_state(env, app_id):
    doc = env.db.applications.find_one({"_id": app_id})
    return {name: doc.get(name) for name in HUMAN_FIELDS}


def start_child(env, app_id, mode, marker=None):
    child_env = {
        "PATH": os.environ.get("PATH", ""),
        "WATCHDOG_TEST_MODE": mode,
        "WATCHDOG_TEST_URI": env.uri,
        "WATCHDOG_TEST_DATABASE": env.name,
        "WATCHDOG_TEST_STORE": str(env.store.root),
        "WATCHDOG_TEST_APPLICATION_ID": str(app_id),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if marker is not None:
        child_env["WATCHDOG_TEST_MARKER"] = str(marker)
    return subprocess.Popen(
        [sys.executable, "-m", "tests.worker_process_child"],
        cwd=BACKEND, env=child_env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )


def wait_for(condition, timeout, what):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = condition()
        if value:
            return value
        time.sleep(0.05)
    pytest.fail(f"timed out waiting for {what}")


def audit_actions(env, app_id):
    return [event.get("action") for event in env.db.applications.find_one({"_id": app_id}).get("_audit", [])]


# --- the watchdog against real processes -------------------------------------------------------------


@pytest.mark.parametrize(
    ("mode", "orphan_documents"),
    [("hang_sleep", 0), ("hang_gil", 0), ("hang_after_insert", 1)],
    ids=["a sleeping provider call", "interpreter-lock-holding work", "stuck after the assessment insert"],
)
def test_a_hanging_worker_is_ended_by_the_watchdog_and_a_second_process_reclaims_the_job(tmp_path, mode, orphan_documents):
    with real_database(tmp_path) as env:
        app_id = accepted(env)
        before = human_state(env, app_id)
        marker = tmp_path / "fault-entered"
        first = start_child(env, app_id, mode, marker)
        try:
            claim = wait_for(
                lambda: (resume_of(env, app_id) if resume_of(env, app_id).get("attempt") == 1
                         and resume_of(env, app_id)["processing_status"] == "processing" else None),
                20, "the first claim",
            )
            run_id, started_at = claim["run_id"], claim["started_at"].replace(tzinfo=UTC)
            # Alive samples: a process that answers poll() with None was alive at the instant just before.
            last_alive = None
            deadline = time.monotonic() + POLICY.max_lease_seconds + GRACE_SECONDS + 15
            while time.monotonic() < deadline:
                sample = datetime.now(UTC)
                if first.poll() is not None:
                    break
                last_alive = sample
                time.sleep(POLL_SECONDS)
            stdout, stderr = first.communicate(timeout=5)
        finally:
            if first.poll() is None:
                first.kill()
                first.wait()

        # The child reached the fault path it was meant to hang in (a provider that returned, or a
        # process that exited on its own, would not leave this marker or this return code).
        assert marker.exists(), "the worker never entered the hanging code path"

        # The kernel ended it: by SIGALRM, with no output, not by the worker's own exit.
        assert first.returncode == -signal.SIGALRM
        # Nothing was reported as a result. Third-party libraries may log warnings to stderr on some hosts
        # (onnxruntime does on the CI runner), so stderr is only required to carry no Python traceback.
        assert stdout == "" and "Traceback" not in stderr, stderr

        # Timing is anchored to what the claim persisted, not to when the test noticed it: the process
        # stayed alive until the latest persisted lease expiry (within one poll step) and was ended
        # before the attempt ceiling counted from the persisted start of the claim.
        latest_expiry = resume_of(env, app_id)["lease_expires_at"].replace(tzinfo=UTC)
        assert last_alive is not None
        assert last_alive >= latest_expiry - timedelta(seconds=2 * POLL_SECONDS), (last_alive, latest_expiry)
        assert datetime.now(UTC) < started_at + timedelta(seconds=POLICY.max_lease_seconds)

        # Nothing was committed: still processing, the lease over, no result, no events, no human change.
        killed = resume_of(env, app_id)
        assert killed["processing_status"] == "processing" and killed["attempt"] == 1
        assert "assessment_id" not in killed and "attempts" not in killed and "finished_at" not in killed
        assert env.db.ai_assessments.count_documents({"application_id": app_id}) == orphan_documents
        assert audit_actions(env, app_id) == []
        assert human_state(env, app_id) == before

        # A second process closes the expired claim and reclaims the job under the same logical run.
        second = start_child(env, app_id, "normal")
        try:
            stdout, stderr = second.communicate(timeout=60)
        finally:
            if second.poll() is None:
                second.kill()
                second.wait()
        assert second.returncode == 0 and "Traceback" not in stderr, stderr
        outcome = json.loads(stdout)
        assert outcome == {"run_id": run_id, "processing_status": "completed", "committed": True}

        resume = resume_of(env, app_id)
        assert resume["run_id"] == run_id and resume["attempt"] == 2  # same logical run, the second claim
        assert [(a["attempt"], a["status"]) for a in resume["attempts"]] == [(1, "failed"), (2, "completed")]
        assert resume["attempts"][0]["anomaly_code"] == "PROCESSING_INTERRUPTED"
        documents = list(env.db.ai_assessments.find({"application_id": app_id}))
        assert len(documents) == 1 + orphan_documents
        assert {d["run_id"] for d in documents} == {run_id}  # no second logical run
        published = env.db.ai_assessments.find_one({"_id": resume["assessment_id"]})
        assert published["attempt"] == 2 and published["application_id"] == app_id
        assert sorted(d["attempt"] for d in documents) == ([1, 2] if orphan_documents else [2])  # the orphan stays unreferenced
        actions = audit_actions(env, app_id)
        assert actions.count("ai.text_extraction.failed") == 1  # the one closure of the expired claim
        assert actions.count("ai.assessment.generated") == 1  # only the second claim's result
        assert human_state(env, app_id) == before
