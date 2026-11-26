"""Embedding-space metadata and vector validation for semantic matching (#100)."""

import math
import re
from dataclasses import dataclass
from datetime import UTC, datetime

from bson import ObjectId

MATCHING_MODEL = "gemini-embedding-001"
MATCHING_DIMENSIONS = 768
MATCHING_NORMALIZATION = "l2"
MATCHING_TEXT_PREP_VERSION = "profile-job-v1"
_INDEX_VERSION = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
_JOB_CRITERIA_VERSION = re.compile(r"jc1-[0-9a-f]{16}")


@dataclass(frozen=True)
class EmbeddingMetadata:
    model: str
    dimensions: int
    normalization: str
    text_prep_version: str
    index_version: str

    def is_supported(self) -> bool:
        return (
            type(self.model) is str
            and self.model == MATCHING_MODEL
            and type(self.dimensions) is int
            and self.dimensions == MATCHING_DIMENSIONS
            and type(self.normalization) is str
            and self.normalization == MATCHING_NORMALIZATION
            and type(self.text_prep_version) is str
            and self.text_prep_version == MATCHING_TEXT_PREP_VERSION
            and type(self.index_version) is str
            and _INDEX_VERSION.fullmatch(self.index_version) is not None
        )

    def document_fields(self) -> dict[str, str | int]:
        return {
            "model": self.model,
            "dimensions": self.dimensions,
            "normalization": self.normalization,
            "text_prep_version": self.text_prep_version,
            "index_version": self.index_version,
        }


def normalized_embedding(values: object) -> tuple[float, ...]:
    """Validate and L2-normalize the reduced-dimensional vector without truncation."""

    if (
        not isinstance(values, (list, tuple))
        or len(values) != MATCHING_DIMENSIONS
        or any(isinstance(value, bool) or not isinstance(value, (int, float)) for value in values)
    ):
        raise ValueError("Invalid matching embedding")

    try:
        vector = tuple(float(value) for value in values)
    except OverflowError:
        raise ValueError("Invalid matching embedding") from None

    if any(not math.isfinite(value) for value in vector):
        raise ValueError("Invalid matching embedding")

    # Scale before taking the norm so extreme finite values can still be normalized.
    scale = max(map(abs, vector))
    if scale == 0:
        raise ValueError("Invalid matching embedding")
    scaled = tuple(value / scale for value in vector)
    norm = math.hypot(*scaled)
    return tuple(value / norm for value in scaled)


def prepare_embedding_document(
    *,
    application_id: ObjectId,
    run_id: str,
    assessment_id: ObjectId,
    job_id: ObjectId,
    vector: object,
    metadata: EmbeddingMetadata,
    created_at: datetime,
) -> dict:
    """Build a private ai_embeddings document for a future fenced publisher."""

    if (
        not all(isinstance(identifier, ObjectId) for identifier in (application_id, assessment_id, job_id))
        or type(run_id) is not str
        or not 0 < len(run_id) <= 128
    ):
        raise ValueError("Invalid matching embedding references")
    try:
        run_id.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Invalid matching embedding references") from None
    if not isinstance(created_at, datetime) or created_at.utcoffset() is None:
        raise ValueError("Invalid matching embedding timestamp")
    if not isinstance(metadata, EmbeddingMetadata) or not metadata.is_supported():
        raise ValueError("Invalid matching embedding metadata")

    return {
        "application_id": application_id,
        "run_id": run_id,
        "assessment_id": assessment_id,
        "job_id": job_id,
        "vector": list(normalized_embedding(vector)),
        **metadata.document_fields(),
        "created_at": created_at.astimezone(UTC),
    }


def prepare_job_embedding_document(
    *,
    job_id: ObjectId,
    job_criteria_version: str,
    vector: object,
    metadata: EmbeddingMetadata,
    created_at: datetime,
) -> dict:
    """Build a private ai_job_embeddings document for requisition criteria matching."""

    if (
        not isinstance(job_id, ObjectId)
        or type(job_criteria_version) is not str
        or _JOB_CRITERIA_VERSION.fullmatch(job_criteria_version) is None
    ):
        raise ValueError("Invalid job matching embedding references")
    if not isinstance(created_at, datetime) or created_at.utcoffset() is None:
        raise ValueError("Invalid matching embedding timestamp")
    if not isinstance(metadata, EmbeddingMetadata) or not metadata.is_supported():
        raise ValueError("Invalid matching embedding metadata")

    return {
        "job_id": job_id,
        "job_criteria_version": job_criteria_version,
        "vector": list(normalized_embedding(vector)),
        **metadata.document_fields(),
        "created_at": created_at.astimezone(UTC),
    }


def configured_embedding_metadata(settings) -> EmbeddingMetadata | None:
    """Resolve supported embedding metadata from runtime settings, or None when unconfigured."""

    index_version = getattr(settings, "atlas_vector_index_version", None)
    model_id = getattr(settings, "gemini_embedding_model_id", None)
    if type(index_version) is not str or _INDEX_VERSION.fullmatch(index_version) is None:
        return None
    if model_id is not None and (type(model_id) is not str or model_id != MATCHING_MODEL):
        return None
    return EmbeddingMetadata(
        model=MATCHING_MODEL,
        dimensions=MATCHING_DIMENSIONS,
        normalization=MATCHING_NORMALIZATION,
        text_prep_version=MATCHING_TEXT_PREP_VERSION,
        index_version=index_version,
    )
