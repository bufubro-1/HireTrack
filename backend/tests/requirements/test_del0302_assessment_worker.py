"""DEL-03-02 / DEL-03-02-D01: the durable worker runs the AI pipeline and publishes by pointer.

Deterministic mongomock interleavings with the mock provider and synthetic data only; they
are not a demonstration against a real MongoDB server or a hosted model.
"""

import math
import os
import signal
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from bson import ObjectId
from pymongo.errors import PyMongoError

from app.ai.embeddings import (
    MATCHING_DIMENSIONS,
    MATCHING_MODEL,
    MATCHING_NORMALIZATION,
    MATCHING_TEXT_PREP_VERSION,
    EmbeddingMetadata,
)
from app.ai.gemini import GeminiProvider, ProviderRateLimited
from app.ai.provenance import job_criteria_version
from app.ai.provider import MockProvider, RealDataNotAllowed
from app.ai.runner import ProviderError, ProviderTimeout, SchemaMismatch
from app.ai.schemas import CandidateProfile
from app.application_workflow import StoredAssessment
from app.assessment_worker import process_one_assessment, sync_one_job_embedding
from app.attempt_watchdog import AttemptWatchdog
from app.resume_processing import claim_resume_job
from app.worker import run_loop
from app.worker_policy import INITIAL_MVP_POLICY, WorkerPolicy
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import accepted_resume, application_environment, staff_headers

NOW = datetime(2026, 11, 14, 9, 0, tzinfo=UTC)
REQUIRED = ["Python experience", "Kubernetes experience"]
PREFERRED = ["FastAPI knowledge"]
POLICY = WorkerPolicy(
    lease_seconds=60, max_lease_seconds=600, max_attempts=3, provider_timeout_seconds=5.0
)
HUMAN_FIELDS = ("state", "_transitions", "_notification_events")


class Clock:
    def __init__(self):
        self.now = NOW

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += timedelta(seconds=seconds)


class Crash(Exception):
    """Stands in for a worker process dying at a chosen point."""


def candidate_profile():
    return CandidateProfile(
        skills=["python", "fastapi"], experience=[], education=[], total_experience_years=3
    )


def prepared(client, store, db, job_id, *, qualifications=True):
    app_id, _, target = accepted_resume(client, store, job_id, make_pdf([LONG_EN]))
    if qualifications:
        db.job_requisitions.update_one(
            {}, {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}}
        )
    return app_id, target


def test_committed_ai_events_carry_deterministic_stage_provenance(monkeypatch):
    from json import loads

    from app.audit_materializer import materialize_batch

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        application_id, _ = prepared(client, store, db, job_id)
        assert work(db, store)["committed"]
    application = db.applications.find_one()
    run_id = application["resume"]["run_id"]
    application_id = str(application_id)
    events = [event for event in application["_audit"] if event["actor_type"] == "service"]
    identities = [loads(event["source_event_key"]) for event in events]
    assert identities == [
        [1, application_id, run_id, 1, "text_extraction", 1, "completed"],
        [1, application_id, run_id, 1, "profile_extraction", 1, "completed"],
        [1, application_id, run_id, 1, "assessment", 1, "completed"],
    ]
    first = materialize_batch(db, max_batch=20)
    second = materialize_batch(db, max_batch=20)
    assert first.failures == [] and second.failures == []
    assert second.replayed == first.inserted >= 3
    assert set(db.audit_records.distinct("source_event_key")) == {
        event["source_event_key"] for event in events
    }
    resume = application["resume"]
    assert {event["input_reference"] for event in events} == {
        f"{resume['object_key']}#{resume['object_version']}",
    }
    published, = [event for event in events if event["action"] == "ai.assessment.generated"]
    assert published["output_reference"] == str(resume["assessment_id"])


def work(db, store, provider=None, clock=None, **overrides):
    return process_one_assessment(
        db,
        store,
        provider or MockProvider(candidate_profile()),
        clock=clock or Clock(),
        sleep=lambda seconds: None,
        **{"policy": POLICY, "real_data": False, **overrides},
    )


def human_state(db):
    doc = db.applications.find_one()
    return {name: doc.get(name) for name in HUMAN_FIELDS}


def resume_of(db):
    return db.applications.find_one()["resume"]


class Apps:
    def __init__(self, collection, on_update=None, on_claim=None):
        self.collection = collection
        self.on_update = on_update
        self.on_claim = on_claim

    def find_one_and_update(self, query, update, *args, **kwargs):
        if self.on_claim:
            self.on_claim(update)
        return self.collection.find_one_and_update(query, update, *args, **kwargs)

    def update_one(self, query, update, *args, **kwargs):
        if self.on_update:
            self.on_update(update)
        return self.collection.update_one(query, update, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.collection, name)


class FailingJobs:
    def find_one(self, *args, **kwargs):
        raise RuntimeError("synthetic-private-content")


class SlowInserts:
    """Advances the injected clock while an assessment document is being stored."""

    def __init__(self, collection, clock, seconds):
        self.collection, self.clock, self.seconds = collection, clock, seconds

    def insert_one(self, document, *args, **kwargs):
        self.clock.advance(self.seconds)
        return self.collection.insert_one(document, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.collection, name)


def wrapped(db, *, on_update=None, jobs=None, assessments=None, embeddings=None, on_claim=None):
    return SimpleNamespace(
        applications=Apps(db.applications, on_update, on_claim),
        ai_assessments=assessments or db.ai_assessments,
        ai_embeddings=embeddings or db.ai_embeddings,
        job_requisitions=jobs or db.job_requisitions,
    )


def crash_on_publication(update):
    if "resume.assessment_id" in update.get("$set", {}):
        raise Crash()


class HookedProvider(MockProvider):
    """Runs `hook` once inside the chosen provider stage."""

    def __init__(self, *, on_profile=None, on_assess=None, profile=None):
        super().__init__(profile or candidate_profile())
        self.on_profile, self.on_assess = on_profile, on_assess
        self.assess_calls = 0

    def extract_profile(self, masked_text):
        hook, self.on_profile = self.on_profile, None
        if hook:
            hook()
        return super().extract_profile(masked_text)

    def assess(self, profile, required, preferred):
        self.assess_calls += 1
        hook, self.on_assess = self.on_assess, None
        if hook:
            hook()
        return super().assess(profile, required, preferred)


# --- publication by pointer -------------------------------------------------


def test_current_worker_publishes_the_assessment_through_the_pointer(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, target = prepared(client, store, db, job_id)
        before = human_state(db)
        outcome = work(db, store)
        assert outcome["committed"] is True and outcome["processing_status"] == "completed"
        assert "anomaly_code" not in outcome
        resume = resume_of(db)
        stored = db.ai_assessments.find_one({"application_id": app_id})
        assert resume["assessment_id"] == stored["_id"] and str(stored["_id"]) == outcome["assessment_id"]
        assert resume["processing_status"] == "completed" and "lease_id" not in resume
        assert stored["run_id"] == resume["run_id"] and stored["attempt"] == resume["attempt"] == 1
        StoredAssessment.model_validate(stored)
        stages = resume["attempts"][0]["stages"]
        assert [s["stage"] for s in stages] == ["text_extraction", "profile_extraction", "assessment"]
        headers, _ = staff_headers(db)
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        assert response.json()["run_id"] == resume["run_id"]
        assert response.json()["fit_rating"] == 65
        assert response.json()["advisory_only"] is True
        assert human_state(db) == before  # no human state, transition or notification change


def test_worker_reads_only_the_verified_object_version(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        _, target = prepared(client, store, db, job_id)
        original = resume_of(db)["object_version"]
        store.put(target["object_key"], b"not the verified object")
        assert work(db, store)["processing_status"] == "completed"
        assert store.reads[-1] == (target["object_key"], original)


def test_stored_documents_carry_no_resume_text_or_prompts(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        work(db, store)
        dump = repr(db.ai_assessments.find_one()) + repr(db.applications.find_one())
        assert LONG_EN[:40] not in dump


# --- stale and crashed attempts ---------------------------------------------


def test_a_stale_worker_stores_an_orphan_but_cannot_publish(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before, clock, winner = human_state(db), Clock(), {}

        def take_over():
            clock.advance(61)  # the first worker's 60 s lease is now expired
            winner["result"] = work(db, store, clock=clock)

        stale_profile = CandidateProfile(
            skills=["synthetic-unpublished"], experience=[], education=[], total_experience_years=3
        )
        stale = work(
            db, store, HookedProvider(on_assess=take_over, profile=stale_profile), clock
        )
        assert stale["committed"] is False and winner["result"]["committed"] is True
        resume = resume_of(db)
        documents = list(db.ai_assessments.find({"application_id": app_id}))
        assert len(documents) == 2  # the stale attempt left an identifiable orphan
        assert sorted(d["attempt"] for d in documents) == [1, 2]
        assert {d["run_id"] for d in documents} == {resume["run_id"]}
        published = db.ai_assessments.find_one({"_id": resume["assessment_id"]})
        assert published["attempt"] == 2
        assert [a["status"] for a in resume["attempts"]] == ["failed", "completed"]
        actions = [e["action"] for e in db.applications.find_one()["_audit"]]
        assert actions.count("ai.assessment.generated") == 1  # only the winner's events
        headers, _ = staff_headers(db)
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        assert response.json()["fit_rating"] == 65
        assert response.json()["profile"]["skills"] == ["python", "fastapi"]
        assert "synthetic-unpublished" not in response.text
        assert human_state(db) == before


def test_a_stale_worker_cannot_publish_while_the_new_owner_is_still_running(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before, clock, owner = human_state(db), Clock(), {}

        def new_owner_claims():
            clock.advance(61)
            # The new owner holds a live lease (to +121 s) and has not finished yet.
            owner["claim"] = claim_resume_job(db, lease_seconds=60, max_attempts=3, clock=clock)

        stale = work(db, store, HookedProvider(on_assess=new_owner_claims), clock)
        assert stale["committed"] is False
        resume = resume_of(db)
        # Run, status and expiry would all pass; only the lease id tells the owners apart.
        assert resume["processing_status"] == "processing"
        assert resume["lease_id"] == owner["claim"][1] and "assessment_id" not in resume
        assert [a["status"] for a in resume["attempts"]] == ["failed"]  # the cleanup record only
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1  # orphan
        assert human_state(db) == before


def test_publication_is_refused_when_the_logical_run_changed_mid_flight(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before = human_state(db)

        def run_replaced():  # e.g. a future reanalysis gives the application a new run
            db.applications.update_one({}, {"$set": {"resume.run_id": "replacement-run"}})

        outcome = work(db, store, HookedProvider(on_assess=run_replaced))
        assert outcome["committed"] is False
        resume = resume_of(db)
        assert resume["run_id"] == "replacement-run" and "assessment_id" not in resume
        assert resume["processing_status"] == "processing" and "attempts" not in resume
        assert human_state(db) == before


def test_a_crash_between_insert_and_pointer_commit_leaves_no_visible_result(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before, clock = human_state(db), Clock()
        with pytest.raises(Crash):
            work(wrapped(db, on_update=crash_on_publication), store, clock=clock)
        resume = resume_of(db)
        assert "assessment_id" not in resume  # nothing is published
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1  # orphan
        headers, _ = staff_headers(db)
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        assert response.json()["processing_status"] == "processing"
        assert not {"profile", "criteria", "fit_rating"} & response.json().keys()
        assert human_state(db) == before
        clock.advance(61)
        retry = work(db, store, clock=clock)
        assert retry["committed"] is True
        resume = resume_of(db)
        assert resume["run_id"] == retry["run_id"] and resume["attempt"] == 2
        assert resume["assessment_id"] != db.ai_assessments.find_one({"attempt": 1})["_id"]
        assert db.ai_assessments.find_one({"_id": resume["assessment_id"]})["attempt"] == 2
        assert [a["status"] for a in resume["attempts"]] == ["failed", "completed"]
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        assert response.json()["processing_status"] == "completed"
        assert response.json()["run_id"] == retry["run_id"]
        assert response.json()["fit_rating"] == 65
        assert human_state(db) == before


def test_a_worker_that_lost_its_lease_stops_before_storing_anything(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        clock = Clock()

        def take_over():
            clock.advance(61)
            work(db, store, clock=clock)

        provider = HookedProvider(on_profile=take_over)
        outcome = work(db, store, provider, clock)
        # The heartbeat before the next stage notices the lost lease and stops the run.
        assert outcome["committed"] is False and provider.assess_calls == 0
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1  # winner only


def test_publication_is_refused_at_the_exact_expiry_instant(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before, clock = human_state(db), Clock()
        provider = HookedProvider(on_assess=lambda: clock.advance(60))  # lease 60 s: expires now
        outcome = work(db, store, provider, clock)
        assert outcome["committed"] is False
        resume = resume_of(db)
        assert "assessment_id" not in resume and resume["processing_status"] == "processing"
        assert "attempts" not in resume and "_audit" not in db.applications.find_one()
        assert human_state(db) == before
        retry = work(db, store, clock=clock)  # reclaimed under the same logical run
        assert retry["committed"] is True and retry["run_id"] == outcome["run_id"]


@pytest.mark.parametrize("insert_seconds", [60, 61])
def test_publication_is_refused_when_the_lease_expires_during_the_insert(monkeypatch, insert_seconds):
    # Expiry is judged at publication time, after the document is stored, not at the moment
    # the pipeline finished. No takeover happens: the lease id and status still match.
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before, clock = human_state(db), Clock()
        slow = wrapped(db, assessments=SlowInserts(db.ai_assessments, clock, insert_seconds))
        outcome = work(slow, store, clock=clock)
        assert outcome["committed"] is False and outcome["assessment_id"] is None
        resume = resume_of(db)
        assert "assessment_id" not in resume and resume["processing_status"] == "processing"
        assert resume["lease_id"] and "attempts" not in resume
        assert "_audit" not in db.applications.find_one()
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1  # orphan only
        assert human_state(db) == before
        retry = work(db, store, clock=clock)  # reclaimed under the same logical run
        assert retry["committed"] is True and retry["run_id"] == outcome["run_id"]


def test_publication_during_a_slow_insert_is_accepted_while_the_lease_is_live(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock = Clock()
        slow = wrapped(db, assessments=SlowInserts(db.ai_assessments, clock, 59))
        assert work(slow, store, clock=clock)["committed"] is True
        resume = resume_of(db)
        # The recorded finish time is the publication instant, after the insert.
        assert resume["finished_at"].replace(tzinfo=UTC) == NOW + timedelta(seconds=59)
        assert resume["attempts"][0]["finished_at"].replace(tzinfo=UTC) == NOW + timedelta(seconds=59)


def test_publication_just_before_expiry_is_accepted(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock = Clock()
        provider = HookedProvider(on_assess=lambda: clock.advance(59))
        assert work(db, store, provider, clock)["committed"] is True


# --- renewal and competition -------------------------------------------------


def test_the_lease_is_renewed_between_stages(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, seen = Clock(), {}

        def observe():
            seen["expires_at"] = resume_of(db)["lease_expires_at"]

        provider = HookedProvider(
            on_profile=lambda: clock.advance(40), on_assess=observe
        )
        assert work(db, store, provider, clock)["committed"] is True
        assert seen["expires_at"].replace(tzinfo=UTC) == NOW + timedelta(seconds=100)


def test_a_competing_worker_cannot_start_the_same_run(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, rival = Clock(), {}
        provider = HookedProvider(on_assess=lambda: rival.update(result=work(db, store, clock=clock)))
        assert work(db, store, provider, clock)["committed"] is True
        assert rival["result"] is None  # live lease: nothing to claim
        assert resume_of(db)["attempt"] == 1
        assert db.ai_assessments.count_documents({}) == 1


# --- failures keep the application ------------------------------------------


def test_storage_interruption_is_retried_under_the_same_run(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        before = human_state(db)
        store.available = False
        first = work(db, store)
        assert first["processing_status"] == "failed"
        assert resume_of(db)["anomaly_code"] == "PROCESSING_INTERRUPTED"
        assert db.ai_assessments.count_documents({}) == 0
        store.available = True
        second = work(db, store)
        assert second["processing_status"] == "completed" and second["run_id"] == first["run_id"]
        assert "anomaly_code" not in resume_of(db)  # the earlier interruption is cleared
        assert human_state(db) == before


def test_provider_failure_preserves_the_application_without_a_rating(monkeypatch):
    class Failing(MockProvider):
        def extract_profile(self, masked_text):
            raise ProviderError("candidate@example.test private resume text")

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        before = human_state(db)
        outcome = work(db, store, Failing(candidate_profile()))
        assert outcome["processing_status"] == "failed"
        assert outcome["anomaly_code"] == "PROVIDER_ERROR"  # the worker loop cools down on it
        resume = resume_of(db)
        assert resume["anomaly_code"] == "PROVIDER_ERROR" and "assessment_id" not in resume
        assert db.ai_assessments.count_documents({}) == 0
        assert "candidate@example.test" not in repr(db.applications.find_one())
        assert human_state(db) == before
        assert work(db, store) is None  # a terminal pipeline failure is not re-claimed


def test_an_unexpected_error_is_interrupted_without_leaking_its_message(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        broken = wrapped(db, jobs=FailingJobs())
        assert work(broken, store)["processing_status"] == "failed"
        assert resume_of(db)["anomaly_code"] == "PROCESSING_INTERRUPTED"
        assert "synthetic-private-content" not in repr(db.applications.find_one())
        assert work(db, store)["processing_status"] == "completed"  # same run, next attempt


def test_a_requisition_without_criteria_is_uncertain_and_never_asks_the_provider(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id, qualifications=False)
        provider = HookedProvider()
        outcome = work(db, store, provider)
        assert outcome["processing_status"] == "uncertain" and provider.assess_calls == 0
        assert resume_of(db)["anomaly_code"] == "LOW_CONFIDENCE"


# --- guards -----------------------------------------------------------------


def test_real_data_is_refused_before_claiming_anything(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        with pytest.raises(RealDataNotAllowed):
            work(db, store, real_data=True)
        assert resume_of(db)["attempt"] == 0 and resume_of(db)["processing_status"] == "pending"


def test_a_dictionary_is_not_a_policy_and_nothing_is_claimed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        legacy = dict(lease_seconds=60, max_lease_seconds=600, max_attempts=3)
        with pytest.raises(TypeError):
            work(db, store, policy=legacy)
        assert resume_of(db)["attempt"] == 0


class NoTransport:
    def post_json(self, path, body, *, timeout):  # pragma: no cover - must never be reached here
        raise AssertionError("no provider call is expected in these tests")


def gemini_with_timeout(seconds):
    return GeminiProvider(
        model_id="synthetic-text-model-1", embedding_model_id="synthetic-embedding-model-1",
        transport=NoTransport(), timeout_seconds=seconds,
    )


@pytest.mark.parametrize("timeout", [91.0, 100.0, 120.0])
def test_a_provider_timeout_above_the_policy_is_refused_before_claiming(monkeypatch, timeout):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        with pytest.raises(ValueError):
            work(db, store, gemini_with_timeout(timeout), policy=INITIAL_MVP_POLICY)
        assert resume_of(db)["attempt"] == 0 and resume_of(db)["processing_status"] == "pending"


@pytest.mark.parametrize("timeout", [30.0, 89.5, 90.0])
def test_a_provider_timeout_within_the_policy_is_accepted(monkeypatch, timeout):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        work(db, store, gemini_with_timeout(timeout), policy=INITIAL_MVP_POLICY)
        assert resume_of(db)["attempt"] == 1  # it was claimed and ran


def test_the_policy_lease_length_is_applied_to_the_claim(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        seen = {}
        provider = HookedProvider(on_assess=lambda: seen.update(expires=resume_of(db)["lease_expires_at"]))
        assert work(db, store, provider, policy=INITIAL_MVP_POLICY)["committed"] is True
        assert seen["expires"].replace(tzinfo=UTC) == NOW + timedelta(seconds=315)


@pytest.mark.parametrize("embedding_timeout", [91.0, 100.0, 120.0])
def test_an_embedder_with_a_timeout_above_the_policy_is_refused_before_claiming(
    monkeypatch, embedding_timeout
):
    # PR #130 review: the optional embedding provider is a different object than the main one.
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        claims = []
        embedder = gemini_with_timeout(embedding_timeout).embed
        with pytest.raises(ValueError):
            work(
                wrapped(db, on_claim=claims.append), store, gemini_with_timeout(30.0),
                policy=INITIAL_MVP_POLICY, embedder=embedder,
            )
        assert claims == []  # refused before the claim write
        assert resume_of(db)["attempt"] == 0 and resume_of(db)["processing_status"] == "pending"


@pytest.mark.parametrize("embedding_timeout", [30.0, 90.0])
def test_an_embedder_within_the_policy_is_accepted(monkeypatch, embedding_timeout):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        embedder = gemini_with_timeout(embedding_timeout).embed
        work(db, store, gemini_with_timeout(30.0), policy=INITIAL_MVP_POLICY, embedder=embedder)
        assert resume_of(db)["attempt"] == 1  # claimed and ran


def test_a_main_provider_above_the_policy_is_still_refused_when_the_embedder_is_fine(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        with pytest.raises(ValueError):
            work(
                db, store, gemini_with_timeout(120.0), policy=INITIAL_MVP_POLICY,
                embedder=gemini_with_timeout(30.0).embed,
            )
        assert resume_of(db)["attempt"] == 0


def plain_embedder(timeout):
    def embedder(profile):
        return [0.1]

    embedder.timeout_seconds = timeout
    return embedder


@pytest.mark.parametrize("timeout", [91.0, 120.0])
def test_a_plain_embedder_declaring_a_timeout_above_the_policy_is_refused(monkeypatch, timeout):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        with pytest.raises(ValueError):
            work(db, store, policy=INITIAL_MVP_POLICY, embedder=plain_embedder(timeout))
        assert resume_of(db)["attempt"] == 0


@pytest.mark.parametrize("timeout", ["45", True, float("nan"), float("inf"), -1.0, 0, [45]])
def test_a_malformed_declared_timeout_is_refused_before_claiming(monkeypatch, timeout):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        with pytest.raises(ValueError):
            work(db, store, policy=INITIAL_MVP_POLICY, embedder=plain_embedder(timeout))
        assert resume_of(db)["attempt"] == 0


def test_an_embedder_that_declares_no_timeout_is_not_checked(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        outcome = work(db, store, policy=INITIAL_MVP_POLICY, embedder=lambda profile: [0.1])
        assert outcome["committed"] is True


def test_the_policy_lease_length_is_applied_to_the_claim_itself(monkeypatch):
    # The first heartbeat would hide a wrong claim length, so the claim write is captured directly.
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        claims = []
        work(wrapped(db, on_claim=claims.append), store, policy=INITIAL_MVP_POLICY)
        assert claims[0]["$set"]["resume.lease_expires_at"] == NOW + timedelta(seconds=315)


def test_the_policy_allows_three_total_attempts_per_logical_run(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        store.available = False
        outcomes = [work(db, store, policy=INITIAL_MVP_POLICY) for _ in range(3)]
        assert [o["processing_status"] for o in outcomes] == ["failed"] * 3
        assert len({o["run_id"] for o in outcomes}) == 1
        assert work(db, store, policy=INITIAL_MVP_POLICY) is None  # no fourth claim
        resume = resume_of(db)
        assert resume["attempt"] == 3 and resume["processing_status"] == "failed"
        assert resume["anomaly_code"] == "PROCESSING_INTERRUPTED"


def test_a_smaller_attempt_limit_in_the_policy_is_respected(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        store.available = False
        single = WorkerPolicy(
            lease_seconds=60, max_lease_seconds=600, max_attempts=1, provider_timeout_seconds=5.0
        )
        assert work(db, store, policy=single)["processing_status"] == "failed"
        assert work(db, store, policy=single) is None
        assert resume_of(db)["attempt"] == 1


def test_the_policy_ceiling_limits_renewal(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, seen = Clock(), {}
        capped = WorkerPolicy(
            lease_seconds=60, max_lease_seconds=60, max_attempts=3, provider_timeout_seconds=5.0
        )
        provider = HookedProvider(
            on_profile=lambda: clock.advance(40),  # a renewal before the next stage would reach +100
            on_assess=lambda: seen.update(expires=resume_of(db)["lease_expires_at"]),
        )
        work(db, store, provider, clock, policy=capped)
        assert seen["expires"].replace(tzinfo=UTC) == NOW + timedelta(seconds=60)  # the ceiling holds


# --- the attempt watchdog hook (#142 / KAA-02) ----------------------------------------------


class Mono:
    """A monotonic clock that never moves, and a recorder of what the watchdog asks the timer to do."""

    def __init__(self):
        self.now = 5000.0
        self.timer = []

    def __call__(self):
        return self.now


class SpyWatchdog(AttemptWatchdog):
    def __init__(self, mono):
        super().__init__(monotonic=mono, set_timer=mono.timer.append)
        self.events = []

    def ensure_ready(self):
        self.events.append(("ready", None))
        super().ensure_ready()

    def arm(self, **times):
        self.events.append(("arm", times))
        super().arm(**times)

    def extend(self, **times):
        self.events.append(("extend", times))
        super().extend(**times)

    def disarm(self):
        self.events.append(("disarm", None))
        super().disarm()

    def kinds(self):
        return [kind for kind, _ in self.events]


class SlowResponses:
    """The applications collection, whose answers reach the worker late (the #167 review case).

    The write has happened when the clock moves: the database persisted the claim or the renewal
    first, and the response arrived `delay` seconds later.
    """

    def __init__(self, collection, clock, *, claim_delay, renew_delay):
        self.collection, self.clock = collection, clock
        self.claim_delay, self.renew_delay = claim_delay, renew_delay

    def find_one_and_update(self, *args, **kwargs):
        result = self.collection.find_one_and_update(*args, **kwargs)
        if result is not None:
            self.clock.advance(self.claim_delay)
        return result

    def update_one(self, query, update, *args, **kwargs):
        result = self.collection.update_one(query, update, *args, **kwargs)
        fields = update.get("$set", {})
        if "resume.lease_expires_at" in fields and "resume.processing_status" not in fields:
            self.clock.advance(self.renew_delay)  # a renewal, not a commit
        return result

    def __getattr__(self, name):
        return getattr(self.collection, name)


def slow(db, clock, **delays):
    return SimpleNamespace(
        applications=SlowResponses(db.applications, clock, **delays),
        ai_assessments=db.ai_assessments,
        job_requisitions=db.job_requisitions,
    )


def test_the_watchdog_is_checked_then_armed_from_the_persisted_lease_extended_and_disarmed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, mono = Clock(), Mono()
        dog = SpyWatchdog(mono)
        assert work(db, store, clock=clock, watchdog=dog)["committed"] is True
        assert dog.kinds() == ["ready", "arm", "extend", "extend", "extend", "disarm"]  # three stages
        arm = dog.events[1][1]
        assert arm["lease_expires_at"] == NOW + timedelta(seconds=60) and arm["now"] == NOW
        assert mono.timer == [65.0, 65.0, 65.0, 65.0, 0]  # lease 60 s + the 5 s grace, then cancelled
        assert dog.armed is False


def test_a_slow_claim_response_shortens_the_timer_and_a_slow_renewal_response_too(monkeypatch):
    """The timer follows the persisted expiry, not the moment each response arrived (PR #167 review)."""

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, mono = Clock(), Mono()
        dog = SpyWatchdog(mono)
        work(slow(db, clock, claim_delay=12, renew_delay=3), store, clock=clock, watchdog=dog)
        # claim: expiry NOW+60, response at NOW+12 -> 48 s left + 5 s grace
        assert mono.timer[0] == 53.0
        # each renewal was granted 60 s after it started (at NOW+12, +15, +18...), the response 3 s later
        assert mono.timer[1:4] == [62.0, 62.0, 62.0]
        assert mono.timer[-1] == 0


def test_the_ceiling_keeps_the_timer_anchored_to_the_claim_start_whatever_the_delays(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, mono = Clock(), Mono()
        dog = SpyWatchdog(mono)
        capped = WorkerPolicy(lease_seconds=60, max_lease_seconds=60, max_attempts=3, provider_timeout_seconds=5.0)
        work(slow(db, clock, claim_delay=12, renew_delay=3), store, clock=clock, policy=capped, watchdog=dog)
        # the persisted expiry stops at the ceiling, NOW+60, so every timer is 48 s + 5 s from NOW+12
        assert mono.timer[:4] == [53.0, 53.0, 53.0, 53.0]


def test_a_lost_lease_disarms_the_watchdog_without_extending_it(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        clock, dog = Clock(), SpyWatchdog(Mono())

        def take_over():
            clock.advance(61)
            work(db, store, clock=clock)

        outcome = work(db, store, HookedProvider(on_profile=take_over), clock, watchdog=dog)
        assert outcome["committed"] is False
        kinds = dog.kinds()
        assert kinds[:2] == ["ready", "arm"] and kinds[-1] == "disarm"
        assert kinds.count("extend") == 2  # the heartbeat that found the lease lost did not extend
        assert dog.armed is False


def test_a_crash_during_publication_still_disarms_the_watchdog(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        dog = SpyWatchdog(Mono())
        with pytest.raises(Crash):
            work(wrapped(db, on_update=crash_on_publication), store, watchdog=dog)
        assert dog.kinds()[-1] == "disarm" and dog.armed is False


def test_an_unexpected_pipeline_error_disarms_the_watchdog(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        dog = SpyWatchdog(Mono())
        outcome = work(wrapped(db, jobs=FailingJobs()), store, watchdog=dog)
        assert outcome["processing_status"] == "failed"
        assert dog.kinds() == ["ready", "arm", "disarm"]  # failed before the first stage
        assert dog.armed is False


def test_the_watchdog_is_checked_but_never_armed_when_nothing_is_claimed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        dog = SpyWatchdog(Mono())
        assert work(db, store, watchdog=dog) is None
        assert dog.kinds() == ["ready"]


def test_the_watchdog_is_not_armed_when_real_data_is_refused(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        dog = SpyWatchdog(Mono())
        with pytest.raises(RealDataNotAllowed):
            work(db, store, real_data=True, watchdog=dog)
        assert "arm" not in dog.kinds() and resume_of(db)["attempt"] == 0


def test_something_that_is_not_a_watchdog_is_refused_before_claiming(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        with pytest.raises(ValueError):
            work(db, store, watchdog=object())
        assert resume_of(db)["attempt"] == 0


@pytest.mark.skipif(not hasattr(signal, "SIGALRM"), reason="needs SIGALRM")
def test_an_ignored_sigalrm_is_refused_before_a_claim_is_consumed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        dog, previous = SpyWatchdog(Mono()), signal.getsignal(signal.SIGALRM)
        signal.signal(signal.SIGALRM, signal.SIG_IGN)
        try:
            with pytest.raises(RuntimeError):
                work(db, store, watchdog=dog)
        finally:
            signal.signal(signal.SIGALRM, previous)
        resume = resume_of(db)
        assert resume["processing_status"] == "pending" and resume["attempt"] == 0  # no claim was spent
        assert dog.kinds() == ["ready"]


@pytest.mark.skipif(
    not (hasattr(signal, "pthread_sigmask") and hasattr(signal, "SIGALRM")), reason="needs signal masks"
)
def test_a_blocked_sigalrm_is_refused_before_a_claim_is_consumed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        dog = SpyWatchdog(Mono())
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
        try:
            with pytest.raises(RuntimeError, match="blocked"):
                work(db, store, watchdog=dog)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        resume = resume_of(db)
        assert resume["processing_status"] == "pending" and resume["attempt"] == 0  # no claim was spent
        assert dog.kinds() == ["ready"] and dog.armed is False


def test_running_as_process_id_one_is_refused_before_a_claim_is_consumed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        dog = SpyWatchdog(Mono())
        monkeypatch.setattr(os, "getpid", lambda: 1)
        with pytest.raises(RuntimeError, match="init"):
            work(db, store, watchdog=dog)
        resume = resume_of(db)
        assert resume["processing_status"] == "pending" and resume["attempt"] == 0


def test_without_a_watchdog_the_worker_behaves_as_before(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        assert work(db, store)["committed"] is True


# --- fenced ai_embeddings persistence and job embedding sync (#100 Phase B) ----------------


def matching_metadata(index_version: str = "idx-v1") -> EmbeddingMetadata:
    return EmbeddingMetadata(
        model=MATCHING_MODEL,
        dimensions=MATCHING_DIMENSIONS,
        normalization=MATCHING_NORMALIZATION,
        text_prep_version=MATCHING_TEXT_PREP_VERSION,
        index_version=index_version,
    )


def synthetic_vector(scale: float = 3.0) -> list[float]:
    return [scale if index == 0 else 0.0 for index in range(MATCHING_DIMENSIONS)]


def matching_embedder(vector=None, *, model_version: str = MATCHING_MODEL):
    def embed(profile):
        return list(synthetic_vector() if vector is None else vector)

    embed.embedding_model_version = model_version
    return embed


class FailingEmbeddings:
    def insert_one(self, document, *args, **kwargs):
        raise PyMongoError("synthetic-embedding-driver-secret")


class JobEmbeddingProvider(MockProvider):
    def __init__(self, *, vector=None, error=None, profile=None):
        super().__init__(profile or candidate_profile())
        self.vector = synthetic_vector() if vector is None else vector
        self.error = error
        self.job_calls = []

    def embed_job(self, qualifications):
        self.job_calls.append(qualifications)
        if self.error is not None:
            raise self.error
        return list(self.vector)


def test_process_one_assessment_persists_normalized_ai_embedding_when_metadata_configured(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before = human_state(db)
        metadata = matching_metadata()
        outcome = work(
            db,
            store,
            embedder=matching_embedder(),
            embedding_metadata=metadata,
        )
        assert outcome["committed"] is True and outcome["processing_status"] == "completed"
        resume = resume_of(db)
        stored_assessment = db.ai_assessments.find_one({"_id": resume["assessment_id"]})
        assert "vector" not in stored_assessment
        stored_embedding = db.ai_embeddings.find_one({"assessment_id": resume["assessment_id"]})
        assert stored_embedding is not None
        assert stored_embedding["application_id"] == app_id
        assert stored_embedding["run_id"] == resume["run_id"]
        assert stored_embedding["assessment_id"] == resume["assessment_id"]
        assert stored_embedding["job_id"] == ObjectId(job_id)
        for key, value in metadata.document_fields().items():
            assert stored_embedding[key] == value
        assert len(stored_embedding["vector"]) == MATCHING_DIMENSIONS
        assert math.isclose(math.hypot(*stored_embedding["vector"]), 1.0, rel_tol=1e-9, abs_tol=1e-9)
        assert stored_embedding["vector"][0] == pytest.approx(1.0)
        assert stored_embedding["created_at"].replace(tzinfo=UTC) == NOW
        assert human_state(db) == before


@pytest.mark.parametrize(
    "bad_metadata",
    [
        object(),
        {"model": MATCHING_MODEL},
        EmbeddingMetadata(
            model="other-model",
            dimensions=MATCHING_DIMENSIONS,
            normalization=MATCHING_NORMALIZATION,
            text_prep_version=MATCHING_TEXT_PREP_VERSION,
            index_version="idx-v1",
        ),
        EmbeddingMetadata(
            model=MATCHING_MODEL,
            dimensions=1536,
            normalization=MATCHING_NORMALIZATION,
            text_prep_version=MATCHING_TEXT_PREP_VERSION,
            index_version="idx-v1",
        ),
        EmbeddingMetadata(
            model=MATCHING_MODEL,
            dimensions=MATCHING_DIMENSIONS,
            normalization=MATCHING_NORMALIZATION,
            text_prep_version=MATCHING_TEXT_PREP_VERSION,
            index_version="bad version!",
        ),
    ],
)
def test_process_one_assessment_rejects_invalid_embedding_metadata_before_claiming(monkeypatch, bad_metadata):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        claims = []
        with pytest.raises(ValueError, match="embedding_metadata"):
            work(
                wrapped(db, on_claim=claims.append),
                store,
                embedder=matching_embedder(),
                embedding_metadata=bad_metadata,
            )
        assert claims == []
        assert resume_of(db)["attempt"] == 0 and resume_of(db)["processing_status"] == "pending"


def test_embedding_persistence_failure_does_not_block_or_leak_into_assessment_publication(monkeypatch, caplog):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        before = human_state(db)
        outcome = work(
            wrapped(db, embeddings=FailingEmbeddings()),
            store,
            embedder=matching_embedder(),
            embedding_metadata=matching_metadata(),
        )
        assert outcome["committed"] is True and outcome["processing_status"] == "completed"
        resume = resume_of(db)
        assert resume["assessment_id"] == db.ai_assessments.find_one({"application_id": app_id})["_id"]
        assert db.ai_embeddings.count_documents({}) == 0
        dump = repr(db.applications.find_one()) + repr(db.ai_assessments.find_one()) + caplog.text
        assert "synthetic-embedding-driver-secret" not in dump
        assert human_state(db) == before


def test_lost_lease_leaves_ai_embedding_as_unreferenced_orphan(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        clock = Clock()
        metadata = matching_metadata()
        # Advance clock past the 60 s lease during assessment insert so the fenced update fails.
        slow_db = wrapped(db, assessments=SlowInserts(db.ai_assessments, clock, 61))
        outcome = work(
            slow_db,
            store,
            clock=clock,
            embedder=matching_embedder(),
            embedding_metadata=metadata,
        )
        assert outcome["committed"] is False and outcome["assessment_id"] is None
        assert "assessment_id" not in resume_of(db)
        orphan_assessment = db.ai_assessments.find_one({"application_id": app_id})
        orphan_embedding = db.ai_embeddings.find_one({"application_id": app_id})
        assert orphan_assessment is not None and orphan_embedding is not None
        assert orphan_embedding["assessment_id"] == orphan_assessment["_id"]


def test_mismatched_embedder_model_skips_ai_embeddings_without_failing_assessment(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        outcome = work(
            db,
            store,
            embedder=matching_embedder(model_version="other-embedding-model"),
            embedding_metadata=matching_metadata(),
        )
        assert outcome["committed"] is True
        assert db.ai_embeddings.count_documents({}) == 0


def test_sync_one_job_embedding_embeds_once_skips_existing_and_reembeds_on_criteria_change(monkeypatch):
    with application_environment(monkeypatch) as (_, db, _, job_id, _):
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
        )
        provider = JobEmbeddingProvider()
        metadata = matching_metadata()
        clock = Clock()

        first = sync_one_job_embedding(db, provider, embedding_metadata=metadata, real_data=False, clock=clock)
        expected_v1 = job_criteria_version(REQUIRED, PREFERRED)
        assert first == {"job_id": job_id, "job_criteria_version": expected_v1, "status": "completed"}
        assert len(provider.job_calls) == 1
        stored = db.ai_job_embeddings.find_one({"job_id": ObjectId(job_id), "job_criteria_version": expected_v1})
        assert stored is not None
        for key, value in metadata.document_fields().items():
            assert stored[key] == value
        assert len(stored["vector"]) == MATCHING_DIMENSIONS
        assert math.isclose(math.hypot(*stored["vector"]), 1.0, rel_tol=1e-9, abs_tol=1e-9)
        assert stored["created_at"].replace(tzinfo=UTC) == NOW

        # Second call sees the existing version and skips without calling the provider.
        assert sync_one_job_embedding(db, provider, embedding_metadata=metadata, real_data=False, clock=clock) is None
        assert len(provider.job_calls) == 1

        # Changing qualifications changes job_criteria_version and triggers a new job embedding.
        updated_required = ["Python experience", "MongoDB experience"]
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": updated_required, "preferred": PREFERRED}}},
        )
        expected_v2 = job_criteria_version(updated_required, PREFERRED)
        assert expected_v2 != expected_v1
        clock.advance(30)
        second = sync_one_job_embedding(db, provider, embedding_metadata=metadata, real_data=False, clock=clock)
        assert second == {"job_id": job_id, "job_criteria_version": expected_v2, "status": "completed"}
        assert len(provider.job_calls) == 2
        assert db.ai_job_embeddings.count_documents({"job_id": ObjectId(job_id)}) == 2


@pytest.mark.parametrize("failure_count", [1, 13])
def test_run_loop_defers_failed_job_embedding_and_keeps_later_requisitions_moving(monkeypatch, failure_count):
    failing_skills = [f"Synthetic skill {i}" for i in range(failure_count)]
    healthy_skill = "Synthetic healthy skill"
    job_ids = {skill: ObjectId() for skill in [*failing_skills, healthy_skill]}
    elapsed = 0.0
    attempts = []
    failed_once = set()

    class Stop:
        def is_set(self):
            return elapsed >= 60 + failure_count * 5

        def wait(self, seconds):
            nonlocal elapsed
            elapsed += seconds
            return self.is_set()

    class Provider(JobEmbeddingProvider):
        def embed_job(self, qualifications):
            skill = qualifications.required[0]
            attempts.append((skill, elapsed))
            if skill in failing_skills and skill not in failed_once:
                failed_once.add(skill)
                raise SchemaMismatch("synthetic provider failure")
            return super().embed_job(qualifications)

    monkeypatch.setattr("app.assessment_worker.time", SimpleNamespace(monotonic=lambda: elapsed))
    with application_environment(monkeypatch) as (_, db, store, _, _):
        db.job_requisitions.insert_many(
            [
                {"_id": job_id, "status": "published", "qualifications": {"required": [skill]}}
                for skill, job_id in job_ids.items()
            ]
        )
        assert run_loop(
            db,
            store,
            Provider(),
            stop=Stop(),
            policy=INITIAL_MVP_POLICY,
            poll_seconds=5,
            embedding_metadata=matching_metadata(),
            process=lambda *args, **kwargs: None,
        ) == 0
        expected_first_attempts = [(skill, i * 5) for i, skill in enumerate(job_ids)]
        expected_retries = [
            (skill, max(failure_count * 5, 60 + i * 5))
            for i, skill in enumerate(failing_skills)
        ]
        assert attempts == expected_first_attempts + expected_retries
        assert set(db.ai_job_embeddings.distinct("job_id")) == set(job_ids.values())


def test_sync_one_job_embedding_skips_empty_qualifications_and_unpublished_requisitions(monkeypatch):
    with application_environment(monkeypatch) as (_, db, _, job_id, _):
        # The seeded published job starts with empty qualifications.
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": ["   "], "preferred": []}}},
        )
        db.job_requisitions.insert_one(
            {
                "_id": ObjectId(),
                "status": "draft",
                "qualifications": {"required": REQUIRED, "preferred": PREFERRED},
            }
        )
        provider = JobEmbeddingProvider()
        outcome = sync_one_job_embedding(db, provider, embedding_metadata=matching_metadata(), real_data=False)
        assert outcome is None
        assert provider.job_calls == []
        assert db.ai_job_embeddings.count_documents({}) == 0


def test_sync_one_job_embedding_enforces_real_data_guard_and_metadata_validation(monkeypatch):
    with application_environment(monkeypatch) as (_, db, _, job_id, _):
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
        )
        provider = JobEmbeddingProvider()
        with pytest.raises(RealDataNotAllowed):
            sync_one_job_embedding(db, provider, embedding_metadata=matching_metadata(), real_data=True)
        assert provider.job_calls == []

        with pytest.raises(ValueError, match="embedding_metadata"):
            sync_one_job_embedding(db, provider, embedding_metadata="invalid", real_data=False)
        assert provider.job_calls == []

        # Provider without callable embed_job returns None safely.
        assert (
            sync_one_job_embedding(db, MockProvider(), embedding_metadata=matching_metadata(), real_data=False)
            is None
        )


@pytest.mark.parametrize(
    ("error", "expected_code"),
    [
        (ProviderTimeout("secret-timeout-detail"), "PROVIDER_TIMEOUT"),
        (ProviderError("secret-provider-detail"), "PROVIDER_ERROR"),
        (ProviderRateLimited("secret-rate-limit-detail"), "PROVIDER_ERROR"),
        (SchemaMismatch("secret-schema-detail"), "EMBEDDING_FAILED"),
        (ValueError("secret-vector-detail"), "EMBEDDING_FAILED"),
    ],
)
def test_sync_one_job_embedding_returns_sanitized_failure_on_provider_and_schema_errors(
    monkeypatch, error, expected_code
):
    with application_environment(monkeypatch) as (_, db, _, job_id, _):
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
        )
        provider = JobEmbeddingProvider(error=error)
        outcome = sync_one_job_embedding(db, provider, embedding_metadata=matching_metadata(), real_data=False)
        assert outcome == {"job_id": job_id, "status": "failed", "anomaly_code": expected_code}
        assert "secret-" not in repr(outcome)


def test_sync_one_job_embedding_returns_sanitized_failure_on_pymongo_error(monkeypatch):
    with application_environment(monkeypatch) as (_, db, _, job_id, _):
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
        )

        class BrokenJobEmbeddings:
            def find_one(self, *args, **kwargs):
                return None

            def update_one(self, *args, **kwargs):
                raise PyMongoError("secret-mongodb-uri-detail")

        broken_db = SimpleNamespace(
            job_requisitions=db.job_requisitions,
            ai_job_embeddings=BrokenJobEmbeddings(),
        )
        provider = JobEmbeddingProvider()
        outcome = sync_one_job_embedding(broken_db, provider, embedding_metadata=matching_metadata(), real_data=False)
        assert outcome == {"job_id": job_id, "status": "failed", "anomaly_code": "EMBEDDING_FAILED"}
        assert "secret-mongodb-uri-detail" not in repr(outcome)
