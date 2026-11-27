"""DEL-03-04 (#100) Phase B offline end-to-end semantic matching & reanalysis lifecycle acceptance suite.

Synthetic data and mongomock / stubbed Atlas ``$vectorSearch`` only. This suite verifies
worker -> MongoDB -> reanalysis -> semantic matching API -> OpenAPI validation -> #146 inventory
-> static Atlas index JSON without contacting any hosted MongoDB Atlas cluster or Gemini API.
"""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from app import reanalysis
from app.ai.assessment_inventory import (
    Classification,
    classify_embedding,
    inventory_embeddings,
)
from app.ai.embeddings import (
    MATCHING_DIMENSIONS,
    MATCHING_MODEL,
    MATCHING_NORMALIZATION,
    MATCHING_TEXT_PREP_VERSION,
    EmbeddingMetadata,
    normalized_embedding,
)
from app.ai.provider import MockProvider
from app.ai.runner import ProviderError
from app.ai.schemas import CandidateProfile
from app.assessment_worker import sync_one_job_embedding
from bson import ObjectId
from pymongo.errors import OperationFailure
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import (
    application_environment,
    complete,
    initiate,
    staff_headers,
    submit,
    synthetic_settings,
)
from tests.candidate_access_support import (
    CaptureCodeSender,
    candidate_headers,
    candidate_settings,
    exchange_code,
    request_code,
)
from tests.requirements.test_del0302_assessment_worker import (
    HUMAN_FIELDS,
    PREFERRED,
    REQUIRED,
    Clock,
    JobEmbeddingProvider,
    SlowInserts,
    matching_embedder,
    prepared,
    work,
    wrapped,
)
from tests.test_schema_validation import validate_payload

INDEX_NAME = "ix_ai_embeddings_vector"
INDEX_VERSION = "atlas-vec-v1"
METADATA = EmbeddingMetadata(
    model=MATCHING_MODEL,
    dimensions=MATCHING_DIMENSIONS,
    normalization=MATCHING_NORMALIZATION,
    text_prep_version=MATCHING_TEXT_PREP_VERSION,
    index_version=INDEX_VERSION,
)
REPO_ROOT = Path(__file__).resolve().parents[3]
ATLAS_INDEX_SPEC_PATH = REPO_ROOT / "infra" / "atlas" / "ai_embeddings_vector_index.json"


def _matching_settings(**overrides):
    return synthetic_settings(
        semantic_matching_enabled=True,
        atlas_vector_index_name=INDEX_NAME,
        atlas_vector_index_version=INDEX_VERSION,
        **overrides,
    )


def _direction(*components: float) -> list[float]:
    if len(components) > MATCHING_DIMENSIONS:
        raise ValueError("Too many vector components")
    return [*components, *([0.0] * (MATCHING_DIMENSIONS - len(components)))]


def _dot(left: list[float], right: list[float]) -> float:
    return sum(a * b for a, b in zip(left, right, strict=True))


def _submit_verified_application(client, store, job_id: str, *, full_name: str, email: str, phone: str) -> ObjectId:
    pdf_bytes = make_pdf([LONG_EN])
    created = submit(client, job_id, full_name=full_name, email=email, phone=phone)
    assert created.status_code == 201, created.text
    grant = created.json()
    target = initiate(client, grant, pdf_bytes).json()
    store.put(target["object_key"], pdf_bytes)
    completed = complete(client, grant, target)
    assert completed.status_code == 202, completed.text
    return ObjectId(grant["application"]["id"])


def _snapshot_human_pipeline(db, app_ids: list[ObjectId]) -> dict[ObjectId, dict]:
    snapshot = {}
    for app_id in app_ids:
        doc = db.applications.find_one({"_id": app_id})
        assert doc is not None
        snapshot[app_id] = {field: doc.get(field) for field in HUMAN_FIELDS}
    return snapshot


def _matches_prefilter(doc: dict, prefilter: dict) -> bool:
    for key, expected in prefilter.items():
        if isinstance(expected, dict) and "$in" in expected:
            if doc.get(key) not in expected["$in"]:
                return False
        else:
            value = doc.get(key)
            if type(value) is not type(expected) or value != expected:
                return False
    return True


def _project_hit(doc: dict, score: float, project_stage: dict) -> dict:
    hit = {
        field: doc[field]
        for field, include in project_stage.items()
        if include == 1 and field in doc
    }
    hit["similarity_score"] = score
    return hit


def _install_vector_search_stub(
    monkeypatch,
    db,
    *,
    captured_pipelines: list | None = None,
    extra_hits_factory=None,
    ignore_prefilter: bool = False,
):
    """Stub ``db.ai_embeddings.aggregate`` with strict Atlas ``$vectorSearch`` assertions."""

    def fake_aggregate(pipeline):
        assert isinstance(pipeline, list) and len(pipeline) == 2
        search_stage = pipeline[0]
        project_stage = pipeline[1]
        assert set(search_stage) == {"$vectorSearch"}
        assert set(project_stage) == {"$project"}

        vs = search_stage["$vectorSearch"]
        assert vs["index"] == INDEX_NAME
        assert vs["path"] == "vector"
        query_vector = vs["queryVector"]
        assert isinstance(query_vector, list) and len(query_vector) == MATCHING_DIMENSIONS
        assert all(isinstance(v, float) and math.isfinite(v) for v in query_vector)
        assert math.isclose(math.hypot(*query_vector), 1.0, rel_tol=1e-6, abs_tol=1e-6)

        prefilter = vs["filter"]
        assert isinstance(prefilter, dict)
        assert set(prefilter) == {
            "job_id",
            "application_id",
            "assessment_id",
            "model",
            "dimensions",
            "normalization",
            "text_prep_version",
            "index_version",
        }
        assert isinstance(prefilter["job_id"], ObjectId)
        assert isinstance(prefilter["application_id"], dict)
        assert set(prefilter["application_id"]) == {"$in"}
        assert all(isinstance(aid, ObjectId) for aid in prefilter["application_id"]["$in"])
        for key, value in METADATA.document_fields().items():
            assert type(prefilter[key]) is type(value) and prefilter[key] == value

        proj = project_stage["$project"]
        assert proj.get("_id") == 0
        assert "vector" not in proj
        assert proj.get("similarity_score") == {"$meta": "vectorSearchScore"}

        if captured_pipelines is not None:
            captured_pipelines.append(pipeline)

        hits = []
        for doc in db.ai_embeddings.find({}):
            if not ignore_prefilter and not _matches_prefilter(doc, prefilter):
                continue
            score = _dot(query_vector, doc["vector"])
            hits.append(_project_hit(doc, score, proj))

        if extra_hits_factory is not None:
            hits.extend(extra_hits_factory(vs, proj))

        hits.sort(key=lambda item: item["similarity_score"], reverse=True)
        return hits[: vs["limit"]]

    monkeypatch.setattr(db.ai_embeddings, "aggregate", fake_aggregate)


class _FailingProvider(MockProvider):
    def extract_profile(self, masked_text: str) -> CandidateProfile:
        raise ProviderError("synthetic-private-provider-failure-detail")


# --- 1. Worker-to-API full semantic matching flow -----------------------------------------------


def test_worker_to_api_full_semantic_matching_flow(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_a_id,
        _,
    ):
        clock = Clock()
        job_a_oid = ObjectId(job_a_id)
        db.job_requisitions.update_one(
            {"_id": job_a_oid},
            {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
        )
        job_b_oid = db.job_requisitions.insert_one(
            {
                "status": "published",
                "title": "Synthetic Job B",
                "qualifications": {"required": ["Go experience"], "preferred": ["gRPC"]},
            }
        ).inserted_id
        job_b_id = str(job_b_oid)

        # Submit two synthetic applications for Job A (using prepared + named submission) and one for Job B.
        app_a1_id, _ = prepared(client, store, db, job_a_id, qualifications=False)
        db.applications.update_one(
            {"_id": app_a1_id},
            {
                "$set": {
                    "candidate": {
                        "full_name": "Synthetic Candidate Alpha",
                        "email": "alpha@example.com",
                        "phone": "+905550000001",
                    }
                }
            },
        )
        app_a2_id = _submit_verified_application(
            client,
            store,
            job_a_id,
            full_name="Synthetic Candidate Beta",
            email="beta@example.com",
            phone="+905550000002",
        )
        app_b1_id = _submit_verified_application(
            client,
            store,
            job_b_id,
            full_name="Synthetic Candidate Gamma",
            email="gamma@example.com",
            phone="+905550000003",
        )

        # Process all three applications with distinct synthetic vectors (no post-worker mutation).
        vectors_by_app = {
            str(app_a1_id): _direction(0.95, 0.31225),
            str(app_a2_id): _direction(0.2, 0.979796),
            str(app_b1_id): _direction(1.0, 0.0),  # identical to Job A vector, but belongs to Job B
        }
        processed_ids = []
        for expected_app_id in (str(app_a1_id), str(app_a2_id), str(app_b1_id)):
            outcome = work(
                db,
                store,
                clock=clock,
                embedder=matching_embedder(vectors_by_app[expected_app_id]),
                embedding_metadata=METADATA,
            )
            assert outcome["committed"] is True
            assert outcome["processing_status"] == "completed"
            assert outcome["application_id"] == expected_app_id
            processed_ids.append(outcome["application_id"])
            clock.advance(10)
        assert processed_ids == [str(app_a1_id), str(app_a2_id), str(app_b1_id)]

        # Confirm the worker itself persisted ai_assessments and L2-normalized ai_embeddings.
        for app_oid in (app_a1_id, app_a2_id, app_b1_id):
            app_doc = db.applications.find_one({"_id": app_oid})
            emb_doc = db.ai_embeddings.find_one({"assessment_id": app_doc["resume"]["assessment_id"]})
            assert emb_doc is not None
            assert db.ai_assessments.find_one({"_id": app_doc["resume"]["assessment_id"]}) is not None
            assert emb_doc["vector"] == pytest.approx(
                list(normalized_embedding(vectors_by_app[str(app_oid)]))
            )

        # Sync Job A embedding (unit direction [1.0, 0.0, ...]).
        job_provider = JobEmbeddingProvider(vector=_direction(2.0, 0.0))
        job_sync = sync_one_job_embedding(
            db, job_provider, embedding_metadata=METADATA, real_data=False, clock=clock
        )
        assert job_sync is not None and job_sync["status"] == "completed"
        assert db.ai_job_embeddings.find_one({"job_id": job_a_oid}) is not None

        before_human = _snapshot_human_pipeline(db, [app_a1_id, app_a2_id, app_b1_id])
        captured_pipelines = []
        _install_vector_search_stub(monkeypatch, db, captured_pipelines=captured_pipelines)

        recruiter_headers, _ = staff_headers(db, "recruiter")
        response = client.get(
            f"/v1/requisitions/{job_a_id}/semantic-matches", headers=recruiter_headers
        )
        assert response.status_code == 200, response.text
        assert len(captured_pipelines) == 1

        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["job_id"] == job_a_id
        assert body["state"] == "available"
        assert body["unavailable_reason"] is None
        assert body["advisory_only"] is True
        assert body["scoring_basis"] == "semantic_similarity_v1"
        assert body["distinct_from_fit_rating"] is True
        assert body["embedding_space"] == METADATA.document_fields()

        matches = body["matches"]
        assert [item["application_id"] for item in matches] == [str(app_a1_id), str(app_a2_id)]
        assert matches[0]["similarity_score"] > matches[1]["similarity_score"]
        assert all(item["is_latest_run"] is True for item in matches)
        for item, app_oid in zip(matches, (app_a1_id, app_a2_id), strict=True):
            resume = db.applications.find_one({"_id": app_oid})["resume"]
            assert item["run_id"] == resume["run_id"]
            assert item["assessment_id"] == str(resume["assessment_id"])

        # Zero vectors, fit_rating, score_v1, resume text, or candidate contact PII in serialized JSON.
        raw_text = response.text
        for forbidden in (
            '"vector"',
            '"fit_rating"',
            '"score_v1"',
            "Synthetic Candidate Alpha",
            "alpha@example.com",
            "+905550000001",
            "Synthetic Candidate Beta",
            "beta@example.com",
            "+905550000002",
            "Synthetic Candidate Gamma",
            "gamma@example.com",
            "+905550000003",
            LONG_EN[:32],
        ):
            assert forbidden not in raw_text

        # Human pipeline state, transitions, and notifications remain completely unchanged.
        assert _snapshot_human_pipeline(db, [app_a1_id, app_a2_id, app_b1_id]) == before_human


# --- 2. Reanalysis lifecycle + embedding pointer continuity -------------------------------------


def test_reanalysis_lifecycle_updates_pointer_and_preserves_last_successful_on_failure(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        monkeypatch.setattr(reanalysis, "utcnow", clock)
        job_oid = ObjectId(job_id)

        app_id, _ = prepared(client, store, db, job_id)
        recruiter_headers, _ = staff_headers(db, "recruiter")

        # Initial run (V1).
        initial_outcome = work(
            db,
            store,
            clock=clock,
            embedder=matching_embedder(_direction(0.6, 0.8)),
            embedding_metadata=METADATA,
        )
        assert initial_outcome["committed"] is True
        app_v1 = db.applications.find_one({"_id": app_id})
        v1_run_id = app_v1["resume"]["run_id"]
        v1_assessment_id = app_v1["resume"]["assessment_id"]
        v1_embedding = db.ai_embeddings.find_one({"assessment_id": v1_assessment_id})
        assert v1_embedding is not None

        # Sync job vector along [1.0, 0.0, ...].
        job_provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, job_provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )
        before_human = _snapshot_human_pipeline(db, [app_id])

        # --- Successful reanalysis (V2) ---
        clock.advance(60)
        reanalysis_v2 = client.post(
            f"/v1/applications/{app_id}/assessment/reanalysis",
            headers={**recruiter_headers, "Idempotency-Key": "synthetic-reanalysis-v2"},
        )
        assert reanalysis_v2.status_code == 202, reanalysis_v2.text
        v2_run_id = reanalysis_v2.json()["run_id"]
        assert v2_run_id != v1_run_id

        clock.advance(10)
        v2_outcome = work(
            db,
            store,
            clock=clock,
            embedder=matching_embedder(_direction(0.9, 0.43589)),
            embedding_metadata=METADATA,
        )
        assert v2_outcome["committed"] is True and v2_outcome["processing_status"] == "completed"
        app_v2 = db.applications.find_one({"_id": app_id})
        v2_assessment_id = app_v2["resume"]["assessment_id"]
        assert app_v2["resume"]["run_id"] == v2_run_id
        assert db.ai_embeddings.count_documents({"application_id": app_id}) == 2

        # Even if the search backend returns BOTH old V1 (with inflated score 0.99) and new V2,
        # post-search verification MUST return only the newly published V2 run.
        _install_vector_search_stub(
            monkeypatch,
            db,
            extra_hits_factory=lambda _vs, proj: [
                _project_hit(v1_embedding, 0.99, proj),
            ],
        )
        match_v2 = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert match_v2.status_code == 200, match_v2.text
        body_v2 = match_v2.json()
        validate_payload(body_v2, "SemanticMatchResponse")
        assert body_v2["state"] == "available"
        assert len(body_v2["matches"]) == 1
        assert body_v2["matches"][0]["application_id"] == str(app_id)
        assert body_v2["matches"][0]["run_id"] == v2_run_id
        assert body_v2["matches"][0]["assessment_id"] == str(v2_assessment_id)
        assert body_v2["matches"][0]["is_latest_run"] is True
        assert body_v2["matches"][0]["similarity_score"] == pytest.approx(0.9, abs=1e-4)

        # --- Failed reanalysis (V3) ---
        clock.advance(60)
        reanalysis_v3 = client.post(
            f"/v1/applications/{app_id}/assessment/reanalysis",
            headers={**recruiter_headers, "Idempotency-Key": "synthetic-reanalysis-v3-fail"},
        )
        assert reanalysis_v3.status_code == 202, reanalysis_v3.text
        v3_run_id = reanalysis_v3.json()["run_id"]
        assert v3_run_id not in {v1_run_id, v2_run_id}

        clock.advance(10)
        failed_outcome = work(
            db,
            store,
            provider=_FailingProvider(),
            clock=clock,
            embedder=matching_embedder(_direction(0.0, 1.0)),
            embedding_metadata=METADATA,
        )
        assert failed_outcome["committed"] is True
        assert failed_outcome["processing_status"] == "failed"
        assert failed_outcome["assessment_id"] is None

        # Assessment endpoint still serves V2 via last_successful while latest_run reports failed.
        assessment_resp = client.get(
            f"/v1/applications/{app_id}/assessment", headers=recruiter_headers
        )
        assert assessment_resp.status_code == 200, assessment_resp.text
        assessment_body = assessment_resp.json()
        assert assessment_body["processing_status"] == "failed"
        assert assessment_body["latest_run"]["run_id"] == v3_run_id
        assert assessment_body["latest_run"]["processing_status"] == "failed"
        assert assessment_body["last_successful"]["state"] == "available"
        assert assessment_body["last_successful"]["run_id"] == v2_run_id
        assert assessment_body["last_successful"]["is_latest"] is False

        # Semantic matching still returns V2 with is_latest_run=False and never promotes V3.
        match_after_fail = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert match_after_fail.status_code == 200, match_after_fail.text
        body_after_fail = match_after_fail.json()
        validate_payload(body_after_fail, "SemanticMatchResponse")
        assert body_after_fail["state"] == "available"
        assert len(body_after_fail["matches"]) == 1
        assert body_after_fail["matches"][0]["run_id"] == v2_run_id
        assert body_after_fail["matches"][0]["assessment_id"] == str(v2_assessment_id)
        assert body_after_fail["matches"][0]["is_latest_run"] is False
        assert _snapshot_human_pipeline(db, [app_id]) == before_human
        assert db.ai_job_embeddings.find_one({"job_id": job_oid}) is not None


def test_lost_lease_orphan_embedding_is_dropped_by_matching_and_classified_by_inventory(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        app_id, _ = prepared(client, store, db, job_id)
        recruiter_headers, _ = staff_headers(db, "recruiter")

        # Advance clock past the 60s lease during ai_assessments insert so fenced update loses lease.
        slow_db = wrapped(db, assessments=SlowInserts(db.ai_assessments, clock, 61))
        orphan_outcome = work(
            slow_db,
            store,
            clock=clock,
            embedder=matching_embedder(_direction(1.0, 0.0)),
            embedding_metadata=METADATA,
        )
        assert orphan_outcome["committed"] is False
        assert orphan_outcome["assessment_id"] is None

        orphan_assessment = db.ai_assessments.find_one({"application_id": app_id})
        orphan_embedding = db.ai_embeddings.find_one({"application_id": app_id})
        assert orphan_assessment is not None
        assert orphan_embedding is not None
        assert orphan_embedding["assessment_id"] == orphan_assessment["_id"]

        # Sync job vector so matching reaches $vectorSearch.
        job_provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, job_provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )
        _install_vector_search_stub(monkeypatch, db)

        # Matching drops the unreferenced orphan hit and returns state="empty".
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["state"] == "empty"
        assert body["matches"] == []

        # #146 read-only inventory classifies the lost-lease embedding as an orphan candidate (not referenced).
        later = clock() + timedelta(hours=1)
        report = inventory_embeddings(db, now=later, settle_seconds=0)
        assert len(report.items) == 1
        item = report.items[0]
        assert item.embedding_id == str(orphan_embedding["_id"])
        assert item.classification != Classification.REFERENCED
        assert item.classification == Classification.ORPHAN_UNPUBLISHED
        assert report.candidates() == (item,)
        assert report.cross_references == ()

        verified = classify_embedding(db, orphan_embedding["_id"], now=later, settle_seconds=0)
        assert verified == item


# --- 3. Missing evidence & uncertainty / empty & edited qualifications --------------------------


def test_uncertain_low_confidence_assessment_stays_distinct_from_semantic_matching(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        app_id, _ = prepared(client, store, db, job_id)
        recruiter_headers, _ = staff_headers(db, "recruiter")

        # Empty-skills profile causes MockProvider to emit `unknown` for every criterion -> uncertain.
        empty_profile = CandidateProfile(
            skills=[], experience=[], education=[], total_experience_years=0
        )
        outcome = work(
            db,
            store,
            provider=MockProvider(empty_profile),
            clock=clock,
            embedder=matching_embedder(_direction(0.8, 0.6)),
            embedding_metadata=METADATA,
        )
        assert outcome["committed"] is True
        assert outcome["processing_status"] == "uncertain"

        assessment_resp = client.get(
            f"/v1/applications/{app_id}/assessment", headers=recruiter_headers
        )
        assert assessment_resp.status_code == 200, assessment_resp.text
        assessment_body = assessment_resp.json()
        assert assessment_body["processing_status"] == "uncertain"
        assert assessment_body["anomaly_code"] == "LOW_CONFIDENCE"
        assert "fit_rating" not in assessment_body

        job_provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, job_provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )
        _install_vector_search_stub(monkeypatch, db)

        match_resp = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert match_resp.status_code == 200, match_resp.text
        match_body = match_resp.json()
        validate_payload(match_body, "SemanticMatchResponse")
        assert match_body["state"] == "available"
        assert match_body["advisory_only"] is True
        assert match_body["distinct_from_fit_rating"] is True
        assert match_body["scoring_basis"] == "semantic_similarity_v1"
        assert len(match_body["matches"]) == 1
        assert match_body["matches"][0]["application_id"] == str(app_id)
        assert '"fit_rating"' not in match_resp.text
        assert '"score_v1"' not in match_resp.text
        assert "fit_rating" not in match_body
        assert all("fit_rating" not in item for item in match_body["matches"])


def test_empty_qualifications_returns_unavailable_and_skips_job_embedding_sync(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        _,
        job_id,
        _,
    ):
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {"$set": {"qualifications": {"required": [], "preferred": []}}},
        )
        provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(db, provider, embedding_metadata=METADATA, real_data=False)
            is None
        )
        assert provider.job_calls == []
        assert db.ai_job_embeddings.count_documents({}) == 0

        recruiter_headers, _ = staff_headers(db, "recruiter")
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["state"] == "unavailable"
        assert body["unavailable_reason"] == "empty_qualifications"
        assert body["matches"] == []


def test_editing_requisition_qualifications_invalidates_job_embedding_until_resynced(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        app_id, _ = prepared(client, store, db, job_id)
        assert (
            work(
                db,
                store,
                clock=clock,
                embedder=matching_embedder(_direction(1.0, 0.0)),
                embedding_metadata=METADATA,
            )["committed"]
            is True
        )
        provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )
        _install_vector_search_stub(monkeypatch, db)
        recruiter_headers, _ = staff_headers(db, "recruiter")

        # Available before editing qualifications.
        before_resp = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert before_resp.status_code == 200
        assert before_resp.json()["state"] == "available"
        assert before_resp.json()["matches"][0]["application_id"] == str(app_id)

        # Editing requisition qualifications changes job_criteria_version -> unavailable until resync.
        db.job_requisitions.update_one(
            {"_id": ObjectId(job_id)},
            {
                "$set": {
                    "qualifications": {
                        "required": ["Python experience", "MongoDB experience"],
                        "preferred": PREFERRED,
                    }
                }
            },
        )
        stale_resp = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert stale_resp.status_code == 200, stale_resp.text
        stale_body = stale_resp.json()
        validate_payload(stale_body, "SemanticMatchResponse")
        assert stale_body["state"] == "unavailable"
        assert stale_body["unavailable_reason"] == "job_embedding_unavailable"
        assert stale_body["matches"] == []

        # Re-syncing computes the updated job vector and restores matching.
        clock.advance(30)
        resync = sync_one_job_embedding(
            db, provider, embedding_metadata=METADATA, real_data=False, clock=clock
        )
        assert resync is not None and resync["status"] == "completed"
        assert len(provider.job_calls) == 2

        restored_resp = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert restored_resp.status_code == 200, restored_resp.text
        restored_body = restored_resp.json()
        validate_payload(restored_body, "SemanticMatchResponse")
        assert restored_body["state"] == "available"
        assert [m["application_id"] for m in restored_body["matches"]] == [str(app_id)]


# --- 4. Matching & privacy scope negative cases -------------------------------------------------


def test_interviewer_only_sees_assigned_applications_in_prefilter_and_post_search(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        app_assigned, _ = prepared(client, store, db, job_id)
        app_unassigned = _submit_verified_application(
            client,
            store,
            job_id,
            full_name="Synthetic Unassigned Candidate",
            email="unassigned@example.com",
            phone="+905550000010",
        )
        for _ in range(2):
            assert (
                work(
                    db,
                    store,
                    clock=clock,
                    embedder=matching_embedder(_direction(1.0, 0.0)),
                    embedding_metadata=METADATA,
                )["committed"]
                is True
            )
            clock.advance(10)

        provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )

        interviewer_headers, interviewer_id = staff_headers(db, "interviewer")
        db.applications.update_one(
            {"_id": app_assigned},
            {"$set": {"interviewer_ids": [interviewer_id]}},
        )

        # Capture the prefilter AND deliberately inject the unassigned hit in search output
        # to prove BOTH prefilter scoping and post-search authorization enforcement.
        captured = []
        _install_vector_search_stub(
            monkeypatch,
            db,
            captured_pipelines=captured,
            ignore_prefilter=True,
        )
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=interviewer_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert len(captured) == 1
        assert captured[0][0]["$vectorSearch"]["filter"]["application_id"] == {
            "$in": [app_assigned]
        }
        assert body["state"] == "available"
        assert [item["application_id"] for item in body["matches"]] == [str(app_assigned)]
        assert str(app_unassigned) not in response.text


def test_matching_rejects_unauthenticated_candidate_session_and_service_actors(monkeypatch):
    sender = CaptureCodeSender()
    settings = candidate_settings(
        semantic_matching_enabled=True,
        atlas_vector_index_name=INDEX_NAME,
        atlas_vector_index_version=INDEX_VERSION,
    )
    with application_environment(
        monkeypatch, settings=settings, candidate_code_sender=sender
    ) as (client, db, store, job_id, _):
        app_id = _submit_verified_application(
            client,
            store,
            job_id,
            full_name="Synthetic Candidate Access",
            email="candidate-access@example.com",
            phone="+905550000011",
        )
        # Unauthenticated -> 401
        unauth = client.get(f"/v1/requisitions/{job_id}/semantic-matches")
        assert unauth.status_code == 401

        # Candidate session token -> 401
        req_resp = request_code(client, str(app_id), email="candidate-access@example.com")
        assert req_resp.status_code == 202, req_resp.text
        assert len(sender.messages) == 1
        _, code, _ = sender.messages[0]
        sess_resp = exchange_code(client, str(app_id), code)
        assert sess_resp.status_code == 200, sess_resp.text
        cand_token = sess_resp.json()["access_token"]
        cand_resp = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches",
            headers=candidate_headers(cand_token),
        )
        assert cand_resp.status_code == 401

        # Non-human actor_type="service" -> 403
        service_headers, service_id = staff_headers(db, "recruiter")
        db.internal_users.update_one(
            {"_id": service_id}, {"$set": {"actor_type": "service"}}
        )
        service_resp = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=service_headers
        )
        assert service_resp.status_code == 403


def test_administrator_read_succeeds_and_records_application_viewed_audit(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        app_id, _ = prepared(client, store, db, job_id)
        other_job_oid = db.job_requisitions.insert_one(
            {
                "status": "published",
                "title": "Synthetic Unrelated Job",
                "qualifications": {"required": ["Rust"], "preferred": []},
            }
        ).inserted_id
        other_app_id = _submit_verified_application(
            client,
            store,
            str(other_job_oid),
            full_name="Synthetic Other Job Candidate",
            email="other-job@example.com",
            phone="+905550000012",
        )
        assert (
            work(
                db,
                store,
                clock=clock,
                embedder=matching_embedder(_direction(1.0, 0.0)),
                embedding_metadata=METADATA,
            )["committed"]
            is True
        )
        provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )
        _install_vector_search_stub(monkeypatch, db)

        admin_headers, admin_id = staff_headers(db, "administrator")
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=admin_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["state"] == "available"
        assert [m["application_id"] for m in body["matches"]] == [str(app_id)]

        returned_doc = db.applications.find_one({"_id": app_id})
        viewed_events = [
            e
            for e in returned_doc.get("_audit", [])
            if e.get("action") == "application.viewed" and e.get("actor_id") == str(admin_id)
        ]
        assert len(viewed_events) == 1
        assert viewed_events[0]["actor_type"] == "human_user"
        assert isinstance(viewed_events[0]["source_operation_id"], ObjectId)
        assert isinstance(viewed_events[0]["occurred_at"], datetime)

        other_doc = db.applications.find_one({"_id": other_app_id})
        assert not [
            e
            for e in other_doc.get("_audit", [])
            if e.get("action") == "application.viewed" and e.get("actor_id") == str(admin_id)
        ]


def test_cross_job_tampering_in_search_output_is_dropped(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_a_id,
        _,
    ):
        clock = Clock()
        job_a_oid = ObjectId(job_a_id)
        db.job_requisitions.update_one(
            {"_id": job_a_oid},
            {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
        )
        job_b_oid = db.job_requisitions.insert_one(
            {
                "status": "published",
                "title": "Synthetic Job B",
                "qualifications": {"required": ["Go"], "preferred": []},
            }
        ).inserted_id

        app_a_id, _ = prepared(client, store, db, job_a_id, qualifications=False)
        app_b_id = _submit_verified_application(
            client,
            store,
            str(job_b_oid),
            full_name="Synthetic Job B Candidate",
            email="jobb@example.com",
            phone="+905550000013",
        )
        for _ in range(2):
            assert (
                work(
                    db,
                    store,
                    clock=clock,
                    embedder=matching_embedder(_direction(1.0, 0.0)),
                    embedding_metadata=METADATA,
                )["committed"]
                is True
            )
            clock.advance(10)

        provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )

        # Return ONLY cross-job tampered hits: Job B's doc, plus Job A's doc forged with Job B's job_id.
        app_a_emb = db.ai_embeddings.find_one({"application_id": app_a_id})
        app_b_emb = db.ai_embeddings.find_one({"application_id": app_b_id})
        assert app_a_emb is not None and app_b_emb is not None

        def tampered_aggregate(_pipeline):
            forged_a = {
                "application_id": app_a_id,
                "run_id": app_a_emb["run_id"],
                "assessment_id": app_a_emb["assessment_id"],
                "job_id": job_b_oid,
                **METADATA.document_fields(),
                "created_at": datetime.now(UTC),
                "similarity_score": 0.99,
            }
            forged_b = {
                "application_id": app_b_id,
                "run_id": app_b_emb["run_id"],
                "assessment_id": app_b_emb["assessment_id"],
                "job_id": job_a_oid,
                **METADATA.document_fields(),
                "created_at": datetime.now(UTC),
                "similarity_score": 0.98,
            }
            return [forged_a, forged_b]

        monkeypatch.setattr(db.ai_embeddings, "aggregate", tampered_aggregate)
        recruiter_headers, _ = staff_headers(db, "recruiter")
        response = client.get(
            f"/v1/requisitions/{job_a_id}/semantic-matches", headers=recruiter_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["state"] == "empty"
        assert body["matches"] == []


def test_atlas_operation_failure_returns_unavailable_without_leaking_error_text(monkeypatch):
    with application_environment(monkeypatch, settings=_matching_settings()) as (
        client,
        db,
        store,
        job_id,
        _,
    ):
        clock = Clock()
        prepared(client, store, db, job_id)
        assert (
            work(
                db,
                store,
                clock=clock,
                embedder=matching_embedder(_direction(1.0, 0.0)),
                embedding_metadata=METADATA,
            )["committed"]
            is True
        )
        provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
        assert (
            sync_one_job_embedding(
                db, provider, embedding_metadata=METADATA, real_data=False, clock=clock
            )["status"]
            == "completed"
        )

        def fail_vector_search(_pipeline):
            raise OperationFailure(
                "mongodb+srv://synthetic-user:synthetic-secret@cluster0.example.net "
                "$vectorSearch index ix_ai_embeddings_vector internal error"
            )

        monkeypatch.setattr(db.ai_embeddings, "aggregate", fail_vector_search)
        recruiter_headers, _ = staff_headers(db, "recruiter")
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["state"] == "unavailable"
        assert body["unavailable_reason"] == "index_unavailable"
        assert body["matches"] == []
        for leaked in (
            "synthetic-user",
            "synthetic-secret",
            "cluster0.example.net",
            "$vectorSearch",
            "ix_ai_embeddings_vector",
        ):
            assert leaked not in response.text


def test_disabled_semantic_matching_returns_valid_unavailable_response(monkeypatch):
    with application_environment(monkeypatch, settings=synthetic_settings()) as (
        client,
        db,
        _,
        job_id,
        _,
    ):
        recruiter_headers, _ = staff_headers(db, "recruiter")
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches", headers=recruiter_headers
        )
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "SemanticMatchResponse")
        assert body["state"] == "unavailable"
        assert body["unavailable_reason"] == "index_unavailable"
        assert body["advisory_only"] is True
        assert body["distinct_from_fit_rating"] is True
        assert body["embedding_space"] is None
        assert body["matches"] == []


# --- 5. Atlas vector search index JSON static validation ----------------------------------------


def test_atlas_vector_search_index_json_matches_contract():
    spec = json.loads(ATLAS_INDEX_SPEC_PATH.read_text(encoding="utf-8"))
    assert spec["collection"] == "ai_embeddings"
    assert spec["type"] == "vectorSearch"
    assert spec["name"] == "ix_ai_embeddings_vector"
    assert spec["index_version"] == "atlas-vec-v1"

    fields = spec["definition"]["fields"]
    vector_fields = [field for field in fields if field.get("type") == "vector"]
    filter_fields = [field for field in fields if field.get("type") == "filter"]
    assert len(vector_fields) == 1
    assert len(vector_fields) + len(filter_fields) == len(fields)

    vector_field = vector_fields[0]
    assert vector_field["path"] == "vector"
    assert vector_field["numDimensions"] == 768
    assert vector_field["similarity"] == "cosine"

    filter_paths = [field["path"] for field in filter_fields]
    assert len(filter_paths) == len(set(filter_paths))
    assert set(filter_paths) == {
        "job_id",
        "application_id",
        "assessment_id",
        "model",
        "dimensions",
        "normalization",
        "text_prep_version",
        "index_version",
    }
