"""DEL-03-04 (#100) BDD steps for semantic matching and reanalysis lifecycle (synthetic offline)."""

from __future__ import annotations

import pytest
from app import reanalysis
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
from behave import given, then, when
from bson import ObjectId
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import (
    application_environment,
    complete,
    initiate,
    staff_headers,
    submit,
)
from tests.bdd_support import bdd_settings
from tests.requirements.test_del0302_assessment_worker import (
    HUMAN_FIELDS,
    PREFERRED,
    REQUIRED,
    Clock,
    JobEmbeddingProvider,
    matching_embedder,
    prepared,
    work,
)

_INDEX_NAME = "ix_ai_embeddings_vector"
_INDEX_VERSION = "atlas-vec-v1"
_METADATA = EmbeddingMetadata(
    model=MATCHING_MODEL,
    dimensions=MATCHING_DIMENSIONS,
    normalization=MATCHING_NORMALIZATION,
    text_prep_version=MATCHING_TEXT_PREP_VERSION,
    index_version=_INDEX_VERSION,
)


def _direction(*components: float) -> list[float]:
    return [*components, *([0.0] * (MATCHING_DIMENSIONS - len(components)))]


def _start_environment(context, *, settings):
    patcher = pytest.MonkeyPatch()
    context.add_cleanup(patcher.undo)
    manager = application_environment(patcher, settings=settings)
    context.client, context.db, context.store, context.job_id, context.app = manager.__enter__()
    context.add_cleanup(manager.__exit__, None, None, None)
    context.patcher = patcher
    context.headers, context.actor_id = staff_headers(context.db, "recruiter")


def _submit_verified(context, *, full_name: str, email: str, phone: str) -> ObjectId:
    pdf_bytes = make_pdf([LONG_EN])
    created = submit(context.client, context.job_id, full_name=full_name, email=email, phone=phone)
    assert created.status_code == 201, created.text
    grant = created.json()
    target = initiate(context.client, grant, pdf_bytes).json()
    context.store.put(target["object_key"], pdf_bytes)
    done = complete(context.client, grant, target)
    assert done.status_code == 202, done.text
    return ObjectId(grant["application"]["id"])


class _FailingReanalysisProvider(MockProvider):
    def extract_profile(self, masked_text: str) -> CandidateProfile:
        raise ProviderError("synthetic-bdd-provider-failure")


@given("a published requisition exists without a configured semantic matching index")
def requisition_without_vector_index(context):
    _start_environment(context, settings=bdd_settings())
    context.db.job_requisitions.update_one(
        {"_id": ObjectId(context.job_id)},
        {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
    )


@given("a published requisition has processed candidate embeddings and a stubbed vector index")
def requisition_with_embeddings_and_stub(context):
    _start_environment(
        context,
        settings=bdd_settings(
            semantic_matching_enabled=True,
            atlas_vector_index_name=_INDEX_NAME,
            atlas_vector_index_version=_INDEX_VERSION,
        ),
    )
    clock = Clock()
    context.db.job_requisitions.update_one(
        {"_id": ObjectId(context.job_id)},
        {"$set": {"qualifications": {"required": REQUIRED, "preferred": PREFERRED}}},
    )
    context.top_app_id = _submit_verified(
        context,
        full_name="Synthetic BDD Alpha",
        email="bdd-alpha@example.com",
        phone="+905550000101",
    )
    context.second_app_id = _submit_verified(
        context,
        full_name="Synthetic BDD Beta",
        email="bdd-beta@example.com",
        phone="+905550000102",
    )

    for _ in range(2):
        outcome = work(
            context.db,
            context.store,
            clock=clock,
            embedder=matching_embedder(_direction(1.0, 0.0)),
            embedding_metadata=_METADATA,
        )
        assert outcome["committed"] is True
        clock.advance(10)

    # Pin deterministic unit vectors so ranking order is unambiguous.
    vectors = {
        context.top_app_id: list(normalized_embedding(_direction(0.95, 0.31225))),
        context.second_app_id: list(normalized_embedding(_direction(0.3, 0.95394))),
    }
    for app_id, vec in vectors.items():
        app_doc = context.db.applications.find_one({"_id": app_id})
        context.db.ai_embeddings.update_one(
            {"assessment_id": app_doc["resume"]["assessment_id"]},
            {"$set": {"vector": vec}},
        )

    job_provider = JobEmbeddingProvider(vector=_direction(1.0, 0.0))
    synced = sync_one_job_embedding(
        context.db, job_provider, embedding_metadata=_METADATA, real_data=False, clock=clock
    )
    assert synced is not None and synced["status"] == "completed"

    def stub_aggregate(pipeline):
        vs = pipeline[0]["$vectorSearch"]
        proj = pipeline[1]["$project"]
        assert "vector" not in proj
        qv = vs["queryVector"]
        allowed = set(vs["filter"]["application_id"]["$in"])
        hits = []
        for doc in context.db.ai_embeddings.find({"job_id": vs["filter"]["job_id"]}):
            if doc["application_id"] not in allowed:
                continue
            score = sum(a * b for a, b in zip(qv, doc["vector"], strict=True))
            hit = {k: doc[k] for k, v in proj.items() if v == 1 and k in doc}
            hit["similarity_score"] = score
            hits.append(hit)
        hits.sort(key=lambda item: item["similarity_score"], reverse=True)
        return hits[: vs["limit"]]

    context.patcher.setattr(context.db.ai_embeddings, "aggregate", stub_aggregate)


@when("an authorized recruiter requests semantic matches for the requisition")
def request_semantic_matches(context):
    context.response = context.client.get(
        f"/v1/requisitions/{context.job_id}/semantic-matches",
        headers=context.headers,
    )
    assert context.response.status_code == 200, context.response.text


@then("semantic matching should report unavailable with reason {reason}")
def semantic_matching_unavailable(context, reason):
    body = context.response.json()
    assert body["state"] == "unavailable"
    assert body["unavailable_reason"] == reason


@then("semantic matching should be advisory only without fabricated matches")
def semantic_matching_advisory_no_matches(context):
    body = context.response.json()
    assert body["advisory_only"] is True
    assert body["distinct_from_fit_rating"] is True
    assert body["matches"] == []


@then("semantic matching should return ranked advisory matches distinct from fit rating")
def semantic_matching_ranked_matches(context):
    body = context.response.json()
    assert body["state"] == "available"
    assert body["advisory_only"] is True
    assert body["scoring_basis"] == "semantic_similarity_v1"
    assert body["distinct_from_fit_rating"] is True
    matches = body["matches"]
    assert [item["application_id"] for item in matches] == [
        str(context.top_app_id),
        str(context.second_app_id),
    ]
    assert matches[0]["similarity_score"] > matches[1]["similarity_score"]
    assert all(item["is_latest_run"] is True for item in matches)


@then("the semantic matching response should not expose raw vectors or candidate contact details")
def semantic_matching_no_vectors_or_pii(context):
    raw = context.response.text
    for forbidden in (
        '"vector"',
        '"fit_rating"',
        '"score_v1"',
        "Synthetic BDD Alpha",
        "bdd-alpha@example.com",
        "+905550000101",
        "Synthetic BDD Beta",
        "bdd-beta@example.com",
        "+905550000102",
    ):
        assert forbidden not in raw


@given("an application has a published worker AI assessment ready for reanalysis")
def published_worker_assessment_for_reanalysis(context):
    _start_environment(context, settings=bdd_settings())
    context.clock = Clock()
    context.patcher.setattr(reanalysis, "utcnow", context.clock)
    context.application_id, _ = prepared(context.client, context.store, context.db, context.job_id)
    outcome = work(
        context.db,
        context.store,
        clock=context.clock,
        embedder=matching_embedder(_direction(1.0, 0.0)),
        embedding_metadata=_METADATA,
    )
    assert outcome["committed"] is True and outcome["processing_status"] == "completed"
    doc = context.db.applications.find_one({"_id": context.application_id})
    context.initial_run_id = doc["resume"]["run_id"]
    context.human_pipeline_before = {field: doc.get(field) for field in HUMAN_FIELDS}


@when("the recruiter requests reanalysis and the new worker attempt fails")
def request_reanalysis_and_fail_worker(context):
    context.clock.advance(60)
    admitted = context.client.post(
        f"/v1/applications/{context.application_id}/assessment/reanalysis",
        headers={**context.headers, "Idempotency-Key": "synthetic-bdd-reanalysis-fail"},
    )
    assert admitted.status_code == 202, admitted.text
    context.reanalysis_run_id = admitted.json()["run_id"]

    context.clock.advance(10)
    failed = work(
        context.db,
        context.store,
        provider=_FailingReanalysisProvider(),
        clock=context.clock,
        embedder=matching_embedder(_direction(0.0, 1.0)),
        embedding_metadata=_METADATA,
    )
    assert failed["committed"] is True and failed["processing_status"] == "failed"

    context.response = context.client.get(
        f"/v1/applications/{context.application_id}/assessment",
        headers=context.headers,
    )
    assert context.response.status_code == 200, context.response.text


@then(
    "the assessment should report a failed latest run while preserving the last successful result"
)
def failed_reanalysis_preserves_last_successful(context):
    body = context.response.json()
    assert body["processing_status"] == "failed"
    assert body["latest_run"]["run_id"] == context.reanalysis_run_id
    assert body["latest_run"]["processing_status"] == "failed"
    assert body["last_successful"]["state"] == "available"
    assert body["last_successful"]["run_id"] == context.initial_run_id
    assert body["last_successful"]["is_latest"] is False


@then("the human pipeline state and candidate notifications should remain unchanged")
def human_pipeline_unchanged_after_reanalysis(context):
    doc = context.db.applications.find_one({"_id": context.application_id})
    after = {field: doc.get(field) for field in HUMAN_FIELDS}
    assert after == context.human_pipeline_before
    assert doc["state"] == "Applied"
    assert not doc.get("_transitions")
    assert not doc.get("_notification_events")
