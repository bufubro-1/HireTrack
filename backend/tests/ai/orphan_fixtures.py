"""Synthetic scenarios that leave AI assessment documents in every state the inventory must tell apart.

Built through the real worker code (and the same crash, takeover and slow-insert hooks as the worker
tests), not by hand-writing documents, so they stay faithful to what the worker leaves behind. Each
scenario uses its own application and its own injected clock; ``expected`` maps the attempt number of
each stored assessment to the class the inventory must give it at ``now``. Synthetic data only. Meant to
be shared with the independent acceptance of #146 (Umut).
"""

from dataclasses import dataclass, field

from bson import ObjectId

from app.ai.assessment_inventory import Classification as C
from app.ai.schemas import CandidateProfile
from tests.requirements.test_del0302_assessment_worker import (
    Clock,
    Crash,
    HookedProvider,
    SlowInserts,
    crash_on_publication,
    prepared,
    wrapped,
    work,
)


@dataclass
class Scenario:
    name: str
    application_id: ObjectId
    now: object
    expected: dict[int, C] = field(default_factory=dict)  # attempt number -> class at `now`


def resume_of(db, application_id):
    return db.applications.find_one({"_id": application_id})["resume"]


def _start(client, db, store, job_id, name):
    app_id, _ = prepared(client, store, db, job_id)
    return app_id, Clock(), name


def _crash_after_the_insert(db, store, app_id, clock):
    """The worker dies after storing its document and before the pointer commit."""

    try:
        work(wrapped(db, on_update=crash_on_publication), store, clock=clock, application_id=app_id)
    except Crash:
        pass
    else:  # pragma: no cover - the scenario would be wrong
        raise AssertionError("the crash hook did not fire")


def published(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "published")
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    return Scenario(name, app_id, clock.now, {1: C.REFERENCED})


def crashed_while_the_lease_is_live(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "crashed_lease_live")
    _crash_after_the_insert(db, store, app_id, clock)
    return Scenario(name, app_id, clock.now, {1: C.IN_FLIGHT})


def crashed_and_never_retried(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "crashed_lease_expired_no_retry")
    _crash_after_the_insert(db, store, app_id, clock)
    clock.advance(61)  # the 60 s lease is over and nobody reclaimed the job
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_UNPUBLISHED})


def crashed_then_retried(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "crashed_then_retried")
    _crash_after_the_insert(db, store, app_id, clock)
    clock.advance(61)
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_SUPERSEDED, 2: C.REFERENCED})


def stale_worker_overtaken(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "stale_worker_overtaken")
    stale_profile = CandidateProfile(
        skills=["synthetic-unpublished"], experience=[], education=[], total_experience_years=3
    )

    def take_over():
        clock.advance(61)  # the first worker's lease expires and a second worker wins the job
        work(db, store, clock=clock, application_id=app_id)

    stale = work(
        db, store, HookedProvider(on_assess=take_over, profile=stale_profile), clock, application_id=app_id
    )
    assert stale["committed"] is False
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_SUPERSEDED, 2: C.REFERENCED})


def slow_insert_past_the_expiry_then_retried(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "slow_insert_past_expiry")
    slow = wrapped(db, assessments=SlowInserts(db.ai_assessments, clock, 61))
    assert work(slow, store, clock=clock, application_id=app_id)["committed"] is False
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_SUPERSEDED, 2: C.REFERENCED})


class InsertThenFail:
    """An insert that the database applied but whose answer never reached the worker (a client timeout)."""

    def __init__(self, collection):
        self.collection = collection

    def insert_one(self, document, *args, **kwargs):
        self.collection.insert_one(document, *args, **kwargs)
        raise TimeoutError("synthetic client-side timeout")

    def __getattr__(self, name):
        return getattr(self.collection, name)


def insert_applied_but_reported_failed(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "insert_applied_reported_failed")
    try:
        work(wrapped(db, assessments=InsertThenFail(db.ai_assessments)), store, clock=clock, application_id=app_id)
    except TimeoutError:
        pass
    clock.advance(61)
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_SUPERSEDED, 2: C.REFERENCED})


def application_deleted(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "application_deleted")
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    db.applications.delete_one({"_id": app_id})
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_APPLICATION_MISSING})


def _replace_the_run(db, app_id):
    """What admitting a reanalysis does to the run fields (AI_REANALYSIS_CONTRACT.md section 3)."""

    old = resume_of(db, app_id)
    db.applications.update_one(
        {"_id": app_id},
        {
            "$set": {"resume.run_id": "f" * 32, "resume.processing_status": "pending", "resume.attempt": 0},
            "$unset": {
                "resume.assessment_id": "", "resume.lease_id": "", "resume.lease_expires_at": "",
                "resume.attempts": "", "resume.finished_at": "", "resume.anomaly_code": "",
            },
        },
    )
    return old


def replaced_run_without_history(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "replaced_run_without_history")
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    _replace_the_run(db, app_id)
    return Scenario(name, app_id, clock.now, {1: C.ORPHAN_REPLACED_RUN})


def replaced_run_kept_in_history(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "replaced_run_kept_in_history")
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    old = _replace_the_run(db, app_id)
    entry = {
        "run_id": old["run_id"], "run_kind": "initial", "processing_status": "completed",
        "anomaly_code": None, "assessment_id": old["assessment_id"],
        "requested_at": old["verified_at"], "finished_at": clock.now,
    }
    db.applications.update_one({"_id": app_id}, {"$push": {"ai_history": entry}})
    return Scenario(name, app_id, clock.now, {1: C.REFERENCED})


def legacy_document_without_an_attempt(client, db, store, job_id):
    app_id, clock, name = _start(client, db, store, job_id, "legacy_without_attempt")
    assert work(db, store, clock=clock, application_id=app_id)["committed"] is True
    db.ai_assessments.update_one({"application_id": app_id}, {"$unset": {"attempt": ""}})
    return Scenario(name, app_id, clock.now, {None: C.UNKNOWN})


ALL = (
    published,
    crashed_while_the_lease_is_live,
    crashed_and_never_retried,
    crashed_then_retried,
    stale_worker_overtaken,
    slow_insert_past_the_expiry_then_retried,
    insert_applied_but_reported_failed,
    application_deleted,
    replaced_run_without_history,
    replaced_run_kept_in_history,
    legacy_document_without_an_attempt,
)
