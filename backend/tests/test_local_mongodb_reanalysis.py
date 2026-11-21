"""#100 phase A: the reanalysis admission against a real MongoDB server (opt-in).

The mongomock suite (tests/requirements/test_del0304_reanalysis_admission.py) proves the logic with
deterministic interleavings. This file runs the same operation through the real API against an isolated
localhost MongoDB with the driver's default naive datetimes and real threads, so the atomicity of the
conditional admission, the ``$push`` with ``$slice``, the ``$exists`` pins and the 24-hour replay are exercised
by the database itself. Skipped unless HIRETRACK_TEST_MONGO_URI names one unauthenticated loopback standalone
server (the guard of tests/mongo_isolation.py); each test uses its own randomly named database and drops it.
Synthetic data, the mock provider and a file-based resume store; no outside connection and no real provider.

Not shown: Atlas, network latency, the EC2 host clock, the operator's indexes and privileges, or a live provider.
"""

import secrets
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from threading import Barrier
from types import SimpleNamespace

from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

import app.reanalysis as reanalysis
from app.ai.provider import MockProvider
from app.ai.schemas import CandidateProfile
from app.assessment_worker import process_one_assessment
from app.main import create_app
from app.reanalysis import ADMISSION_LIMIT, HISTORY_LIMIT, key_hash
from app.runtime_indexes import prepare_application_indexes
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import accepted_resume, staff_headers, synthetic_settings
from tests.test_local_mongodb_watchdog import _require_writable_standalone, _uri
from tests.worker_process_support import POLICY, FileStore

HUMAN_FIELDS = ("state", "_transitions", "_notification_events")
URL = "/v1/applications/{}/assessment/reanalysis"
THREADS = 8


@contextmanager
def real_database(tmp_path):
    uri = _uri()
    aware = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)  # for assertions
    naive = MongoClient(uri, serverSelectionTimeoutMS=3000)  # the driver default, as the worker's client
    try:
        _require_writable_standalone(aware)
        name = "hiretrack_synthetic_reanalysis_" + secrets.token_hex(8)
        try:
            db = aware[name]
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
                headers, user_id = staff_headers(db)
                app_id, _, _ = accepted_resume(api, store, str(job_id), make_pdf([LONG_EN]))
                yield SimpleNamespace(
                    api=api, db=db, worker_db=naive[name], store=store, app_id=app_id, headers=headers, user_id=user_id,
                )
        finally:
            aware.drop_database(name)
    finally:
        naive.close()
        aware.close()


def profile_provider():
    return MockProvider(CandidateProfile(skills=["python", "fastapi"], experience=[], education=[], total_experience_years=3))


def work(env, provider=None):
    return process_one_assessment(
        env.worker_db, env.store, provider or profile_provider(), policy=POLICY, real_data=False,
        application_id=env.app_id, sleep=lambda seconds: None,
    )


def doc_of(env):
    return env.db.applications.find_one({"_id": env.app_id})


def post(env, key, headers=None):
    return env.api.post(URL.format(env.app_id), headers={**(headers or env.headers), "Idempotency-Key": key})


def close_run(env, *, anomaly="PROVIDER_ERROR"):
    """End the active run without publishing, as a worker would after its last allowed claim."""

    env.db.applications.update_one(
        {"_id": env.app_id},
        {"$set": {"resume.processing_status": "failed", "resume.anomaly_code": anomaly,
                  "resume.finished_at": datetime.now(UTC)},
         "$unset": {"resume.lease_id": "", "resume.lease_expires_at": "", "resume.assessment_id": ""}},
    )


def test_the_key_hash_depends_on_the_actor_the_application_and_the_key():
    """Connection-free; runs without MongoDB."""

    actor, application = "0123456789abcdef01234567", "89abcdef0123456789abcdef"
    other = "fedcba9876543210fedcba98"
    hashes = {
        key_hash(actor, application, "k"), key_hash(other, application, "k"),
        key_hash(actor, other, "k"), key_hash(actor, application, "k2"),
    }
    assert len(hashes) == 4


# --- one admission, its replay and what it writes ---------------------------------------------------------------


def test_an_admission_and_its_replay_on_a_real_server(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        before = {name: doc_of(env).get(name) for name in HUMAN_FIELDS}
        old = doc_of(env)["resume"]
        first = post(env, "key-1")
        assert first.status_code == 202
        run_id = first.json()["run_id"]
        doc = doc_of(env)
        assert doc["resume"]["run_id"] == run_id and doc["resume"]["processing_status"] == "pending"
        assert doc["resume"]["attempt"] == 0
        for gone in ("assessment_id", "attempts", "started_at", "finished_at", "lease_id", "lease_expires_at", "anomaly_code"):
            assert gone not in doc["resume"], gone
        (entry,) = doc["ai_history"]
        assert entry["run_id"] == old["run_id"] and entry["assessment_id"] == old["assessment_id"]
        assert doc["ai_last_result"]["assessment_id"] == old["assessment_id"]
        (request,) = doc["ai_requests"]
        assert request["key_hash"] == key_hash(str(env.user_id), str(env.app_id), "key-1")
        assert [e["action"] for e in doc["_audit"] if e["action"] == "ai.reanalysis.requested"] == ["ai.reanalysis.requested"]
        assert {name: doc.get(name) for name in HUMAN_FIELDS} == before
        replay = post(env, "key-1")
        assert replay.status_code == 200 and replay.json() == first.json()
        assert doc_of(env) == doc  # a replay writes nothing


def test_a_new_run_is_worked_by_the_worker_and_the_next_admission_archives_its_result(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        first_pointer = doc_of(env)["resume"]["assessment_id"]
        run_id = post(env, "key-1").json()["run_id"]
        assert work(env)["processing_status"] == "completed"
        published = doc_of(env)["resume"]
        assert published["run_id"] == run_id and published["assessment_id"] != first_pointer
        replay = post(env, "key-1")  # after the run completed, still the original run, now with its terminal status
        assert replay.status_code == 200 and replay.json()["run_id"] == run_id and replay.json()["processing_status"] == "completed"
        assert post(env, "key-2").status_code == 202
        doc = doc_of(env)
        assert doc["ai_last_result"]["assessment_id"] == published["assessment_id"]
        assert [e["run_id"] for e in doc["ai_history"]][-1] == run_id and len(doc["ai_history"]) == 2


# --- real concurrency: the database decides who wins -------------------------------------------------------------


def run_concurrently(calls):
    barrier = Barrier(len(calls))

    def go(call):
        barrier.wait()
        return call()

    with ThreadPoolExecutor(len(calls)) as pool:
        return [future.result() for future in [pool.submit(go, call) for call in calls]]


def test_concurrent_admissions_from_one_snapshot_admit_exactly_one(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        snapshot = doc_of(env)
        user = env.db.internal_users.find_one({"_id": env.user_id})
        now = datetime.now(UTC)
        results = run_concurrently([
            (lambda i=i: reanalysis.admit(env.db, snapshot, user, key_hash(str(env.user_id), str(env.app_id), f"k{i}"), now))
            for i in range(THREADS)
        ])
        assert sum(result is not None for result in results) == 1
        doc = doc_of(env)
        assert len(doc["ai_history"]) == 1 and len(doc["ai_requests"]) == 1
        assert len([e for e in doc["_audit"] if e["action"] == "ai.reanalysis.requested"]) == 1


def test_concurrent_requests_with_different_keys_create_one_run(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        responses = run_concurrently([(lambda i=i: post(env, f"key-{i}")) for i in range(THREADS)])
        codes = sorted(response.status_code for response in responses)
        assert codes == [202] + [409] * (THREADS - 1)
        doc = doc_of(env)
        assert len(doc["ai_history"]) == 1 and len(doc["ai_requests"]) == 1
        assert len([e for e in doc["_audit"] if e["action"] == "ai.reanalysis.requested"]) == 1


def test_concurrent_requests_with_the_same_key_create_one_run_and_replays(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        responses = run_concurrently([(lambda: post(env, "same-key")) for _ in range(THREADS)])
        created = [r for r in responses if r.status_code == 202]
        replays = [r for r in responses if r.status_code == 200]
        assert len(created) == 1 and len(replays) == THREADS - 1
        assert {r.json()["run_id"] for r in responses} == {created[0].json()["run_id"]}
        doc = doc_of(env)
        assert len(doc["ai_history"]) == 1 and len(doc["ai_requests"]) == 1


def test_a_late_worker_of_the_replaced_run_cannot_publish(tmp_path):
    from tests.requirements.test_del0302_assessment_worker import HookedProvider

    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        assert post(env, "first").status_code == 202
        published_before = doc_of(env)["ai_last_result"]["assessment_id"]
        replaced = {}

        def replace_the_run_mid_flight():
            close_run(env, anomaly="PROCESSING_INTERRUPTED")  # the run ends at its last allowed claim
            env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.attempt": POLICY.max_attempts}})
            replaced["response"] = post(env, "second")

        late = work(env, HookedProvider(on_assess=replace_the_run_mid_flight))
        assert replaced["response"].status_code == 202 and late["committed"] is False
        resume = doc_of(env)["resume"]
        assert resume["run_id"] == replaced["response"].json()["run_id"] and "assessment_id" not in resume
        assert doc_of(env)["ai_last_result"]["assessment_id"] == published_before


# --- the bounds, on a real server ---------------------------------------------------------------------------------


def test_the_display_history_keeps_twenty_entries_and_the_last_result_survives(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        published = doc_of(env)["resume"]["assessment_id"]
        for index in range(HISTORY_LIMIT + 2):
            assert post(env, f"key-{index}").status_code == 202
            close_run(env)
            env.db.applications.update_one({"_id": env.app_id}, {"$set": {"ai_requests": []}})  # fixture: outside the 24-hour windows
        doc = doc_of(env)
        assert len(doc["ai_history"]) == HISTORY_LIMIT
        assert published not in {entry["assessment_id"] for entry in doc["ai_history"]}  # evicted from the display history
        assert doc["ai_last_result"]["assessment_id"] == published  # still protected


def test_the_rolling_limit_and_the_replay_of_an_earlier_key_on_a_real_server(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        for index in range(ADMISSION_LIMIT):
            assert post(env, f"key-{index}").status_code == 202
            close_run(env)
        before = doc_of(env)
        assert post(env, "one-too-many").status_code == 429
        assert doc_of(env) == before
        replay = post(env, "key-0")
        assert replay.status_code == 200 and replay.json()["processing_status"] == "failed"
        # The earliest requests leave the trailing 24 hours (a fixture ages them), so a new one is admitted again.
        aged = datetime.now(UTC) - timedelta(hours=25)
        env.db.applications.update_one(
            {"_id": env.app_id},
            {"$set": {"ai_requests.$[].requested_at": aged, "ai_requests.$[].terminal_at": aged}},
        )
        assert post(env, "after-the-window").status_code == 202


def test_a_replay_of_a_key_older_than_the_window_is_a_new_request(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        first = post(env, "key-1")
        assert work(env)["processing_status"] == "completed"
        aged = datetime.now(UTC) - timedelta(hours=25)
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.finished_at": aged}})
        again = post(env, "key-1")  # the terminal time is more than 24 hours old
        assert again.status_code == 202 and again.json()["run_id"] != first.json()["run_id"]


# --- stale snapshots, replaced runs and pruning on a real server -----------------------------------------------------


def test_a_run_replaced_between_the_read_and_the_write_makes_the_admission_miss(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        snapshot = doc_of(env)
        user = env.db.internal_users.find_one({"_id": env.user_id})
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.run_id": "f" * 32}})  # only the run changed
        before = doc_of(env)
        assert reanalysis.admit(env.db, snapshot, user, "hash", datetime.now(UTC)) is None
        assert doc_of(env) == before


def test_the_replay_of_a_replaced_run_resolves_the_original_run_and_its_terminal_status(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        first = post(env, "key-a")
        assert first.status_code == 202
        close_run(env)
        assert post(env, "key-b").status_code == 202  # run A is now a replaced run
        replay = post(env, "key-a")
        assert replay.status_code == 200
        assert replay.json() == {**first.json(), "processing_status": "failed"}
        # the replay record carries the terminal metadata, independent of the display history
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"ai_history": []}})
        assert post(env, "key-a").status_code == 200


def test_request_records_outside_both_windows_are_pruned_at_the_next_admission(tmp_path):
    with real_database(tmp_path) as env:
        assert work(env)["processing_status"] == "completed"
        assert post(env, "key-a").status_code == 202
        close_run(env)
        aged = datetime.now(UTC) - timedelta(hours=25)
        env.db.applications.update_one(
            {"_id": env.app_id}, {"$set": {"ai_requests.$[].requested_at": aged, "resume.finished_at": aged}}
        )
        assert post(env, "key-b").status_code == 202
        hashes = [entry["key_hash"] for entry in doc_of(env)["ai_requests"]]
        assert hashes == [key_hash(str(env.user_id), str(env.app_id), "key-b")]  # key-a is gone from both windows
