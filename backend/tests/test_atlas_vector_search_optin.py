"""Opt-in live MongoDB Atlas ``$vectorSearch`` smoke verification for DEL-03-04 (#100).

Skipped by default unless ``HIRETRACK_TEST_ATLAS_URI`` and
``HIRETRACK_TEST_ATLAS_VECTOR_INDEX`` are set in the environment. Refuses to run unless
the target database name clearly indicates synthetic, test, or staging usage, and cleans
up ONLY the exact synthetic documents created by this test in ``finally``.

Never log or embed connection URIs, credentials, or raw vectors in assertions or reports.
"""

from __future__ import annotations

import json
import os
import secrets
import time
from datetime import UTC, datetime

import pytest
from app.ai.embeddings import (
    MATCHING_DIMENSIONS,
    MATCHING_MODEL,
    MATCHING_NORMALIZATION,
    MATCHING_TEXT_PREP_VERSION,
    EmbeddingMetadata,
    prepare_embedding_document,
    prepare_job_embedding_document,
)
from app.ai.provenance import job_criteria_version
from app.config import Settings
from app.semantic_matching import execute_semantic_matching
from bson import ObjectId
from pydantic import SecretStr
from pymongo import MongoClient
from pymongo.errors import InvalidURI
from pymongo.uri_parser import parse_uri
from tests.test_schema_validation import validate_payload

_SAFE_DB_MARKERS = ("test", "synthetic", "staging")
_FORBIDDEN_DB_MARKERS = ("prod",)
_INDEX_VISIBILITY_TIMEOUT_SECONDS = 20.0
_INDEX_VISIBILITY_POLL_SECONDS = 0.5


def _atlas_env_configured() -> bool:
    return bool(
        os.environ.get("HIRETRACK_TEST_ATLAS_URI", "").strip()
        and os.environ.get("HIRETRACK_TEST_ATLAS_VECTOR_INDEX", "").strip()
    )


def _resolve_target_database(uri: str, explicit_database: str | None) -> str:
    if explicit_database and explicit_database.strip():
        return explicit_database.strip()
    try:
        parsed = parse_uri(uri)
    except (InvalidURI, ValueError):
        raise ValueError("Invalid Atlas MongoDB URI") from None
    database = parsed.get("database")
    if not isinstance(database, str) or not database.strip():
        raise ValueError(
            "Target database must be specified in HIRETRACK_TEST_ATLAS_DATABASE or the URI path"
        )
    return database.strip()


def _validate_synthetic_atlas_database(database_name: str) -> str:
    """Refuse to run live Atlas smoke writes unless the database is clearly non-production."""

    if not isinstance(database_name, str) or not database_name.strip():
        raise ValueError("Target Atlas database name is empty")
    normalized = database_name.strip()
    lowered = normalized.lower()
    if any(forbidden in lowered for forbidden in _FORBIDDEN_DB_MARKERS):
        raise ValueError("Refusing to run Atlas vector smoke test against a production-named database")
    if not any(marker in lowered for marker in _SAFE_DB_MARKERS):
        raise ValueError(
            "Refusing to run Atlas vector smoke test unless database name indicates "
            "synthetic, test, or staging usage"
        )
    return normalized


def _synthetic_vector(*head: float) -> list[float]:
    return [*head, *([0.0] * (MATCHING_DIMENSIONS - len(head)))]


def _cleanup_created_documents(
    db, created_ids: dict[str, list[ObjectId]], client
) -> list[str]:
    """Attempt deletion on every collection and always close the MongoClient."""

    failed_collections: list[str] = []
    try:
        for collection_name, ids in created_ids.items():
            if not ids:
                continue
            try:
                db[collection_name].delete_many({"_id": {"$in": ids}})
            except Exception:  # noqa: BLE001 - continue cleaning remaining collections
                failed_collections.append(collection_name)
    finally:
        client.close()
    return failed_collections


@pytest.mark.parametrize(
    "database_name",
    [
        "hiretrack_synthetic",
        "hiretrack_test",
        "hiretrack_staging",
        "HireTrack-Staging-01",
    ],
)
def test_atlas_database_guard_accepts_synthetic_test_or_staging_names(database_name):
    assert _validate_synthetic_atlas_database(database_name) == database_name


@pytest.mark.parametrize(
    "database_name",
    [
        "",
        "   ",
        "hiretrack",
        "hiretrack_prod",
        "hiretrack_production_test",
        "staging_prod",
    ],
)
def test_atlas_database_guard_refuses_unsafe_or_production_names(database_name):
    with pytest.raises(ValueError):
        _validate_synthetic_atlas_database(database_name)


def test_cleanup_attempts_all_collections_and_always_closes_client():
    deleted: dict[str, list[ObjectId]] = {}
    closed = []

    class _FakeCollection:
        def __init__(self, name: str, *, fail: bool = False):
            self.name = name
            self.fail = fail

        def delete_many(self, query: dict):
            if self.fail:
                raise RuntimeError("synthetic-cleanup-failure")
            deleted[self.name] = list(query["_id"]["$in"])

    class _FakeClient:
        def close(self):
            closed.append(True)

    id_a, id_b, id_c = ObjectId(), ObjectId(), ObjectId()
    fake_db = {
        "ai_embeddings": _FakeCollection("ai_embeddings", fail=True),
        "ai_job_embeddings": _FakeCollection("ai_job_embeddings"),
        "applications": _FakeCollection("applications"),
        "job_requisitions": _FakeCollection("job_requisitions"),
    }
    failed = _cleanup_created_documents(
        fake_db,
        {
            "ai_embeddings": [id_a],
            "ai_job_embeddings": [id_b],
            "applications": [id_c],
            "job_requisitions": [],
        },
        _FakeClient(),
    )
    assert failed == ["ai_embeddings"]
    assert deleted == {"ai_job_embeddings": [id_b], "applications": [id_c]}
    assert closed == [True]


@pytest.mark.skipif(
    not _atlas_env_configured(),
    reason=(
        "Opt-in live Atlas $vectorSearch smoke test requires "
        "HIRETRACK_TEST_ATLAS_URI and HIRETRACK_TEST_ATLAS_VECTOR_INDEX"
    ),
)
def test_atlas_live_vector_search_smoke():
    uri = os.environ["HIRETRACK_TEST_ATLAS_URI"].strip()
    index_name = os.environ["HIRETRACK_TEST_ATLAS_VECTOR_INDEX"].strip()
    index_version = (
        os.environ.get("HIRETRACK_TEST_ATLAS_VECTOR_INDEX_VERSION", "atlas-vec-v1").strip()
        or "atlas-vec-v1"
    )
    explicit_database = os.environ.get("HIRETRACK_TEST_ATLAS_DATABASE")

    try:
        database_name = _validate_synthetic_atlas_database(
            _resolve_target_database(uri, explicit_database)
        )
    except ValueError as exc:
        pytest.fail(str(exc))

    metadata = EmbeddingMetadata(
        model=MATCHING_MODEL,
        dimensions=MATCHING_DIMENSIONS,
        normalization=MATCHING_NORMALIZATION,
        text_prep_version=MATCHING_TEXT_PREP_VERSION,
        index_version=index_version,
    )
    if not metadata.is_supported():
        pytest.fail("HIRETRACK_TEST_ATLAS_VECTOR_INDEX_VERSION is not a supported index_version")

    settings = Settings(
        _env_file=None,
        mongodb_uri=SecretStr(uri),
        mongodb_database=database_name,
        semantic_matching_enabled=True,
        atlas_vector_index_name=index_name,
        atlas_vector_index_version=index_version,
    )

    now = datetime.now(UTC).replace(microsecond=0)
    run_tag = f"synthetic-atlas-optin-{secrets.token_hex(8)}"
    required = ["Synthetic Python experience", "Synthetic distributed systems"]
    preferred = ["Synthetic FastAPI experience"]
    criteria_ver = job_criteria_version(required, preferred)

    job_a_id = ObjectId()
    job_b_id = ObjectId()
    app_in_scope_id = ObjectId()
    app_unpublished_id = ObjectId()
    app_other_job_id = ObjectId()
    assessment_in_scope_id = ObjectId()
    assessment_orphan_id = ObjectId()
    assessment_other_job_id = ObjectId()
    job_emb_id = ObjectId()
    emb_in_scope_id = ObjectId()
    emb_orphan_id = ObjectId()
    emb_other_job_id = ObjectId()
    recruiter_id = ObjectId()
    unassigned_interviewer_id = ObjectId()

    run_in_scope = secrets.token_hex(16)
    run_orphan = secrets.token_hex(16)
    run_other_job = secrets.token_hex(16)

    # In-memory staff actor contexts; execute_semantic_matching never queries db.internal_users.
    recruiter_doc = {
        "_id": recruiter_id,
        "roles": ["recruiter"],
        "active": True,
    }
    unassigned_interviewer_doc = {
        "_id": unassigned_interviewer_id,
        "roles": ["interviewer"],
        "active": True,
    }

    # Pre-register all synthetic _ids before any database write so partial failures still clean up.
    created_ids: dict[str, list[ObjectId]] = {
        "ai_embeddings": [emb_in_scope_id, emb_orphan_id, emb_other_job_id],
        "ai_job_embeddings": [job_emb_id],
        "applications": [app_in_scope_id, app_unpublished_id, app_other_job_id],
        "job_requisitions": [job_a_id, job_b_id],
    }

    client = MongoClient(uri, serverSelectionTimeoutMS=5000, tz_aware=True)
    db = client[database_name]
    test_succeeded = False

    try:
        db.job_requisitions.insert_many(
            [
                {
                    "_id": job_a_id,
                    "status": "published",
                    "title": f"Synthetic Opt-In Job A ({run_tag})",
                    "qualifications": {"required": required, "preferred": preferred},
                    "synthetic_optin_tag": run_tag,
                },
                {
                    "_id": job_b_id,
                    "status": "published",
                    "title": f"Synthetic Opt-In Job B ({run_tag})",
                    "qualifications": {"required": ["Synthetic Go"], "preferred": []},
                    "synthetic_optin_tag": run_tag,
                },
            ]
        )

        db.applications.insert_many(
            [
                {
                    "_id": app_in_scope_id,
                    "job_id": job_a_id,
                    "state": "Applied",
                    "candidate": {
                        "full_name": "Synthetic Opt-In In-Scope",
                        "email": "optin-in-scope@example.com",
                    },
                    "resume": {
                        "run_id": run_in_scope,
                        "processing_status": "completed",
                        "assessment_id": assessment_in_scope_id,
                        "finished_at": now,
                    },
                    "created_at": now,
                    "updated_at": now,
                    "synthetic_optin_tag": run_tag,
                },
                {
                    "_id": app_unpublished_id,
                    "job_id": job_a_id,
                    "state": "Applied",
                    "candidate": {
                        "full_name": "Synthetic Opt-In Unpublished",
                        "email": "optin-unpublished@example.com",
                    },
                    "resume": {
                        "run_id": run_orphan,
                        "processing_status": "pending",
                    },
                    "created_at": now,
                    "updated_at": now,
                    "synthetic_optin_tag": run_tag,
                },
                {
                    "_id": app_other_job_id,
                    "job_id": job_b_id,
                    "state": "Applied",
                    "candidate": {
                        "full_name": "Synthetic Opt-In Other Job",
                        "email": "optin-other-job@example.com",
                    },
                    "resume": {
                        "run_id": run_other_job,
                        "processing_status": "completed",
                        "assessment_id": assessment_other_job_id,
                        "finished_at": now,
                    },
                    "created_at": now,
                    "updated_at": now,
                    "synthetic_optin_tag": run_tag,
                },
            ]
        )

        job_emb_doc = {
            "_id": job_emb_id,
            **prepare_job_embedding_document(
                job_id=job_a_id,
                job_criteria_version=criteria_ver,
                vector=_synthetic_vector(1.0, 0.0),
                metadata=metadata,
                created_at=now,
            ),
        }
        db.ai_job_embeddings.insert_one(job_emb_doc)

        emb_docs = [
            {
                "_id": emb_in_scope_id,
                **prepare_embedding_document(
                    application_id=app_in_scope_id,
                    run_id=run_in_scope,
                    assessment_id=assessment_in_scope_id,
                    job_id=job_a_id,
                    vector=_synthetic_vector(0.95, 0.31225),
                    metadata=metadata,
                    created_at=now,
                ),
            },
            {
                "_id": emb_orphan_id,
                **prepare_embedding_document(
                    application_id=app_unpublished_id,
                    run_id=run_orphan,
                    assessment_id=assessment_orphan_id,
                    job_id=job_a_id,
                    vector=_synthetic_vector(1.0, 0.0),
                    metadata=metadata,
                    created_at=now,
                ),
            },
            {
                "_id": emb_other_job_id,
                **prepare_embedding_document(
                    application_id=app_other_job_id,
                    run_id=run_other_job,
                    assessment_id=assessment_other_job_id,
                    job_id=job_b_id,
                    vector=_synthetic_vector(1.0, 0.0),
                    metadata=metadata,
                    created_at=now,
                ),
            },
        ]
        db.ai_embeddings.insert_many(emb_docs)

        # Short bounded poll for Atlas Vector Search eventual index visibility.
        deadline = time.monotonic() + _INDEX_VISIBILITY_TIMEOUT_SECONDS
        result = None
        while True:
            result = execute_semantic_matching(
                db,
                user=recruiter_doc,
                job_id=job_a_id,
                settings=settings,
                limit=10,
            )
            if result["state"] != "empty" or time.monotonic() >= deadline:
                break
            time.sleep(_INDEX_VISIBILITY_POLL_SECONDS)

        assert result is not None
        validate_payload(result, "SemanticMatchResponse")
        assert result["state"] == "available", (
            f"Expected state='available', got state={result['state']!r} "
            f"(reason={result['unavailable_reason']!r})"
        )
        assert result["advisory_only"] is True
        assert result["scoring_basis"] == "semantic_similarity_v1"
        assert result["distinct_from_fit_rating"] is True

        matches = result["matches"]
        assert [item["application_id"] for item in matches] == [str(app_in_scope_id)]
        assert matches[0]["run_id"] == run_in_scope
        assert matches[0]["assessment_id"] == str(assessment_in_scope_id)
        assert matches[0]["is_latest_run"] is True

        serialized = json.dumps(result)
        assert '"vector"' not in serialized
        assert '"fit_rating"' not in serialized
        assert str(app_unpublished_id) not in serialized
        assert str(app_other_job_id) not in serialized

        # Unassigned interviewer receives no matches from the same live Atlas index.
        interviewer_result = execute_semantic_matching(
            db,
            user=unassigned_interviewer_doc,
            job_id=job_a_id,
            settings=settings,
            limit=10,
        )
        validate_payload(interviewer_result, "SemanticMatchResponse")
        assert interviewer_result["state"] == "empty"
        assert interviewer_result["matches"] == []
        test_succeeded = True
    finally:
        failed_collections = _cleanup_created_documents(db, created_ids, client)
        if test_succeeded and failed_collections:
            raise RuntimeError(
                "Atlas opt-in cleanup failed for collections: "
                + ", ".join(failed_collections)
            )
