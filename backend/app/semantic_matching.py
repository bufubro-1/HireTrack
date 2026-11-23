"""Prepare an internal semantic matching query for an authenticated staff caller."""

from dataclasses import dataclass, field
from typing import ClassVar, Literal

from bson import ObjectId
from fastapi import HTTPException
from pymongo.collection import Collection
from pymongo.errors import PyMongoError

from app.ai.embeddings import MATCHING_MODEL, EmbeddingMetadata, normalized_embedding
from app.application_workflow import human_reader
from app.applications import application_reader, staff_scope

UnavailableReason = Literal[
    "model_unavailable", "index_unavailable", "version_mismatch", "invalid_embedding", "scope_unavailable",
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
    """Internal input to a future search adapter. Never serialize this as an API response."""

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
) -> MatchingQuery | MatchingEmpty | MatchingUnavailable:
    """Use the authenticated user and server-verified model/index metadata.

    The application collection is the source of caller scope. Embedding rows cannot
    grant access. Apply the prefilter before ranking and recheck authorization and
    published assessment references before returning results in the future adapter.
    """

    if not isinstance(user.get("_id"), ObjectId):
        raise HTTPException(403, "Forbidden")
    human_reader(application_reader(user))
    if not isinstance(job_id, ObjectId):
        raise HTTPException(422, "Invalid job ID")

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
        application_ids = [
            doc["_id"] for doc in applications.find(application_filter, {"_id": 1})
            if isinstance(doc.get("_id"), ObjectId)
        ]
    except PyMongoError:
        return MatchingUnavailable("scope_unavailable")
    if not application_ids:
        return MatchingEmpty()

    return MatchingQuery(
        vector=normalized,
        prefilter={**index_metadata.document_fields(), **job, "application_id": {"$in": application_ids}},
    )
