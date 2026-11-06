"""Audit-record builder for AI service events (W2-D04e, W2-D05, W2-D09b).

Only references, versions, anomaly codes and masked-item counts are recorded.
The anomaly argument is retained for compatibility but free-form values are
rejected; callers must use anomaly_code for service events.

The remaining string fields (entity id, references, versions) are restricted to
token-like characters with no whitespace, "@" or other free-text punctuation.
This blocks sentences, e-mail addresses and pasted resume text, but a single
plain word still matches the pattern; callers remain responsible for passing
identifiers and versions only.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from app.ai.anomalies import AnomalyCode

SERVICE_NAME = "ai-pipeline"
_MASK_KEYS = {"email", "phone", "url", "national_id", "iban"}
_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:\-]{1,128}$")
_REFERENCE_PATTERN = re.compile(r"^[A-Za-z0-9_./:#\[\]\-]{1,512}$")
_VERSION_PATTERN = re.compile(r"^[A-Za-z0-9_.:\-]{1,200}$")
_SERVICE_ACTIONS = frozenset({
    "ai.text_extraction.completed", "ai.text_extraction.failed",
    "ai.profile.generated", "ai.profile.failed",
    "ai.assessment.generated", "ai.assessment.failed",
    "ai.embedding.generated", "ai.embedding.failed",
})


def _check(value: str | None, pattern: re.Pattern[str], field: str) -> None:
    """Validate without echoing the rejected value."""

    if value is not None and not pattern.fullmatch(value):
        raise ValueError(f"Invalid {field}: only token-like identifiers are allowed")


def build_ai_audit_event(
    *,
    action: str,
    entity_id: str,
    model_version: str | None = None,
    prompt_version: str | None = None,
    schema_version: str | None = None,
    embedding_model_version: str | None = None,
    input_reference: str | None = None,
    output_reference: str | None = None,
    anomaly_code: AnomalyCode | None = None,
    anomaly: str | None = None,
    masked_counts: dict[str, int] | None = None,
    occurred_at: datetime | None = None,
) -> dict[str, Any]:
    if action not in _SERVICE_ACTIONS:
        raise ValueError("Use this builder only for AI service events")
    if anomaly is not None:
        raise ValueError("Free-form anomaly text is not allowed; use anomaly_code")
    _check(entity_id, _ID_PATTERN, "entity_id")
    _check(input_reference, _REFERENCE_PATTERN, "input_reference")
    _check(output_reference, _REFERENCE_PATTERN, "output_reference")
    for field, value in (
        ("model_version", model_version),
        ("prompt_version", prompt_version),
        ("schema_version", schema_version),
        ("embedding_model_version", embedding_model_version),
    ):
        _check(value, _VERSION_PATTERN, field)
    unknown = set(masked_counts or {}) - _MASK_KEYS
    if unknown:
        raise ValueError("Unsupported masked_counts keys")
    if any(type(count) is not int or count < 0 for count in (masked_counts or {}).values()):
        raise ValueError("masked_counts values must be non-negative integers")

    event: dict[str, Any] = {
        "actor_type": "service",
        "action": action,
        "entity_type": "application",
        "entity_id": entity_id,
        "service_name": SERVICE_NAME,
        "occurred_at": (occurred_at or datetime.now(UTC)).isoformat(),
    }
    optional = {
        "model_version": model_version,
        "prompt_version": prompt_version,
        "schema_version": schema_version,
        "embedding_model_version": embedding_model_version,
        "input_reference": input_reference,
        "output_reference": output_reference,
        "anomaly_code": anomaly_code.value if anomaly_code else None,
        "masked_counts": dict(masked_counts) if masked_counts else None,
    }
    event.update({key: value for key, value in optional.items() if value is not None})
    return event
