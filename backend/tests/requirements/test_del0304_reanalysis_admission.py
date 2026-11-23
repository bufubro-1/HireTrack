"""#100 phase A, slice 2: the reanalysis operation (docs/architecture/AI_REANALYSIS_CONTRACT.md, section 3).

``POST /v1/applications/{id}/assessment/reanalysis``: recruiter only, a required ``Idempotency-Key``, one atomic
conditional admission, a durable audit intent in the same write, a 24-hour replay that does not depend on the
display history, a rolling limit and an active-state gate. Mongomock, the mock provider and synthetic data
only; these are deterministic interleavings, not a demonstration against a real MongoDB or a hosted model.
"""

import hashlib
import re
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from bson import ObjectId

from app.reanalysis import (
    ADMISSION_LIMIT,
    REPLAY_WINDOW,
    key_hash,
)
import app.reanalysis as reanalysis
from tests.application_support import SIGNING_KEY, application_environment, staff_headers
from tests.requirements.test_del0302_assessment_worker import (
    Clock as WorkerClock,
    HookedProvider,
    human_state,
    prepared,
    resume_of,
    work,
)

URL = "/v1/applications/{}/assessment/reanalysis"
KEY = "synthetic-key-0001"
RUN_ID = re.compile(r"[0-9a-f]{32}")
HEX_HASH = re.compile(r"[0-9a-f]{64}")


class Clock:
    """The application's clock for the endpoint; starts shortly after the worker's fixed time."""

    def __init__(self):
        self.now = WorkerClock().now + timedelta(minutes=10)

    def __call__(self):
        return self.now

    def advance(self, **delta):
        self.now += timedelta(**delta)


@pytest.fixture
def env(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, app):
        clock = Clock()
        monkeypatch.setattr(reanalysis, "utcnow", clock)
        app_id, _ = prepared(client, store, db, job_id)
        assert work(db, store)["processing_status"] == "completed"  # a closed run with a published result
        headers, user_id = staff_headers(db)
        yield type("Env", (), {
            "client": client, "db": db, "store": store, "clock": clock, "app_id": app_id,
            "headers": headers, "user_id": user_id, "monkeypatch": monkeypatch,
        })


def post(env, key=KEY, headers=None, app_id=None):
    sent = dict(env.headers if headers is None else headers)
    if key is not None:
        sent["Idempotency-Key"] = key
    return env.client.post(URL.format(app_id or env.app_id), headers=sent)


def doc_of(env):
    return env.db.applications.find_one({"_id": env.app_id})


def seed_assessment_input(env):
    value = {"object_version": resume_of(env.db)["object_version"], "job_criteria_version": "jc1-0123456789abcdef"}
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.assessment_input": value}})
    return value


def close_run(env, *, status="failed", anomaly="PROVIDER_ERROR", attempt=1, assessment=False):
    """Put the active run into a closed state, as a worker would, at the current application time."""

    fields = {"resume.processing_status": status, "resume.attempt": attempt, "resume.finished_at": env.clock.now}
    if anomaly is not None:
        fields["resume.anomaly_code"] = anomaly
    unset = {"resume.lease_id": "", "resume.lease_expires_at": ""}
    if not assessment:
        unset["resume.assessment_id"] = ""
        unset["resume.assessment_input"] = ""
    if anomaly is None:
        unset["resume.anomaly_code"] = ""
    env.db.applications.update_one({"_id": env.app_id}, {"$set": fields, "$unset": unset})


def other_recruiter(env):
    return staff_headers(env.db)


def headers_with_roles(db, roles):
    user_id = db.internal_users.insert_one({"roles": roles, "active": True}).inserted_id
    now = datetime.now(UTC)
    token = jwt.encode({"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=5)}, SIGNING_KEY, algorithm="HS256")
    return {"Authorization": "Bearer " + token}


# --- the key hash -------------------------------------------------------------------------------------------


def test_the_key_hash_is_the_documented_sha256_of_actor_application_and_key():
    actor, application = "0123456789abcdef01234567", "89abcdef0123456789abcdef"
    expected = hashlib.sha256(f"hiretrack:reanalysis:v1:{actor}:{application}:{KEY}".encode()).hexdigest()
    assert key_hash(actor, application, KEY) == expected
    assert HEX_HASH.fullmatch(expected)
    assert len({key_hash(actor, application, KEY), key_hash(application, actor, KEY), key_hash(actor, application, KEY + "x")}) == 3


# --- admission ------------------------------------------------------------------------------------------------


def test_a_closed_run_is_replaced_by_a_new_pending_run_in_one_write(env):
    seed_assessment_input(env)
    before_doc, before_human = doc_of(env), human_state(env.db)
    old = before_doc["resume"]
    response = post(env)
    assert response.status_code == 202
    body = response.json()
    assert set(body) == {"run_id", "run_kind", "processing_status", "requested_at"}
    assert RUN_ID.fullmatch(body["run_id"]) and body["run_id"] != old["run_id"]
    assert body["run_kind"] == "reanalysis" and body["processing_status"] == "pending"
    assert body["requested_at"] == env.clock.now.strftime("%Y-%m-%dT%H:%M:%SZ")

    doc = doc_of(env)
    resume = doc["resume"]
    # the reset, and the verified object that the new run reuses
    assert resume["run_id"] == body["run_id"] and resume["processing_status"] == "pending" and resume["attempt"] == 0
    assert resume["run_kind"] == "reanalysis" and resume["requested_by"] == str(env.user_id)
    assert resume["requested_at"] == env.clock.now
    for gone in ("assessment_id", "assessment_input", "attempts", "started_at", "finished_at", "lease_id", "lease_expires_at", "anomaly_code"):
        assert gone not in resume, gone
    for kept in ("object_key", "object_version", "content_type", "size_bytes", "sha256", "verified_at"):
        assert resume[kept] == old[kept], kept
    # the previous run lives in the history and its published result in ai_last_result
    (entry,) = doc["ai_history"]
    assert entry == {
        "run_id": old["run_id"], "run_kind": "initial", "processing_status": "completed", "anomaly_code": None,
        "assessment_id": old["assessment_id"], "input": old["assessment_input"],
        "requested_at": old["verified_at"], "finished_at": old["finished_at"],
    }
    assert doc["ai_last_result"] == {
        "run_id": old["run_id"], "assessment_id": old["assessment_id"], "input": old["assessment_input"],
        "processing_status": "completed", "finished_at": old["finished_at"],
    }
    # the human pipeline is untouched
    assert human_state(env.db) == before_human
    assert doc["updated_at"] == env.clock.now


def test_the_request_record_and_the_audit_intent_hold_no_raw_key(env):
    assert post(env).status_code == 202
    doc = doc_of(env)
    (request_entry,) = doc["ai_requests"]
    assert request_entry["key_hash"] == key_hash(str(env.user_id), str(env.app_id), KEY)
    assert request_entry["actor_id"] == str(env.user_id) and request_entry["run_id"] == doc["resume"]["run_id"]
    assert request_entry["requested_at"] == env.clock.now and "terminal_at" not in request_entry
    intents = [e for e in doc["_audit"] if e["action"] == "ai.reanalysis.requested"]
    assert len(intents) == 1
    (intent,) = intents
    assert isinstance(intent["id"], ObjectId)
    assert {k: v for k, v in intent.items() if k != "id"} == {
        "actor_type": "human_user", "actor_id": str(env.user_id), "action": "ai.reanalysis.requested",
        "entity_type": "application", "entity_id": str(env.app_id), "run_id": doc["resume"]["run_id"],
        "occurred_at": env.clock.now,
    }
    stored = repr(doc)
    assert KEY not in stored  # the raw key is never stored
    assert repr(intent).count(request_entry["key_hash"]) == 0  # nor is the hash in the audit intent
    assert stored.count(request_entry["key_hash"]) == 1  # the hash lives in the request record only



def test_reanalysis_replay_materializes_one_private_safe_human_audit_record(env):
    from app.audit_materializer import materialize_batch

    before_human = human_state(env.db)
    admitted = post(env)
    replay = post(env)
    assert (admitted.status_code, replay.status_code) == (202, 200)
    run_id = admitted.json()["run_id"]
    assert replay.json()["run_id"] == run_id
    doc = doc_of(env)
    [(position, intent)] = [
        (position, item) for position, item in enumerate(doc["_audit"])
        if item["action"] == "ai.reanalysis.requested"
    ]
    assert isinstance(intent["id"], ObjectId)

    first = materialize_batch(env.db, max_batch=100)
    second = materialize_batch(env.db, max_batch=100)
    assert first.failures == second.failures == []
    assert first.inserted == second.replayed and second.inserted == 0
    assert list(env.db.audit_records.find({"action": "ai.reanalysis.requested"})) == [{
        "_id": intent["id"],
        "actor_type": "human_user",
        "actor_id": str(env.user_id),
        "action": "ai.reanalysis.requested",
        "entity_type": "application",
        "entity_id": env.app_id,
        "run_id": run_id,
        "occurred_at": intent["occurred_at"],
        "source": {"collection": "applications", "document_id": env.app_id, "position": position},
    }]
    assert doc_of(env) == doc
    assert human_state(env.db) == before_human


def test_a_failed_closing_run_leaves_ai_last_result_untouched(env):
    first = doc_of(env)["resume"]
    assert post(env, "first-key").status_code == 202
    last = dict(doc_of(env)["ai_last_result"])
    assert last["assessment_id"] == first["assessment_id"]
    env.clock.advance(minutes=1)
    close_run(env)  # the reanalysis fails without publishing
    env.clock.advance(minutes=1)
    assert post(env, "second-key").status_code == 202
    doc = doc_of(env)
    assert doc["ai_last_result"] == last  # the older published result stays protected
    assert [e["processing_status"] for e in doc["ai_history"]] == ["completed", "failed"]
    assert doc["ai_history"][1]["assessment_id"] is None and "input" not in doc["ai_history"][1]


def test_a_newly_published_result_replaces_ai_last_result_at_the_next_admission(env):
    assert post(env, "first-key").status_code == 202
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "completed"  # the new run publishes
    published = resume_of(env.db)
    env.clock.advance(minutes=5)
    assert post(env, "second-key").status_code == 202
    assert doc_of(env)["ai_last_result"]["assessment_id"] == published["assessment_id"]
    assert doc_of(env)["ai_last_result"]["run_id"] == published["run_id"]


@pytest.mark.parametrize(
    ("status", "anomaly", "attempt"),
    [("completed", None, 1), ("uncertain", "LOW_CONFIDENCE", 1), ("failed", "PROVIDER_ERROR", 1),
     ("failed", "PDF_CORRUPT", 1), ("failed", "PROCESSING_INTERRUPTED", 3)],
    ids=["completed", "uncertain", "failed (provider)", "failed (deterministic)", "failed interrupted with no retry left"],
)
def test_every_closed_run_can_be_replaced(env, status, anomaly, attempt):
    close_run(env, status=status, anomaly=anomaly, attempt=attempt, assessment=status in {"completed", "uncertain"})
    assert post(env).status_code == 202


@pytest.mark.parametrize(
    ("status", "anomaly", "attempt"),
    [("pending", None, 0), ("processing", None, 1), ("failed", "PROCESSING_INTERRUPTED", 1), ("failed", "PROCESSING_INTERRUPTED", 2)],
    ids=["pending", "processing", "retryable after one claim", "retryable after two claims"],
)
def test_an_active_or_retryable_run_is_not_replaced(env, status, anomaly, attempt):
    close_run(env, status=status, anomaly=anomaly, attempt=attempt)
    before = doc_of(env)
    assert post(env).status_code == 409
    assert doc_of(env) == before  # no run, history, request record or audit intent


def test_an_application_without_a_verified_resume_is_a_conflict(env):
    env.db.applications.update_one({"_id": env.app_id}, {"$unset": {"resume": ""}})
    before = doc_of(env)
    assert post(env).status_code == 409
    assert doc_of(env) == before


# --- the pipeline-state gate ----------------------------------------------------------------------------------


@pytest.mark.parametrize("state", ["Applied", "Screened", "Technical Interview"])
def test_an_active_pipeline_state_admits(env, state):
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"state": state}})
    assert post(env).status_code == 202


@pytest.mark.parametrize("state", ["Offer", "Rejected"])
def test_a_closed_pipeline_refuses_a_new_key_but_still_replays_an_accepted_one(env, state):
    assert post(env, "accepted-key").status_code == 202
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"state": state}})
    before = doc_of(env)
    replay = post(env, "accepted-key")
    assert replay.status_code == 200 and replay.json()["run_id"] == before["resume"]["run_id"]
    assert post(env, "another-key").status_code == 409
    assert doc_of(env) == before  # neither request started a run or appended an intent
    close_run(env)
    before = doc_of(env)
    assert post(env, "yet-another-key").status_code == 409
    assert doc_of(env) == before


def test_a_concurrent_close_of_the_pipeline_makes_the_admission_miss(env):
    real = reanalysis.admit

    def close_then_admit(*args, **kwargs):
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"state": "Rejected"}})
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", close_then_admit)
    before_run = resume_of(env.db)["run_id"]
    assert post(env).status_code == 409
    doc = doc_of(env)
    assert doc["resume"]["run_id"] == before_run and "ai_history" not in doc and "ai_requests" not in doc
    assert not [e for e in doc.get("_audit", []) if e["action"] == "ai.reanalysis.requested"]


# --- replay -----------------------------------------------------------------------------------------------------


def test_a_replay_while_the_run_is_active_returns_it_and_changes_nothing(env):
    first = post(env)
    assert first.status_code == 202
    for status in ("pending", "processing"):
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.processing_status": status}})
        before = doc_of(env)
        replay = post(env)
        assert replay.status_code == 200
        assert replay.json() == {**first.json(), "processing_status": status}
        assert doc_of(env) == before  # no new run, history entry, request record or audit event


def test_a_replay_after_the_run_completed_returns_its_terminal_status(env):
    first = post(env)
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "completed"
    env.clock.advance(hours=23)
    before = doc_of(env)
    replay = post(env)
    assert replay.status_code == 200
    assert replay.json() == {**first.json(), "processing_status": "completed"}
    assert doc_of(env) == before


def test_a_replay_after_a_newer_run_started_still_resolves_the_original_run(env):
    first = post(env, "key-a")
    close_run(env)
    env.clock.advance(hours=1)
    second = post(env, "key-b")
    assert second.status_code == 202 and second.json()["run_id"] != first.json()["run_id"]
    before = doc_of(env)
    replay = post(env, "key-a")
    assert replay.status_code == 200
    assert replay.json() == {**first.json(), "processing_status": "failed"}
    assert doc_of(env) == before
    # the replay record carries the closed run's terminal metadata, independent of the display history
    entry = next(e for e in before["ai_requests"] if e["run_id"] == first.json()["run_id"])
    assert entry["terminal_status"] == "failed" and entry["terminal_at"] is not None


def test_the_replay_does_not_depend_on_the_display_history(env):
    first = post(env, "key-a")
    close_run(env)
    env.clock.advance(hours=1)
    assert post(env, "key-b").status_code == 202
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"ai_history": []}})  # a fixture drops the display history
    replay = post(env, "key-a")
    assert replay.status_code == 200 and replay.json()["run_id"] == first.json()["run_id"]


def test_a_key_is_eligible_again_at_the_24_hour_boundary(env):
    first = post(env)
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "completed"
    finished = resume_of(env.db)["finished_at"]
    env.clock.now = finished.astimezone(UTC) + REPLAY_WINDOW - timedelta(seconds=1)
    assert post(env).status_code == 200
    env.clock.now = finished.astimezone(UTC) + REPLAY_WINDOW
    again = post(env)  # at the boundary the same key is a new request
    assert again.status_code == 202 and again.json()["run_id"] != first.json()["run_id"]
    assert len(doc_of(env)["ai_requests"]) == 2 and len(doc_of(env)["ai_history"]) == 2


def test_the_key_is_scoped_to_the_actor_and_the_application(env):
    assert post(env).status_code == 202
    other_headers, _ = other_recruiter(env)
    assert post(env, headers=other_headers).status_code == 409  # another actor's identical key text is a new key
    close_run(env)
    assert post(env, headers=other_headers).status_code == 202


def test_a_replay_is_authorized_again(env):
    assert post(env).status_code == 202
    env.db.internal_users.update_one({"_id": env.user_id}, {"$set": {"roles": ["interviewer"]}})
    before = doc_of(env)
    assert post(env).status_code == 403  # never the stored response
    env.db.internal_users.update_one({"_id": env.user_id}, {"$set": {"roles": ["recruiter"], "active": False}})
    assert post(env).status_code == 401
    assert doc_of(env) == before


def test_an_expired_key_after_a_lost_admission_race_gets_the_current_conflict(env):
    old = post(env, "key-a")
    assert old.status_code == 202
    close_run(env)
    env.clock.advance(hours=25)  # the first run's replay window is over
    competing_headers, _ = other_recruiter(env)
    real = reanalysis.admit
    raced = {}

    def competing_admission_first(*args, **kwargs):
        if not raced:
            raced["started"] = True
            raced["response"] = post(env, "competitor", headers=competing_headers)
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", competing_admission_first)
    response = post(env, "key-a")  # an expired matching key, and another admission wins the race
    assert raced["response"].status_code == 202
    assert response.status_code == 409  # the competing run is active; never a stale 200 and no second admission
    doc = doc_of(env)
    assert doc["resume"]["run_id"] == raced["response"].json()["run_id"]
    assert len([e for e in doc["_audit"] if e["action"] == "ai.reanalysis.requested"]) == 2


# --- competing admissions and a late worker -----------------------------------------------------------------------


def test_two_concurrent_requests_with_different_keys_create_one_run(env):
    competing_headers, _ = other_recruiter(env)
    real = reanalysis.admit
    raced = {}

    def competitor_first(*args, **kwargs):
        if not raced:
            raced["started"] = True
            raced["response"] = post(env, "competitor", headers=competing_headers)
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", competitor_first)
    loser = post(env, "slow")
    assert raced["response"].status_code == 202 and loser.status_code == 409
    doc = doc_of(env)
    assert doc["resume"]["run_id"] == raced["response"].json()["run_id"]
    assert len(doc["ai_history"]) == 1 and len(doc["ai_requests"]) == 1
    assert len([e for e in doc["_audit"] if e["action"] == "ai.reanalysis.requested"]) == 1


def test_two_concurrent_requests_with_the_same_key_create_one_run_and_one_replay(env):
    real = reanalysis.admit
    raced = {}

    def same_key_first(*args, **kwargs):
        if not raced:
            raced["started"] = True
            raced["response"] = post(env)
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", same_key_first)
    second = post(env)
    assert raced["response"].status_code == 202 and second.status_code == 200
    assert second.json()["run_id"] == raced["response"].json()["run_id"]
    assert len(doc_of(env)["ai_history"]) == 1
    assert len([e for e in doc_of(env)["_audit"] if e["action"] == "ai.reanalysis.requested"]) == 1


def test_a_late_worker_of_the_replaced_run_cannot_publish(env):
    # A worker claims the next run (here the one the first reanalysis creates, after it was closed).
    assert post(env, "first").status_code == 202
    published_before = doc_of(env)["ai_last_result"]["assessment_id"]
    replaced = {}

    def replace_the_run_mid_flight():
        # The claim ended (expired closure at the last allowed claim), so the run is closed and can be replaced.
        close_run(env, anomaly="PROCESSING_INTERRUPTED", attempt=3)
        replaced["response"] = post(env, "second")

    late = work(env.db, env.store, HookedProvider(on_assess=replace_the_run_mid_flight), WorkerClock())
    assert replaced["response"].status_code == 202
    assert late["committed"] is False
    resume = resume_of(env.db)
    assert resume["run_id"] == replaced["response"].json()["run_id"]
    assert "assessment_id" not in resume and "assessment_input" not in resume
    assert doc_of(env)["ai_last_result"]["assessment_id"] == published_before


# --- the history limit and the admission limit ----------------------------------------------------------------------


def test_the_last_published_result_survives_more_runs_than_the_history_limit(env):
    published = resume_of(env.db)["assessment_id"]
    assert post(env, "key-0").status_code == 202
    for index in range(1, 22):
        close_run(env)  # a failed reanalysis, then another request a day later
        env.clock.advance(hours=25)
        assert post(env, f"key-{index}").status_code == 202
    doc = doc_of(env)
    assert len(doc["ai_history"]) == 20
    assert published not in {entry["assessment_id"] for entry in doc["ai_history"]}  # evicted from the display history
    assert doc["ai_last_result"]["assessment_id"] == published  # still protected
    assert len(doc["ai_requests"]) <= 3  # entries outside both windows are pruned, not accumulated


def test_the_rolling_limit_refuses_the_twenty_first_admission_but_not_a_replay(env):
    for index in range(ADMISSION_LIMIT):
        close_run(env)
        env.clock.advance(minutes=1)
        assert post(env, f"key-{index}").status_code == 202
    close_run(env)
    before = doc_of(env)
    assert post(env, "one-too-many").status_code == 429
    assert doc_of(env) == before
    replay = post(env, "key-0")
    assert replay.status_code == 200 and replay.json()["processing_status"] == "failed"
    env.clock.advance(hours=24)  # the earliest entries leave the window
    assert post(env, "after-the-window").status_code == 202


def test_the_state_and_run_checks_come_before_the_limit(env):
    for index in range(ADMISSION_LIMIT):
        close_run(env)
        env.clock.advance(minutes=1)
        assert post(env, f"key-{index}").status_code == 202
    assert post(env, "still-running").status_code == 409  # the run is active, not "too many"
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"state": "Rejected"}})
    close_run(env)
    assert post(env, "closed-pipeline").status_code == 409


def test_request_records_are_kept_while_either_window_needs_them(env):
    assert post(env, "key-a").status_code == 202
    close_run(env)
    env.clock.advance(hours=23)
    assert post(env, "key-b").status_code == 202
    entries = doc_of(env)["ai_requests"]
    assert [e["run_id"] for e in entries][-1] == resume_of(env.db)["run_id"] and len(entries) == 2
    close_run(env)
    env.clock.advance(hours=2)  # key-a: requested and terminal more than 24 hours ago; key-b is still inside
    assert post(env, "key-c").status_code == 202
    assert [e["key_hash"] for e in doc_of(env)["ai_requests"]] == [
        key_hash(str(env.user_id), str(env.app_id), "key-b"), key_hash(str(env.user_id), str(env.app_id), "key-c"),
    ]


# --- authorization and input ------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("roles", "expected"),
    [(["hiring_manager"], 403), (["interviewer"], 403), (["administrator"], 403), (["recruiter", "administrator"], 403), (["recruiter", "hiring_manager"], 202)],
    ids=["hiring manager", "interviewer", "administrator", "recruiter who is also an administrator", "recruiter who is also a hiring manager"],
)
def test_only_a_human_recruiter_may_request_a_reanalysis(env, roles, expected):
    before = doc_of(env)
    response = post(env, headers=headers_with_roles(env.db, roles))
    assert response.status_code == expected
    if expected != 202:
        assert doc_of(env) == before


def test_missing_invalid_and_candidate_credentials_are_refused(env):
    before = doc_of(env)
    assert env.client.post(URL.format(env.app_id), headers={"Idempotency-Key": KEY}).status_code == 401
    assert post(env, headers={"Authorization": "Bearer not-a-token"}).status_code == 401
    assert post(env, headers={"Authorization": "Bearer " + "c" * 43}).status_code == 401  # a candidate session token is not a staff credential
    assert doc_of(env) == before


def test_an_absent_or_malformed_application_is_not_found_before_the_key_is_checked(env):
    assert post(env, app_id=str(ObjectId())).status_code == 404
    assert post(env, app_id="not-an-id").status_code == 404
    assert post(env, key=None, app_id=str(ObjectId())).status_code == 404


@pytest.mark.parametrize("key", [None, "", "x" * 65, "has space", "semi;colon", "slash/colon"], ids=repr)
def test_a_missing_or_malformed_key_is_unprocessable(env, key):
    before = doc_of(env)
    assert post(env, key=key).status_code == 422
    assert doc_of(env) == before


@pytest.mark.parametrize("key", ["a", "x" * 64, "A-Za-z0-9_.:-"], ids=["one character", "64 characters", "every allowed symbol"])
def test_the_documented_key_alphabet_and_lengths_are_accepted(env, key):
    assert post(env, key=key).status_code == 202


def test_the_reanalysis_never_touches_the_human_pipeline_or_initiates_a_decision(env):
    before = human_state(env.db)
    assert post(env).status_code == 202
    assert human_state(env.db) == before
    assert doc_of(env)["state"] not in {"Offer", "Rejected"}


# --- boundaries and races that the cases above leave open ----------------------------------------------------------


def test_the_replay_of_a_replaced_run_ends_at_the_same_24_hour_boundary(env):
    assert post(env, "key-a").status_code == 202
    closed_at = env.clock.now
    close_run(env)
    env.clock.advance(minutes=1)
    assert post(env, "key-b").status_code == 202  # run A is now a replaced run
    env.clock.now = closed_at + REPLAY_WINDOW - timedelta(seconds=1)
    assert post(env, "key-a").status_code == 200
    env.clock.now = closed_at + REPLAY_WINDOW
    assert post(env, "key-a").status_code == 409  # a new key now, and run B is still active


def test_the_newest_record_of_a_reused_key_is_the_one_replayed(env):
    first = post(env, "reused")
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "completed"
    env.clock.now = resume_of(env.db)["finished_at"].astimezone(UTC) + REPLAY_WINDOW
    second = post(env, "reused")  # past the window: a new request under the same key
    assert second.status_code == 202 and second.json()["run_id"] != first.json()["run_id"]
    hashed = key_hash(str(env.user_id), str(env.app_id), "reused")
    assert [e["key_hash"] for e in doc_of(env)["ai_requests"]].count(hashed) == 2
    replay = post(env, "reused")
    assert replay.status_code == 200 and replay.json()["run_id"] == second.json()["run_id"]


def test_a_closed_run_that_still_holds_a_lease_is_not_replaced(env):
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.lease_id": "left-over"}})
    before = doc_of(env)
    assert post(env).status_code == 409
    assert doc_of(env) == before


def test_a_run_replaced_between_the_read_and_the_write_makes_the_admission_miss(env):
    real = reanalysis.admit

    def swap_the_run_then_admit(*args, **kwargs):
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.run_id": "f" * 32}})
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", swap_the_run_then_admit)
    assert post(env).status_code == 409
    doc = doc_of(env)
    assert doc["resume"]["run_id"] == "f" * 32 and "ai_history" not in doc and "ai_requests" not in doc


def test_a_change_to_the_pinned_run_fields_makes_the_admission_miss_even_when_still_eligible(env):
    real = reanalysis.admit

    def touch_then_admit(*args, **kwargs):
        env.db.applications.update_one(
            {"_id": env.app_id}, {"$set": {"resume.finished_at": env.clock.now + timedelta(seconds=1)}}
        )
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", touch_then_admit)
    response = post(env)
    assert response.status_code == 409  # the snapshot moved; the fresh one is eligible, so the answer is the stale-admission conflict
    doc = doc_of(env)
    assert "ai_history" not in doc and "ai_requests" not in doc
    assert not [e for e in doc.get("_audit", []) if e["action"] == "ai.reanalysis.requested"]


def test_the_requester_is_authorized_again_after_a_lost_race(env):
    real = reanalysis.admit

    def lose_the_race_and_the_role(*args, **kwargs):
        env.db.applications.update_one(
            {"_id": env.app_id}, {"$set": {"resume.finished_at": env.clock.now + timedelta(seconds=1)}}
        )
        env.db.internal_users.update_one({"_id": env.user_id}, {"$set": {"roles": ["interviewer"]}})
        return real(*args, **kwargs)

    env.monkeypatch.setattr(reanalysis, "admit", lose_the_race_and_the_role)
    assert post(env).status_code == 403
    assert "ai_history" not in doc_of(env)


def test_a_request_record_is_kept_while_the_terminal_window_still_needs_it(env):
    assert post(env, "key-a").status_code == 202
    close_run(env)
    # A fixture: the request is older than 24 hours, but its run reached its terminal state recently.
    hashed = key_hash(str(env.user_id), str(env.app_id), "key-a")
    env.db.applications.update_one(
        {"_id": env.app_id, "ai_requests.key_hash": hashed},
        {"$set": {"ai_requests.$.requested_at": env.clock.now - timedelta(hours=30)}},
    )
    env.clock.advance(hours=1)
    assert post(env, "key-b").status_code == 202
    entry = next(e for e in doc_of(env)["ai_requests"] if e["key_hash"] == hashed)
    assert entry["terminal_status"] == "failed"
    assert post(env, "key-a").status_code == 200  # still replayable: its terminal time is within 24 hours


# --- the OpenAPI contract ------------------------------------------------------------------------------------------


def test_the_responses_and_the_key_header_match_the_openapi_document(env):
    from tests.test_schema_validation import validate_payload, openapi

    operation = openapi["paths"]["/applications/{application_id}/assessment/reanalysis"]["post"]
    assert set(operation["responses"]) == {"200", "202", "401", "403", "404", "409", "422", "429", "503"}
    header = openapi["components"]["parameters"]["IdempotencyKey"]
    assert header["in"] == "header" and header["name"] == "Idempotency-Key" and header["required"] is True
    pattern = re.compile(header["schema"]["pattern"])
    assert all(pattern.fullmatch(key) for key in ("a", "x" * 64, "A-Za-z0-9_.:-"))
    assert not any(pattern.fullmatch(key) for key in ("", "x" * 65, "has space", "semi;colon"))
    created, replayed = post(env), post(env)
    assert (created.status_code, replayed.status_code) == (202, 200)
    validate_payload(created.json(), "ReanalysisRun")
    validate_payload(replayed.json(), "ReanalysisRun")
