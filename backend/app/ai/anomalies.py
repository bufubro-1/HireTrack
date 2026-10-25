"""Anomaly codes and stage vocabulary shared with api/openapi.yaml."""

from enum import StrEnum


class AnomalyCode(StrEnum):
    PDF_NO_TEXT = "PDF_NO_TEXT"
    PDF_ENCRYPTED = "PDF_ENCRYPTED"
    PDF_CORRUPT = "PDF_CORRUPT"
    PDF_LOW_TEXT_QUALITY = "PDF_LOW_TEXT_QUALITY"
    PDF_TEXT_TRUNCATED = "PDF_TEXT_TRUNCATED"
    LANGUAGE_UNSUPPORTED = "LANGUAGE_UNSUPPORTED"
    SCHEMA_MISMATCH = "SCHEMA_MISMATCH"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"
    PROVIDER_TIMEOUT = "PROVIDER_TIMEOUT"
    PROVIDER_ERROR = "PROVIDER_ERROR"
    EMBEDDING_FAILED = "EMBEDDING_FAILED"
    PROCESSING_INTERRUPTED = "PROCESSING_INTERRUPTED"


class StageName(StrEnum):
    TEXT_EXTRACTION = "text_extraction"
    PROFILE_EXTRACTION = "profile_extraction"
    ASSESSMENT = "assessment"
    EMBEDDING = "embedding"


class StageStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    UNCERTAIN = "uncertain"
    FAILED = "failed"
