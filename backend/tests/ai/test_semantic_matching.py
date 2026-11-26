from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta, timezone
from math import hypot
from types import SimpleNamespace

import mongomock
import pytest
from bson import BSON, Code, ObjectId
from fastapi import HTTPException
from pymongo.errors import AutoReconnect

from app.ai.embeddings import (
    EmbeddingMetadata,
    configured_embedding_metadata,
    normalized_embedding,
    prepare_embedding_document,
    prepare_job_embedding_document,
)
from app.ai.gemini_prompts import job_embedding_text
from app.recruitment import QualificationSet
from app.semantic_matching import (
    MatchingEmpty,
    MatchingQuery,
    MatchingUnavailable,
    prepare_matching_query,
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
