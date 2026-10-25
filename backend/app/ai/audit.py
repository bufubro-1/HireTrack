"""Audit-record builder for AI service events (W2-D04e, W2-D05, W2-D09b).

Only references, versions, anomaly codes and masked-item counts are recorded.
Resume text, prompts and provider responses never enter an audit record.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from app.ai.anomalies import AnomalyCode

SERVICE_NAME = "ai-pipeline"
_MASK_KEYS = {"email", "phone", "url", "national_id", "iban"}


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
    if not action.startswith("ai.") or action == "ai.assessment.viewed":
        raise ValueError("Use this builder only for AI service events")
    unknown = set(masked_counts or {}) - _MASK_KEYS
    if unknown:
        raise ValueError(f"Unsupported masked_counts keys: {sorted(unknown)}")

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
        "anomaly": anomaly,
        "masked_counts": dict(masked_counts) if masked_counts else None,
    }
    event.update({key: value for key, value in optional.items() if value is not None})
    return event
