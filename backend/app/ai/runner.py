"""Run one pipeline stage with retries, attempt records and safe audit events."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from pydantic import ValidationError

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.audit import build_ai_audit_event
from app.ai.processing import ProcessingAttempt, next_attempt, retry_delay_seconds


class ProviderTimeout(Exception):
    """The provider did not answer in time."""


class ProviderError(Exception):
    """The provider failed; the message is never recorded."""


class SchemaMismatch(Exception):
    """The provider answer did not match the expected schema."""


@dataclass(frozen=True)
class StageResult:
    """What a stage callable returns when it finishes without raising."""

    status: StageStatus
    value: Any = None
    anomaly_code: AnomalyCode | None = None
    output_reference: str | None = None


@dataclass
class StageOutcome:
    attempts: list[ProcessingAttempt] = field(default_factory=list)
    audit_events: list[dict[str, Any]] = field(default_factory=list)
    value: Any = None

    @property
    def final(self) -> ProcessingAttempt:
        return self.attempts[-1]


def classify_exception(exc: Exception) -> AnomalyCode:
    """Map an exception to an anomaly code. The exception text is never used."""

    if isinstance(exc, ProviderTimeout | TimeoutError):
        return AnomalyCode.PROVIDER_TIMEOUT
    if isinstance(exc, SchemaMismatch | ValidationError):
        return AnomalyCode.SCHEMA_MISMATCH
    return AnomalyCode.PROVIDER_ERROR


def run_stage(
    *,
    application_id: str,
    run_id: str,
    stage: StageName,
    call: Callable[[], StageResult],
    ok_action: str,
    fail_action: str,
    versions: dict[str, str] | None = None,
    input_reference: str | None = None,
    masked_counts: dict[str, int] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    classify: Callable[[Exception], AnomalyCode] = classify_exception,
) -> StageOutcome:
    """Execute `call`, retrying per W2-D06b. Records one attempt and one result event each."""

    outcome = StageOutcome()
    attempt = ProcessingAttempt.new(application_id, run_id, stage)
    version_fields = versions or {}

    while True:
        attempt = attempt.start(clock())
        try:
            result = call()
        except Exception as exc:  # noqa: BLE001 - classified without recording its text
            result = StageResult(StageStatus.FAILED, anomaly_code=classify(exc))

        attempt = attempt.finish(result.status, clock(), result.anomaly_code)
        failed = result.status is StageStatus.FAILED
        outcome.attempts.append(attempt)
        outcome.audit_events.append(
            build_ai_audit_event(
                action=fail_action if failed else ok_action,
                entity_id=application_id,
                input_reference=input_reference,
                output_reference=None if failed else result.output_reference,
                anomaly_code=result.anomaly_code,
                masked_counts=masked_counts,
                occurred_at=attempt.finished_at,
                **version_fields,
            )
        )

        if not failed:
            outcome.value = result.value
            return outcome

        delay = retry_delay_seconds(attempt.anomaly_code, attempt.attempt)
        following = next_attempt(attempt)
        if delay is None or following is None:
            return outcome
        if delay:
            sleep(delay)
        attempt = following
