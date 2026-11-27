from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta, timezone
from math import hypot
from types import SimpleNamespace

import mongomock
import pytest
from bson import BSON, Code, ObjectId
from fastapi import HTTPException
from pymongo.errors import AutoReconnect, OperationFailure

from app.ai.embeddings import (
    EmbeddingMetadata,
    configured_embedding_metadata,
    normalized_embedding,
    prepare_embedding_document,
    prepare_job_embedding_document,
)
from app.ai.gemini_prompts import job_embedding_text
from app.ai.provenance import job_criteria_version
from app.recruitment import QualificationSet
from app.semantic_matching import (
    MAX_PREFILTER_APPLICATION_IDS,
    MatchingEmpty,
    MatchingQuery,
    MatchingUnavailable,
    build_vector_search_pipeline,
    execute_semantic_matching,
    prepare_matching_query,
)
from tests.application_support import (
    application_environment,
    staff_headers,
    synthetic_settings,
)

METADATA = EmbeddingMetadata(
    model="gemini-embedding-001",
    dimensions=768,
    normalization="l2",
    text_prep_version="profile-job-v1",
    index_version="synthetic-index-v1",
)
JOB_ID = ObjectId()
OTHER_JOB_ID = ObjectId()
ASSIGNED_ID = ObjectId()
UNASSIGNED_ID = ObjectId()
OTHER_JOB_APPLICATION_ID = ObjectId()
INTERVIEWER_ID = ObjectId()
VECTOR = [3.0, -4.0] + [0.0] * 766


@pytest.mark.parametrize("scale", [1.0, 1e-310, 1e307])
def test_768_dimensional_normalization_preserves_direction_and_unit_length(scale):
    result = normalized_embedding([value * scale for value in VECTOR])

    assert len(result) == 768
    assert result[:2] == pytest.approx([0.6, -0.8])
    assert hypot(*result) == pytest.approx(1.0)


@pytest.mark.parametrize(
    "values",
    [
        [1.0] * 767,
        [1.0] * 769,
        [0.0] * 768,
        [float("inf"), *VECTOR[1:]],
        [float("nan"), *VECTOR[1:]],
        [True, *VECTOR[1:]],
        ["3.0", *VECTOR[1:]],
        [10**400, *VECTOR[1:]],
    ],
)
def test_normalization_rejects_invalid_provider_values(values):
    with pytest.raises(ValueError, match="Invalid matching embedding"):
        normalized_embedding(values)


def prepare_document(**overrides):
    inputs = {
        "application_id": ASSIGNED_ID,
        "run_id": "synthetic-run",
        "assessment_id": ObjectId("012345678901234567890123"),
        "job_id": JOB_ID,
        "vector": VECTOR,
        "metadata": METADATA,
        "created_at": datetime(2026, 11, 23, 3, tzinfo=timezone(timedelta(hours=3))),
    }
    return prepare_embedding_document(**{**inputs, **overrides})


def test_embedding_document_has_only_canonical_references_vector_and_version_pins():
    document = prepare_document()

    # BSON verifies the shape the separate publisher would persist.
    stored = BSON(BSON.encode(document)).decode()
    assert stored == {
        "application_id": ASSIGNED_ID,
        "run_id": "synthetic-run",
        "assessment_id": ObjectId("012345678901234567890123"),
        "job_id": JOB_ID,
        "vector": pytest.approx([0.6, -0.8] + [0.0] * 766),
        "model": "gemini-embedding-001",
        "dimensions": 768,
        "normalization": "l2",
        "text_prep_version": "profile-job-v1",
        "index_version": "synthetic-index-v1",
        "created_at": datetime(2026, 11, 23),
    }
    assert document["created_at"] == datetime(2026, 11, 23, tzinfo=UTC)


@pytest.mark.parametrize(
    "overrides",
    [
        {"application_id": "malformed"},
        {"assessment_id": None},
        {"job_id": {"$ne": JOB_ID}},
        {"run_id": ""},
        {"run_id": Code("synthetic-run")},
        {"run_id": chr(0xD800)},
        {"run_id": "x" * 129},
        {"created_at": datetime(2026, 11, 23)},
        {"metadata": None},
        {"metadata": replace(METADATA, index_version="")},
        {"metadata": replace(METADATA, index_version=Code("synthetic-index-v1"))},
        {"vector": [0.0] * 768},
    ],
)
def test_invalid_embedding_input_cannot_produce_a_document(overrides):
    with pytest.raises(ValueError):
        prepare_document(**overrides)


def test_job_input_uses_only_qualification_texts_in_order():
    assert job_embedding_text(
        QualificationSet(required=["Python", "Veri modelleme"], preferred=["FastAPI"]),
    ) == "Python\nVeri modelleme\nFastAPI"


def test_job_embedding_text_strips_whitespace_and_rejects_empty_qualifications():
    spaced = QualificationSet.model_construct(
        required=["  Python  ", "   ", "\t"],
        preferred=["\n", "  FastAPI "],
    )
    assert job_embedding_text(spaced) == "Python\nFastAPI"

    for empty in (
        QualificationSet(required=[], preferred=[]),
        QualificationSet.model_construct(required=["   ", "\t"], preferred=["\n"]),
    ):
        with pytest.raises(ValueError, match="Requisition has no qualification text to embed"):
            job_embedding_text(empty)


def prepare_job_document(**overrides):
    inputs = {
        "job_id": JOB_ID,
        "job_criteria_version": "jc1-0123456789abcdef",
        "vector": VECTOR,
        "metadata": METADATA,
        "created_at": datetime(2026, 11, 23, 3, tzinfo=timezone(timedelta(hours=3))),
    }
    return prepare_job_embedding_document(**{**inputs, **overrides})


def test_job_embedding_document_has_only_canonical_references_vector_and_version_pins():
    document = prepare_job_document()

    stored = BSON(BSON.encode(document)).decode()
    assert stored == {
        "job_id": JOB_ID,
        "job_criteria_version": "jc1-0123456789abcdef",
        "vector": pytest.approx([0.6, -0.8] + [0.0] * 766),
        "model": "gemini-embedding-001",
        "dimensions": 768,
        "normalization": "l2",
        "text_prep_version": "profile-job-v1",
        "index_version": "synthetic-index-v1",
        "created_at": datetime(2026, 11, 23),
    }
    assert document["created_at"] == datetime(2026, 11, 23, tzinfo=UTC)


@pytest.mark.parametrize(
    "overrides",
    [
        {"job_id": "malformed"},
        {"job_id": None},
        {"job_id": {"$ne": JOB_ID}},
        {"job_criteria_version": ""},
        {"job_criteria_version": "jc1-0123456789abcde"},
        {"job_criteria_version": "jc1-0123456789ABCDEF"},
        {"job_criteria_version": "jc2-0123456789abcdef"},
        {"job_criteria_version": Code("jc1-0123456789abcdef")},
        {"job_criteria_version": None},
        {"created_at": datetime(2026, 11, 23)},
        {"created_at": "2026-11-23T00:00:00Z"},
        {"metadata": None},
        {"metadata": replace(METADATA, index_version="")},
        {"metadata": replace(METADATA, model="incompatible-model")},
        {"metadata": replace(METADATA, dimensions=3072)},
        {"vector": [0.0] * 768},
        {"vector": [float("nan"), *VECTOR[1:]]},
        {"vector": [1.0] * 767},
    ],
)
def test_invalid_job_embedding_input_cannot_produce_a_document(overrides):
    with pytest.raises(ValueError) as caught:
        prepare_job_document(**overrides)
    assert "0.6" not in str(caught.value)
    assert "malformed" not in str(caught.value)


@pytest.mark.parametrize(
    "settings",
    [
        SimpleNamespace(
            atlas_vector_index_version="synthetic-index-v1",
            gemini_embedding_model_id="gemini-embedding-001",
        ),
        SimpleNamespace(
            atlas_vector_index_version="synthetic-index-v1",
            gemini_embedding_model_id=None,
        ),
        SimpleNamespace(atlas_vector_index_version="synthetic-index-v1"),
    ],
)
def test_configured_embedding_metadata_returns_metadata_when_valid(settings):
    assert configured_embedding_metadata(settings) == METADATA


@pytest.mark.parametrize(
    "settings",
    [
        SimpleNamespace(atlas_vector_index_version=None, gemini_embedding_model_id="gemini-embedding-001"),
        SimpleNamespace(atlas_vector_index_version="", gemini_embedding_model_id="gemini-embedding-001"),
        SimpleNamespace(atlas_vector_index_version="invalid space", gemini_embedding_model_id="gemini-embedding-001"),
        SimpleNamespace(atlas_vector_index_version=Code("synthetic-index-v1"), gemini_embedding_model_id=None),
        SimpleNamespace(atlas_vector_index_version=123, gemini_embedding_model_id=None),
        SimpleNamespace(atlas_vector_index_version="synthetic-index-v1", gemini_embedding_model_id="other-model"),
        SimpleNamespace(atlas_vector_index_version="synthetic-index-v1", gemini_embedding_model_id=""),
        SimpleNamespace(
            atlas_vector_index_version="synthetic-index-v1",
            gemini_embedding_model_id=Code("gemini-embedding-001"),
        ),
    ],
)
def test_configured_embedding_metadata_returns_none_when_missing_or_incompatible(settings):
    assert configured_embedding_metadata(settings) is None


@pytest.fixture
def database():
    db = mongomock.MongoClient().hiretrack
    db.applications.insert_many([
        {"_id": ASSIGNED_ID, "job_id": JOB_ID, "interviewer_ids": [INTERVIEWER_ID]},
        {"_id": UNASSIGNED_ID, "job_id": JOB_ID, "interviewer_ids": [ObjectId()]},
        {"_id": OTHER_JOB_APPLICATION_ID, "job_id": OTHER_JOB_ID, "interviewer_ids": [INTERVIEWER_ID]},
        {"_id": "malformed-id", "job_id": JOB_ID, "interviewer_ids": [INTERVIEWER_ID]},
    ])
    pin_values = {
        "model": "gemini-embedding-001",
        "dimensions": 768,
        "normalization": "l2",
        "text_prep_version": "profile-job-v1",
        "index_version": "synthetic-index-v1",
    }
    db.ai_embeddings.insert_many([
        {"application_id": ASSIGNED_ID, "job_id": JOB_ID, **pin_values},
        {"application_id": UNASSIGNED_ID, "job_id": JOB_ID, **pin_values},
        {"application_id": OTHER_JOB_APPLICATION_ID, "job_id": OTHER_JOB_ID, **pin_values},
        {"application_id": "malformed-id", "job_id": JOB_ID, **pin_values},
        # Even a corrupt row with an in-scope application ID cannot cross the job boundary.
        {"application_id": ASSIGNED_ID, "job_id": OTHER_JOB_ID, **pin_values},
        *(
            {"application_id": ASSIGNED_ID, "job_id": JOB_ID, **pin_values, key: "incompatible"}
            for key in pin_values
        ),
    ])
    return db


def prepare(db, **overrides):
    inputs = {
        "user": {"_id": INTERVIEWER_ID, "roles": ["interviewer"], "actor_type": "human_user"},
        "job_id": JOB_ID,
        "vector": VECTOR,
        "available_model": "gemini-embedding-001",
        "query_metadata": METADATA,
        "index_metadata": METADATA,
    }
    return prepare_matching_query(db.applications, **{**inputs, **overrides})


def test_vector_prefilter_preserves_job_scope_assignment_and_all_version_pins(database):
    result = prepare(database)

    assert isinstance(result, MatchingQuery)
    eligible = list(database.ai_embeddings.find(result.prefilter))
    assert [item["application_id"] for item in eligible] == [ASSIGNED_ID]
    assert result.vector[:2] == pytest.approx([0.6, -0.8])
    assert "vector" not in result.prefilter
    assert "score_v1" not in result.prefilter
    assert "0.6" not in repr(result)


def test_index_metadata_fields_cannot_override_authorized_scope(database):
    @dataclass(frozen=True)
    class IndexDescription(EmbeddingMetadata):
        job_id: ObjectId = OTHER_JOB_ID
        application_id: ObjectId = OTHER_JOB_APPLICATION_ID

    metadata = IndexDescription("gemini-embedding-001", 768, "l2", "profile-job-v1", "synthetic-index-v1")
    result = prepare(database, index_metadata=metadata, query_metadata=metadata)

    assert isinstance(result, MatchingQuery)
    eligible = database.ai_embeddings.find(result.prefilter)
    assert [item["application_id"] for item in eligible] == [ASSIGNED_ID]


@pytest.mark.parametrize("role", ["recruiter", "hiring_manager", "administrator"])
def test_unassigned_staff_roles_keep_existing_job_scoped_access(database, role):
    result = prepare(database, user={"_id": INTERVIEWER_ID, "roles": [role]})

    assert isinstance(result, MatchingQuery)
    eligible = database.ai_embeddings.find(result.prefilter)
    assert {item["application_id"] for item in eligible} == {ASSIGNED_ID, UNASSIGNED_ID}


def test_no_authorized_applications_yields_no_query(database):
    result = prepare(database, user={"_id": ObjectId(), "roles": ["interviewer"]})

    assert isinstance(result, MatchingEmpty)


@pytest.mark.parametrize(
    "user",
    [
        {"_id": ObjectId(), "roles": ["candidate"]},
        {"_id": ObjectId(), "roles": ["recruiter"], "actor_type": "service"},
        {"roles": ["interviewer"]},
    ],
)
def test_non_staff_non_human_or_unidentified_caller_cannot_prepare_query(database, user):
    with pytest.raises(HTTPException) as caught:
        prepare(database, user=user, available_model=None)
    assert caught.value.status_code == 403


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"available_model": None}, "model_unavailable"),
        ({"available_model": "incompatible-model"}, "version_mismatch"),
        ({"index_metadata": None}, "index_unavailable"),
        ({"query_metadata": None}, "version_mismatch"),
        ({"query_metadata": {}}, "version_mismatch"),
        ({"index_metadata": {}}, "version_mismatch"),
        ({"query_metadata": replace(METADATA, dimensions=768.0)}, "version_mismatch"),
        ({"index_metadata": replace(METADATA, dimensions=3072)}, "version_mismatch"),
        ({"index_metadata": replace(METADATA, normalization="none")}, "version_mismatch"),
        ({"index_metadata": replace(METADATA, text_prep_version="next")}, "version_mismatch"),
        ({"index_metadata": replace(METADATA, model="incompatible-model")}, "version_mismatch"),
        ({"index_metadata": replace(METADATA, index_version="synthetic-index-v2")}, "version_mismatch"),
        (
            {"index_metadata": replace(METADATA, index_version=""),
             "query_metadata": replace(METADATA, index_version="")},
            "version_mismatch",
        ),
        ({"vector": [0.0] * 768}, "invalid_embedding"),
    ],
)
def test_unavailable_state_is_explicit_and_does_not_resolve_application_ids(database, monkeypatch, overrides, reason):
    def unexpected(*_args, **_kwargs):
        pytest.fail("Unavailable matching must not read applications")

    monkeypatch.setattr(database.applications, "find", unexpected)
    result = prepare(database, **overrides)

    assert result == MatchingUnavailable(reason)
    assert result.state == "unavailable"


def test_scope_lookup_failure_returns_sanitized_unavailable_state(database, monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise AutoReconnect("private database connection information")

    monkeypatch.setattr(database.applications, "find", unavailable)

    result = prepare(database)
    assert result == MatchingUnavailable("scope_unavailable")


def test_job_id_must_be_a_validated_object_id(database):
    with pytest.raises(HTTPException) as caught:
        prepare(database, job_id={"$ne": OTHER_JOB_ID})
    assert caught.value.status_code == 422


# ---------------------------------------------------------------------------
# Task 3: Bounded prefilter, Atlas $vectorSearch pipeline builder, post-search
# verification, and GET /v1/requisitions/{requisition_id}/semantic-matches
# ---------------------------------------------------------------------------

INDEX_NAME = "ai_embeddings_vector_v1"
INDEX_VERSION = "synthetic-index-v1"
QUALIFICATIONS = {"required": ["Python", "FastAPI"], "preferred": ["MongoDB"]}
PUBLISHED_AT_1 = datetime(2026, 11, 24, 12, 30, 0, tzinfo=UTC)
PUBLISHED_AT_2 = datetime(2026, 11, 24, 14, 15, 0, tzinfo=UTC)


def test_prepare_matching_query_bounds_scope_ids(database):
    assert MAX_PREFILTER_APPLICATION_IDS == 500
    # Recruiter sees 2 valid ObjectId applications in `database` for JOB_ID.
    recruiter = {"_id": INTERVIEWER_ID, "roles": ["recruiter"], "actor_type": "human_user"}

    exact = prepare(database, user=recruiter, max_scope_ids=2)
    assert isinstance(exact, MatchingQuery)

    too_large = prepare(database, user=recruiter, max_scope_ids=1)
    assert too_large == MatchingUnavailable("scope_too_large")


@pytest.mark.parametrize("bad_max", [0, -5, True, False, 2.5, "10"])
def test_prepare_matching_query_rejects_invalid_max_scope_ids(database, bad_max):
    with pytest.raises(ValueError):
        prepare(database, max_scope_ids=bad_max)


def test_build_vector_search_pipeline_outputs_exact_stages_without_vector(database):
    query = prepare(database)
    assert isinstance(query, MatchingQuery)

    pipeline = build_vector_search_pipeline(query, index_name=INDEX_NAME, limit=15)
    assert pipeline == [
        {
            "$vectorSearch": {
                "index": INDEX_NAME,
                "path": "vector",
                "queryVector": list(query.vector),
                "filter": query.prefilter,
                "numCandidates": 150,
                "limit": 15,
            }
        },
        {
            "$project": {
                "_id": 0,
                "application_id": 1,
                "run_id": 1,
                "assessment_id": 1,
                "job_id": 1,
                "model": 1,
                "dimensions": 1,
                "normalization": 1,
                "text_prep_version": 1,
                "index_version": 1,
                "created_at": 1,
                "similarity_score": {"$meta": "vectorSearchScore"},
            }
        },
    ]
    assert "vector" not in pipeline[1]["$project"]

    # Default numCandidates clamps to [50, 1000].
    small = build_vector_search_pipeline(query, index_name=INDEX_NAME, limit=3)
    assert small[0]["$vectorSearch"]["numCandidates"] == 50

    custom = build_vector_search_pipeline(
        query, index_name=INDEX_NAME, limit=10, num_candidates=120
    )
    assert custom[0]["$vectorSearch"]["numCandidates"] == 120


@pytest.mark.parametrize(
    "kwargs",
    [
        {"query": "not-a-query", "index_name": INDEX_NAME},
        {"index_name": ""},
        {"index_name": "x" * 129},
        {"index_name": Code(INDEX_NAME)},
        {"index_name": 123},
        {"index_name": INDEX_NAME, "limit": 0},
        {"index_name": INDEX_NAME, "limit": 51},
        {"index_name": INDEX_NAME, "limit": True},
        {"index_name": INDEX_NAME, "limit": 5.0},
        {"index_name": INDEX_NAME, "limit": 10, "num_candidates": 9},
        {"index_name": INDEX_NAME, "limit": 10, "num_candidates": True},
        {"index_name": INDEX_NAME, "limit": 10, "num_candidates": "100"},
    ],
)
def test_build_vector_search_pipeline_rejects_invalid_inputs(database, kwargs):
    query = prepare(database)
    assert isinstance(query, MatchingQuery)
    call_kwargs = {"query": query, **kwargs}
    q = call_kwargs.pop("query")
    with pytest.raises(ValueError):
        build_vector_search_pipeline(q, **call_kwargs)


def _matching_settings(**overrides):
    defaults = {
        "semantic_matching_enabled": True,
        "atlas_vector_index_name": INDEX_NAME,
        "atlas_vector_index_version": INDEX_VERSION,
        "gemini_embedding_model_id": "gemini-embedding-001",
    }
    defaults.update(overrides)
    return synthetic_settings(**defaults)


def _seed_matching_fixture(db, job_id: ObjectId, *, interviewer_id: ObjectId | None = None):
    db.job_requisitions.update_one(
        {"_id": job_id},
        {"$set": {"qualifications": QUALIFICATIONS}},
    )
    criteria_ver = job_criteria_version(
        QUALIFICATIONS["required"], QUALIFICATIONS["preferred"]
    )
    job_emb = prepare_job_embedding_document(
        job_id=job_id,
        job_criteria_version=criteria_ver,
        vector=VECTOR,
        metadata=METADATA,
        created_at=PUBLISHED_AT_1,
    )
    db.ai_job_embeddings.insert_one(job_emb)

    app_active_id = ObjectId()
    assessment_active_id = ObjectId()
    app_fallback_id = ObjectId()
    assessment_fallback_id = ObjectId()
    app_unassigned_id = ObjectId()
    assessment_unassigned_id = ObjectId()

    db.applications.insert_many([
        {
            "_id": app_active_id,
            "job_id": job_id,
            "candidate": {
                "full_name": "Synthetic Candidate Alpha",
                "email": "alpha@example.test",
                "phone": "+905550000001",
            },
            "state": "Screened",
            "interviewer_ids": [interviewer_id] if interviewer_id else [],
            "resume": {
                "run_id": "run-active-1",
                "processing_status": "completed",
                "assessment_id": assessment_active_id,
                "finished_at": PUBLISHED_AT_1,
            },
        },
        {
            "_id": app_fallback_id,
            "job_id": job_id,
            "candidate": {
                "full_name": "Synthetic Candidate Beta",
                "email": "beta@example.test",
                "phone": "+905550000002",
            },
            "state": "Applied",
            "interviewer_ids": [interviewer_id] if interviewer_id else [],
            "resume": {
                "run_id": "run-reanalysis-2",
                "processing_status": "pending",
            },
            "ai_last_result": {
                "run_id": "run-prev-1",
                "processing_status": "uncertain",
                "assessment_id": assessment_fallback_id,
                "finished_at": PUBLISHED_AT_2,
            },
        },
        {
            "_id": app_unassigned_id,
            "job_id": job_id,
            "candidate": {
                "full_name": "Synthetic Candidate Gamma",
                "email": "gamma@example.test",
            },
            "state": "Applied",
            "interviewer_ids": [ObjectId()],
            "resume": {
                "run_id": "run-unassigned-1",
                "processing_status": "completed",
                "assessment_id": assessment_unassigned_id,
                "finished_at": PUBLISHED_AT_1,
            },
        },
    ])
    return {
        "app_active_id": app_active_id,
        "assessment_active_id": assessment_active_id,
        "app_fallback_id": app_fallback_id,
        "assessment_fallback_id": assessment_fallback_id,
        "app_unassigned_id": app_unassigned_id,
        "assessment_unassigned_id": assessment_unassigned_id,
    }


def _make_hit(
    app_id: ObjectId,
    run_id: str,
    assessment_id: ObjectId,
    job_id: ObjectId,
    score: float,
    **overrides,
) -> dict:
    hit = {
        "application_id": app_id,
        "run_id": run_id,
        "assessment_id": assessment_id,
        "job_id": job_id,
        **METADATA.document_fields(),
        "created_at": PUBLISHED_AT_1,
        "similarity_score": score,
    }
    hit.update(overrides)
    return hit


@pytest.mark.parametrize(
    ("setting_overrides", "expected_reason"),
    [
        ({"semantic_matching_enabled": False}, "index_unavailable"),
        ({"atlas_vector_index_name": None}, "index_unavailable"),
        ({"atlas_vector_index_version": None}, "index_unavailable"),
        ({"gemini_embedding_model_id": "incompatible-model"}, "version_mismatch"),
    ],
)
def test_endpoint_reports_unavailable_when_disabled_or_misconfigured(
    monkeypatch, setting_overrides, expected_reason
):
    settings = _matching_settings(**setting_overrides)
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        headers, _ = staff_headers(db, "recruiter")
        response = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert response.status_code == 200
        body = response.json()
        assert body == {
            "job_id": job_id,
            "advisory_only": True,
            "scoring_basis": "semantic_similarity_v1",
            "distinct_from_fit_rating": True,
            "state": "unavailable",
            "unavailable_reason": expected_reason,
            "embedding_space": None,
            "matches": [],
        }


@pytest.mark.parametrize(
    "qualifications",
    [
        None,
        {"required": [], "preferred": []},
        {"required": ["   "], "preferred": ["\t"]},
    ],
)
def test_endpoint_reports_empty_qualifications(monkeypatch, qualifications):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        if qualifications is not None:
            db.job_requisitions.update_one(
                {"_id": ObjectId(job_id)}, {"$set": {"qualifications": qualifications}}
            )
        headers, _ = staff_headers(db, "recruiter")
        response = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "unavailable"
        assert body["unavailable_reason"] == "empty_qualifications"
        assert body["embedding_space"] == METADATA.document_fields()
        assert body["matches"] == []


def test_endpoint_reports_job_embedding_unavailable_when_missing_or_criteria_changed(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        db.job_requisitions.update_one(
            {"_id": job_oid}, {"$set": {"qualifications": QUALIFICATIONS}}
        )
        headers, _ = staff_headers(db, "recruiter")

        # Missing job embedding
        missing = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert missing.status_code == 200
        assert missing.json()["state"] == "unavailable"
        assert missing.json()["unavailable_reason"] == "job_embedding_unavailable"

        # Insert job embedding for old criteria, then change requisition criteria
        old_ver = job_criteria_version(["Old Skill"], [])
        db.ai_job_embeddings.insert_one(
            prepare_job_embedding_document(
                job_id=job_oid,
                job_criteria_version=old_ver,
                vector=VECTOR,
                metadata=METADATA,
                created_at=PUBLISHED_AT_1,
            )
        )
        stale = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert stale.status_code == 200
        assert stale.json()["state"] == "unavailable"
        assert stale.json()["unavailable_reason"] == "job_embedding_unavailable"


def test_endpoint_sanitizes_atlas_vector_search_operation_failure(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "recruiter")

        def failing_aggregate(_pipeline):
            raise OperationFailure(
                "SECRET_ATLAS_CLUSTER_URI_LEAK: $vectorSearch index not ready"
            )

        monkeypatch.setattr(db.ai_embeddings, "aggregate", failing_aggregate)
        response = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "unavailable"
        assert body["unavailable_reason"] == "index_unavailable"
        assert body["matches"] == []
        assert "SECRET_ATLAS_CLUSTER_URI_LEAK" not in response.text
        assert "$vectorSearch" not in response.text


def test_endpoint_happy_path_ranks_verified_matches_without_leaking_vectors_or_pii(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "recruiter")
        captured_pipelines = []

        def fake_aggregate(pipeline):
            captured_pipelines.append(pipeline)
            return [
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.81234567,
                ),
                # Duplicate hit for same application with higher score wins.
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.91234567,
                ),
                _make_hit(
                    seeded["app_fallback_id"],
                    "run-prev-1",
                    seeded["assessment_fallback_id"],
                    job_oid,
                    0.95,
                ),
            ]

        monkeypatch.setattr(db.ai_embeddings, "aggregate", fake_aggregate)
        response = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches?limit=10", headers=headers
        )
        assert response.status_code == 200
        assert len(captured_pipelines) == 1
        assert "$vectorSearch" in captured_pipelines[0][0]
        assert captured_pipelines[0][0]["$vectorSearch"]["index"] == INDEX_NAME
        assert captured_pipelines[0][0]["$vectorSearch"]["limit"] == 10
        assert "vector" not in captured_pipelines[0][1]["$project"]

        body = response.json()
        assert body == {
            "job_id": job_id,
            "advisory_only": True,
            "scoring_basis": "semantic_similarity_v1",
            "distinct_from_fit_rating": True,
            "state": "available",
            "unavailable_reason": None,
            "embedding_space": METADATA.document_fields(),
            "matches": [
                {
                    "application_id": str(seeded["app_fallback_id"]),
                    "run_id": "run-prev-1",
                    "assessment_id": str(seeded["assessment_fallback_id"]),
                    "similarity_score": 0.95,
                    "published_at": "2026-11-24T14:15:00Z",
                    "is_latest_run": False,
                },
                {
                    "application_id": str(seeded["app_active_id"]),
                    "run_id": "run-active-1",
                    "assessment_id": str(seeded["assessment_active_id"]),
                    "similarity_score": 0.912346,
                    "published_at": "2026-11-24T12:30:00Z",
                    "is_latest_run": True,
                },
            ],
        }
        # Never leak raw vector, fit_rating, score_v1, or candidate PII.
        assert "fit_rating" not in body
        assert "score_v1" not in body
        assert "vector" not in body
        for item in body["matches"]:
            assert "fit_rating" not in item
            assert "score_v1" not in item
            assert "vector" not in item
        for forbidden in (
            '"vector"',
            '"fit_rating"',
            '"score_v1"',
            "Synthetic Candidate Alpha",
            "alpha@example.test",
            "+905550000001",
            "beta@example.test",
        ):
            assert forbidden not in response.text


def test_post_search_verification_drops_tampered_or_stale_hits(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        headers, interviewer_id = staff_headers(db, "interviewer")
        seeded = _seed_matching_fixture(db, job_oid, interviewer_id=interviewer_id)

        def tampered_aggregate(_pipeline):
            return [
                # Wrong job_id
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    OTHER_JOB_ID,
                    0.99,
                ),
                # Unassigned application for interviewer
                _make_hit(
                    seeded["app_unassigned_id"],
                    "run-unassigned-1",
                    seeded["assessment_unassigned_id"],
                    job_oid,
                    0.98,
                ),
                # Outdated / orphan assessment_id
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    ObjectId(),
                    job_oid,
                    0.97,
                ),
                # Outdated run_id
                _make_hit(
                    seeded["app_active_id"],
                    "run-old-orphan",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.96,
                ),
                # Mismatched metadata pin
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.95,
                    index_version="other-index-v2",
                ),
                # Float dimensions pin bypass attempt
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.94,
                    dimensions=768.0,
                ),
                # Non-finite and boolean similarity scores
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    float("nan"),
                ),
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    float("inf"),
                ),
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    True,
                ),
                # Unhashable application_id
                {"application_id": {"$ne": None}, "similarity_score": 0.99},
                # Single valid hit that survives verification
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.75,
                ),
            ]

        monkeypatch.setattr(db.ai_embeddings, "aggregate", tampered_aggregate)
        response = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert response.status_code == 200
        body = response.json()
        assert body["state"] == "available"
        assert [m["application_id"] for m in body["matches"]] == [str(seeded["app_active_id"])]
        assert body["matches"][0]["similarity_score"] == 0.75

        # When all hits are dropped, state becomes "empty".
        monkeypatch.setattr(
            db.ai_embeddings,
            "aggregate",
            lambda _pipeline: [
                _make_hit(
                    seeded["app_unassigned_id"],
                    "run-unassigned-1",
                    seeded["assessment_unassigned_id"],
                    job_oid,
                    0.99,
                )
            ],
        )
        empty_resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert empty_resp.status_code == 200
        assert empty_resp.json()["state"] == "empty"
        assert empty_resp.json()["matches"] == []


@pytest.mark.parametrize("role", ["recruiter", "hiring_manager"])
def test_endpoint_allows_recruiter_and_hiring_manager_across_job(monkeypatch, role):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, role)

        monkeypatch.setattr(
            db.ai_embeddings,
            "aggregate",
            lambda _pipeline: [
                _make_hit(
                    seeded["app_unassigned_id"],
                    "run-unassigned-1",
                    seeded["assessment_unassigned_id"],
                    job_oid,
                    0.88,
                )
            ],
        )
        response = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert response.status_code == 200
        assert response.json()["state"] == "available"
        assert [m["application_id"] for m in response.json()["matches"]] == [
            str(seeded["app_unassigned_id"])
        ]


def test_endpoint_administrator_read_triggers_audit_admin_read(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, admin_id = staff_headers(db, "administrator")

        monkeypatch.setattr(
            db.ai_embeddings,
            "aggregate",
            lambda _pipeline: [
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.85,
                )
            ],
        )
        response = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert response.status_code == 200
        assert response.json()["state"] == "available"

        audited = db.applications.find_one({"_id": seeded["app_active_id"]})
        assert audited is not None
        audit_entries = audited.get("_audit", [])
        assert len(audit_entries) == 1
        assert audit_entries[0]["action"] == "application.viewed"
        assert audit_entries[0]["actor_id"] == str(admin_id)

        # Unreturned applications must not have spurious view audits.
        untouched = db.applications.find_one({"_id": seeded["app_unassigned_id"]})
        assert untouched.get("_audit") is None


def test_endpoint_rbac_and_http_validation(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        # Unauthenticated -> 401
        assert client.get(f"/v1/requisitions/{job_id}/semantic-matches").status_code == 401

        # Candidate role -> 403
        candidate_headers, _ = staff_headers(db, "candidate")
        assert (
            client.get(
                f"/v1/requisitions/{job_id}/semantic-matches", headers=candidate_headers
            ).status_code
            == 403
        )

        # Service actor_type -> 403
        service_headers, service_uid = staff_headers(db, "recruiter")
        db.internal_users.update_one(
            {"_id": service_uid}, {"$set": {"actor_type": "service"}}
        )
        assert (
            client.get(
                f"/v1/requisitions/{job_id}/semantic-matches", headers=service_headers
            ).status_code
            == 403
        )

        recruiter_headers, _ = staff_headers(db, "recruiter")

        # Unknown query parameter -> 422
        assert (
            client.get(
                f"/v1/requisitions/{job_id}/semantic-matches?unknown=1",
                headers=recruiter_headers,
            ).status_code
            == 422
        )

        # Repeated query parameter -> 422
        assert (
            client.get(
                f"/v1/requisitions/{job_id}/semantic-matches?limit=5&limit=10",
                headers=recruiter_headers,
            ).status_code
            == 422
        )

        # Out-of-bounds limit -> 422
        assert (
            client.get(
                f"/v1/requisitions/{job_id}/semantic-matches?limit=0",
                headers=recruiter_headers,
            ).status_code
            == 422
        )
        assert (
            client.get(
                f"/v1/requisitions/{job_id}/semantic-matches?limit=51",
                headers=recruiter_headers,
            ).status_code
            == 422
        )

        # Absent requisition -> 404
        assert (
            client.get(
                f"/v1/requisitions/{ObjectId()}/semantic-matches",
                headers=recruiter_headers,
            ).status_code
            == 404
        )

        # Malformed requisition_id -> 404 (matches recruitment.py convention)
        assert (
            client.get(
                "/v1/requisitions/not-an-object-id/semantic-matches",
                headers=recruiter_headers,
            ).status_code
            == 404
        )


def test_execute_semantic_matching_direct_validation_guards(database):
    settings = _matching_settings()
    recruiter = {"_id": INTERVIEWER_ID, "roles": ["recruiter"], "actor_type": "human_user"}

    with pytest.raises(HTTPException) as bad_job:
        execute_semantic_matching(
            database, user=recruiter, job_id="not-an-oid", settings=settings
        )
    assert bad_job.value.status_code == 422

    for bad_limit in (0, 51, True, "10"):
        with pytest.raises(HTTPException) as bad_lim:
            execute_semantic_matching(
                database, user=recruiter, job_id=JOB_ID, settings=settings, limit=bad_limit
            )
        assert bad_lim.value.status_code == 422

    with pytest.raises(HTTPException) as no_user_id:
        execute_semantic_matching(
            database, user={"roles": ["recruiter"]}, job_id=JOB_ID, settings=settings
        )
    assert no_user_id.value.status_code == 403


@pytest.mark.parametrize("failing_find", [2, 3])
def test_endpoint_sanitizes_job_embedding_and_post_search_scope_errors(monkeypatch, failing_find):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "recruiter")

        # Job embedding lookup PyMongoError -> sanitized scope_unavailable
        def fail_job_embedding(*_args, **_kwargs):
            raise AutoReconnect("SECRET_JOB_EMBEDDING_HOST")

        monkeypatch.setattr(db.ai_job_embeddings, "find_one", fail_job_embedding)
        resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["state"] == "unavailable"
        assert resp.json()["unavailable_reason"] == "scope_unavailable"
        assert "SECRET_JOB_EMBEDDING_HOST" not in resp.text

    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "recruiter")
        monkeypatch.setattr(
            db.ai_embeddings,
            "aggregate",
            lambda _pipeline: [
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.9,
                )
            ],
        )

        # Let the scope find succeed (call 1), then fail the published-pointer find (call 2)
        # or the post-search verification find (call 3).
        original_find = db.applications.find
        calls = {"n": 0}

        def fail_second_find(*args, **kwargs):
            calls["n"] += 1
            if calls["n"] >= failing_find:
                raise AutoReconnect("SECRET_POST_SEARCH_HOST")
            return original_find(*args, **kwargs)

        monkeypatch.setattr(db.applications, "find", fail_second_find)
        resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["state"] == "unavailable"
        assert resp.json()["unavailable_reason"] == "scope_unavailable"
        assert "SECRET_POST_SEARCH_HOST" not in resp.text


def test_endpoint_empty_scope_skips_aggregate_and_corrupt_active_does_not_fallback(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "interviewer")  # not assigned to any application

        def unexpected_aggregate(_pipeline):
            pytest.fail("aggregate must not run when caller has no authorized applications")

        monkeypatch.setattr(db.ai_embeddings, "aggregate", unexpected_aggregate)
        resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["state"] == "empty"
        assert resp.json()["matches"] == []

    # Corrupt active completed run must not fall back to stale ai_last_result.
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        db.applications.update_one(
            {"_id": seeded["app_fallback_id"]},
            {"$set": {"resume.processing_status": "completed", "resume.assessment_id": "corrupt"}},
        )
        headers, _ = staff_headers(db, "recruiter")
        monkeypatch.setattr(
            db.ai_embeddings,
            "aggregate",
            lambda _pipeline: [
                _make_hit(
                    seeded["app_fallback_id"],
                    "run-prev-1",
                    seeded["assessment_fallback_id"],
                    job_oid,
                    0.95,
                )
            ],
        )
        resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert resp.status_code == 200
        assert resp.json()["state"] == "empty"
        assert resp.json()["matches"] == []


def test_endpoint_tie_breaks_by_application_id_and_enforces_limit(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "recruiter")

        # Give both applications the exact same similarity_score; lower str(application_id) wins.
        app_ids_sorted = sorted([str(seeded["app_active_id"]), str(seeded["app_fallback_id"])])
        monkeypatch.setattr(
            db.ai_embeddings,
            "aggregate",
            lambda _pipeline: [
                _make_hit(
                    seeded["app_fallback_id"],
                    "run-prev-1",
                    seeded["assessment_fallback_id"],
                    job_oid,
                    0.8,
                ),
                _make_hit(
                    seeded["app_active_id"],
                    "run-active-1",
                    seeded["assessment_active_id"],
                    job_oid,
                    0.8,
                ),
            ],
        )
        all_resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches", headers=headers)
        assert all_resp.status_code == 200
        assert [m["application_id"] for m in all_resp.json()["matches"]] == app_ids_sorted

        limited = client.get(
            f"/v1/requisitions/{job_id}/semantic-matches?limit=1", headers=headers
        )
        assert limited.status_code == 200
        assert [m["application_id"] for m in limited.json()["matches"]] == [app_ids_sorted[0]]


def test_prefilter_excludes_stale_runs_so_limit_is_filled_with_current_matches(monkeypatch):
    settings = _matching_settings()
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        job_oid = ObjectId(job_id)
        seeded = _seed_matching_fixture(db, job_oid)
        headers, _ = staff_headers(db, "recruiter")
        current = [
            (seeded["app_active_id"], "run-active-1", seeded["assessment_active_id"], 0.5),
            (seeded["app_fallback_id"], "run-prev-1", seeded["assessment_fallback_id"], 0.4),
        ]
        # Older reanalysis runs of the same application rank higher than every current run.
        stale = [(seeded["app_active_id"], f"run-stale-{i}", ObjectId(), 0.9) for i in range(3)]
        db.ai_embeddings.insert_many(
            [_make_hit(app, run, assessment, job_oid, score) for app, run, assessment, score in current + stale]
        )
        filters = []

        def fake_aggregate(pipeline):
            search = pipeline[0]["$vectorSearch"]
            filters.append(search["filter"])
            hits = db.ai_embeddings.find(search["filter"], {"_id": 0})
            return sorted(hits, key=lambda hit: -hit["similarity_score"])[: search["limit"]]

        monkeypatch.setattr(db.ai_embeddings, "aggregate", fake_aggregate)
        resp = client.get(f"/v1/requisitions/{job_id}/semantic-matches?limit=2", headers=headers)

        assert resp.status_code == 200
        assert [m["run_id"] for m in resp.json()["matches"]] == ["run-active-1", "run-prev-1"]
        assert set(filters[0]["assessment_id"]["$in"]) == {
            seeded["assessment_active_id"],
            seeded["assessment_fallback_id"],
            seeded["assessment_unassigned_id"],
        }
