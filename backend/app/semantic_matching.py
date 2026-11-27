"""Advisory semantic matching adapter, post-search verification, and staff endpoint."""

import math
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Annotated, ClassVar, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from app.ai.embeddings import (
    MATCHING_MODEL,
    EmbeddingMetadata,
    configured_embedding_metadata,
    normalized_embedding,
)
from app.ai.gemini_prompts import job_embedding_text
from app.ai.provenance import job_criteria_version
from app.application_workflow import human_reader
from app.applications import application_reader, audit_admin_read, staff_scope, utc_text
from app.config import Settings
from app.recruitment import QualificationSet, database

MAX_PREFILTER_APPLICATION_IDS = 500
_PUBLISHED_STATUSES = ("completed", "uncertain")

UnavailableReason = Literal[
    "model_unavailable",
    "index_unavailable",
    "version_mismatch",
    "invalid_embedding",
    "scope_unavailable",
    "scope_too_large",
    "job_embedding_unavailable",
    "empty_qualifications",
]


@dataclass(frozen=True)
class MatchingUnavailable:
    state: ClassVar[Literal["unavailable"]] = "unavailable"
    reason: UnavailableReason


@dataclass(frozen=True)
class MatchingEmpty:
    state: ClassVar[Literal["empty"]] = "empty"


@dataclass(frozen=True)
class MatchingQuery:
    """Internal input to the Atlas $vectorSearch adapter. Never serialize this as an API response."""

    vector: tuple[float, ...] = field(repr=False)
    prefilter: dict = field(repr=False)


def prepare_matching_query(
    applications: Collection,
    *,
    user: dict,
    job_id: ObjectId,
    vector: object,
    available_model: str | None,
    query_metadata: EmbeddingMetadata | None,
    index_metadata: EmbeddingMetadata | None,
    max_scope_ids: int = MAX_PREFILTER_APPLICATION_IDS,
) -> MatchingQuery | MatchingEmpty | MatchingUnavailable:
    """Use the authenticated user and server-verified model/index metadata.

    The application collection is the source of caller scope. Embedding rows cannot
    grant access. Apply the bounded prefilter before ranking and recheck authorization
    and published assessment references before returning results in the search adapter.
    """

    if not isinstance(user.get("_id"), ObjectId):
        raise HTTPException(403, "Forbidden")
    human_reader(application_reader(user))
    if not isinstance(job_id, ObjectId):
        raise HTTPException(422, "Invalid job ID")
    if type(max_scope_ids) is not int or max_scope_ids < 1:
        raise ValueError("max_scope_ids must be a positive integer")

    if available_model is None:
        return MatchingUnavailable("model_unavailable")
    if index_metadata is None:
        return MatchingUnavailable("index_unavailable")
    if (
        available_model != MATCHING_MODEL
        or not isinstance(index_metadata, EmbeddingMetadata)
        or not index_metadata.is_supported()
        or not isinstance(query_metadata, EmbeddingMetadata)
        or not query_metadata.is_supported()
        or query_metadata != index_metadata
    ):
        return MatchingUnavailable("version_mismatch")
    try:
        normalized = normalized_embedding(vector)
    except ValueError:
        return MatchingUnavailable("invalid_embedding")

    job = {"job_id": job_id}
    scope = staff_scope(user)
    application_filter = {"$and": [job, scope]} if scope else job
    try:
        cursor = applications.find(application_filter, {"_id": 1})
        if hasattr(cursor, "limit"):
            cursor = cursor.limit(max_scope_ids + 1)
        application_ids = [
            doc["_id"]
            for doc in cursor
            if isinstance(doc, dict) and isinstance(doc.get("_id"), ObjectId)
        ]
    except PyMongoError:
        return MatchingUnavailable("scope_unavailable")
    if len(application_ids) > max_scope_ids:
        return MatchingUnavailable("scope_too_large")
    if not application_ids:
        return MatchingEmpty()

    return MatchingQuery(
        vector=normalized,
        prefilter={
            **index_metadata.document_fields(),
            **job,
            "application_id": {"$in": application_ids},
        },
    )


def build_vector_search_pipeline(
    query: MatchingQuery,
    *,
    index_name: str,
    limit: int = 20,
    num_candidates: int | None = None,
) -> list[dict]:
    """Build the Atlas $vectorSearch aggregation pipeline without projecting raw vectors."""

    if not isinstance(query, MatchingQuery):
        raise ValueError("query must be a MatchingQuery")  # noqa: TRY004
    if type(index_name) is not str or not (1 <= len(index_name) <= 128):
        raise ValueError("index_name must be a non-empty string up to 128 characters")
    if type(limit) is not int or not (1 <= limit <= 50):
        raise ValueError("limit must be an integer between 1 and 50")
    candidates = (
        num_candidates
        if num_candidates is not None
        else min(max(limit * 10, 50), 1000)
    )
    if type(candidates) is not int or candidates < limit:
        raise ValueError("num_candidates must be an integer greater than or equal to limit")

    return [
        {
            "$vectorSearch": {
                "index": index_name,
                "path": "vector",
                "queryVector": list(query.vector),
                "filter": query.prefilter,
                "numCandidates": candidates,
                "limit": limit,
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


def _published_pointer(doc: dict) -> tuple[ObjectId, str, datetime, bool] | None:
    """Resolve the application's current published assessment pointer.

    Returns (assessment_id, run_id, finished_at, is_latest_run) or None.
    """

    resume = doc.get("resume")
    if isinstance(resume, dict) and resume.get("processing_status") in _PUBLISHED_STATUSES:
        assessment_id = resume.get("assessment_id")
        run_id = resume.get("run_id")
        finished_at = resume.get("finished_at")
        if (
            isinstance(assessment_id, ObjectId)
            and type(run_id) is str
            and bool(run_id)
            and isinstance(finished_at, datetime)
        ):
            return (assessment_id, run_id, finished_at, True)
        return None

    last = doc.get("ai_last_result")
    if isinstance(last, dict) and last.get("processing_status") in _PUBLISHED_STATUSES:
        assessment_id = last.get("assessment_id")
        run_id = last.get("run_id")
        finished_at = last.get("finished_at")
        if (
            isinstance(assessment_id, ObjectId)
            and type(run_id) is str
            and bool(run_id)
            and isinstance(finished_at, datetime)
        ):
            return (assessment_id, run_id, finished_at, False)
    return None


def execute_semantic_matching(
    db,
    *,
    user: dict,
    job_id: ObjectId,
    settings: Settings,
    limit: int = 20,
) -> dict:
    """Execute advisory semantic matching for a requisition with post-search verification."""

    if not isinstance(user.get("_id"), ObjectId):
        raise HTTPException(403, "Forbidden")
    human_reader(application_reader(user))
    if not isinstance(job_id, ObjectId):
        raise HTTPException(422, "Invalid job ID")
    if type(limit) is not int or not (1 <= limit <= 50):
        raise HTTPException(422, "Invalid limit")

    try:
        job = db.job_requisitions.find_one({"_id": job_id}, {"qualifications": 1})
    except PyMongoError:
        raise HTTPException(503, "Database unavailable") from None
    if job is None:
        raise HTTPException(404, "Requisition not found")

    def _response(
        state: Literal["available", "empty", "unavailable"],
        *,
        unavailable_reason: UnavailableReason | None = None,
        metadata: EmbeddingMetadata | None = None,
        matches: list[dict] | None = None,
    ) -> dict:
        return {
            "job_id": str(job_id),
            "advisory_only": True,
            "scoring_basis": "semantic_similarity_v1",
            "distinct_from_fit_rating": True,
            "state": state,
            "unavailable_reason": unavailable_reason,
            "embedding_space": metadata.document_fields() if metadata is not None else None,
            "matches": matches if matches is not None else [],
        }

    index_name = getattr(settings, "atlas_vector_index_name", None)
    if (
        not getattr(settings, "semantic_matching_enabled", False)
        or type(index_name) is not str
        or not (1 <= len(index_name) <= 128)
    ):
        return _response("unavailable", unavailable_reason="index_unavailable")

    index_metadata = configured_embedding_metadata(settings)
    if index_metadata is None:
        model_id = getattr(settings, "gemini_embedding_model_id", None)
        if model_id is not None and (type(model_id) is not str or model_id != MATCHING_MODEL):
            return _response("unavailable", unavailable_reason="version_mismatch")
        return _response("unavailable", unavailable_reason="index_unavailable")

    qualifications = job.get("qualifications")
    if not isinstance(qualifications, dict):
        qualifications = {}
    raw_required = qualifications.get("required")
    raw_preferred = qualifications.get("preferred")
    required = list(raw_required) if isinstance(raw_required, list) else []
    preferred = list(raw_preferred) if isinstance(raw_preferred, list) else []
    try:
        job_embedding_text(QualificationSet(required=required, preferred=preferred))
        criteria_version = job_criteria_version(required, preferred)
    except ValueError:
        return _response(
            "unavailable",
            unavailable_reason="empty_qualifications",
            metadata=index_metadata,
        )

    try:
        job_embedding = db.ai_job_embeddings.find_one(
            {
                "job_id": job_id,
                "job_criteria_version": criteria_version,
                **index_metadata.document_fields(),
            }
        )
    except PyMongoError:
        return _response(
            "unavailable",
            unavailable_reason="scope_unavailable",
            metadata=index_metadata,
        )
    if job_embedding is None:
        return _response(
            "unavailable",
            unavailable_reason="job_embedding_unavailable",
            metadata=index_metadata,
        )

    prepared = prepare_matching_query(
        db.applications,
        user=user,
        job_id=job_id,
        vector=job_embedding.get("vector"),
        available_model=MATCHING_MODEL,
        query_metadata=index_metadata,
        index_metadata=index_metadata,
    )
    if isinstance(prepared, MatchingUnavailable):
        return _response(
            "unavailable",
            unavailable_reason=prepared.reason,
            metadata=index_metadata,
        )
    if isinstance(prepared, MatchingEmpty):
        return _response("empty", metadata=index_metadata)

    # Restrict the search to each application's current published run so older
    # reanalysis embeddings cannot consume the limit and be dropped afterwards.
    try:
        pointer_docs = list(
            db.applications.find(
                {"_id": prepared.prefilter["application_id"], "job_id": job_id},
                {"resume": 1, "ai_last_result": 1},
            )
        )
    except PyMongoError:
        return _response(
            "unavailable",
            unavailable_reason="scope_unavailable",
            metadata=index_metadata,
        )
    published_ids = [
        pointer[0]
        for pointer in (_published_pointer(doc) for doc in pointer_docs if isinstance(doc, dict))
        if pointer is not None
    ]
    if not published_ids:
        return _response("empty", metadata=index_metadata)
    prepared = replace(
        prepared,
        prefilter={**prepared.prefilter, "assessment_id": {"$in": published_ids}},
    )

    pipeline = build_vector_search_pipeline(prepared, index_name=index_name, limit=limit)
    try:
        raw_hits = list(db.ai_embeddings.aggregate(pipeline))
    except PyMongoError:
        return _response(
            "unavailable",
            unavailable_reason="index_unavailable",
            metadata=index_metadata,
        )

    hit_app_ids = list(
        dict.fromkeys(
            hit.get("application_id")
            for hit in raw_hits
            if isinstance(hit, dict) and isinstance(hit.get("application_id"), ObjectId)
        )
    )
    if not hit_app_ids:
        return _response("empty", metadata=index_metadata)

    scope = staff_scope(user)
    verify_filter: dict = {"_id": {"$in": hit_app_ids}, "job_id": job_id}
    if scope:
        verify_filter = {"$and": [verify_filter, scope]}
    try:
        authorized_docs = list(
            db.applications.find(
                verify_filter,
                {"_id": 1, "job_id": 1, "resume": 1, "ai_last_result": 1},
            )
        )
    except PyMongoError:
        return _response(
            "unavailable",
            unavailable_reason="scope_unavailable",
            metadata=index_metadata,
        )
    authorized_by_id = {
        doc["_id"]: doc
        for doc in authorized_docs
        if isinstance(doc, dict) and isinstance(doc.get("_id"), ObjectId)
    }

    expected_fields = index_metadata.document_fields()
    verified_by_app: dict[ObjectId, dict] = {}
    for hit in raw_hits:
        if not isinstance(hit, dict):
            continue
        app_id = hit.get("application_id")
        if not isinstance(app_id, ObjectId):
            continue
        app_doc = authorized_by_id.get(app_id)
        if app_doc is None:
            continue
        if hit.get("job_id") != job_id:
            continue
        if not all(
            type(hit.get(key)) is type(value) and hit.get(key) == value
            for key, value in expected_fields.items()
        ):
            continue
        pointer = _published_pointer(app_doc)
        if pointer is None:
            continue
        published_assessment_id, published_run_id, published_at, is_latest_run = pointer
        if (
            hit.get("assessment_id") != published_assessment_id
            or type(hit.get("run_id")) is not str
            or hit.get("run_id") != published_run_id
        ):
            continue
        score = hit.get("similarity_score")
        if (
            isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not math.isfinite(float(score))
        ):
            continue
        rounded_score = round(float(score), 6)
        existing = verified_by_app.get(app_id)
        if existing is None or rounded_score > existing["similarity_score"]:
            verified_by_app[app_id] = {
                "application_id": str(app_id),
                "run_id": published_run_id,
                "assessment_id": str(published_assessment_id),
                "similarity_score": rounded_score,
                "published_at": utc_text(published_at),
                "is_latest_run": is_latest_run,
            }

    if not verified_by_app:
        return _response("empty", metadata=index_metadata)

    ranked = sorted(
        verified_by_app.items(),
        key=lambda pair: (-pair[1]["similarity_score"], pair[1]["application_id"]),
    )[:limit]
    if "administrator" in user.get("roles", []):
        audit_admin_read(db, user, [authorized_by_id[app_id] for app_id, _ in ranked])

    matches = [item for _, item in ranked]
    return _response("available", metadata=index_metadata, matches=matches)


router = APIRouter()
MATCH_QUERY_PARAMETERS = frozenset({"limit"})


@router.get("/requisitions/{requisition_id}/semantic-matches")
def list_semantic_matches(
    requisition_id: str,
    request: Request,
    user: Annotated[dict, Depends(human_reader)],
    limit: int = Query(default=20, ge=1, le=50),
):
    params = request.query_params
    if set(params) - MATCH_QUERY_PARAMETERS or any(
        len(params.getlist(name)) > 1 for name in params
    ):
        raise HTTPException(422, "Unsupported semantic match query")
    try:
        job_oid = ObjectId(requisition_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(404, "Requisition not found") from None
    return execute_semantic_matching(
        database(request),
        user=user,
        job_id=job_oid,
        settings=request.app.state.settings,
        limit=limit,
    )
