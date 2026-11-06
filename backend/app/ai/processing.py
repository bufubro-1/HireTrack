"""Stage-attempt records, retry policy and aggregate status (W2-D06a/b/c).

One immutable record per stage attempt. A terminal record never changes; a retry
opens a new record with attempt + 1. These are pure domain objects: persistence
in MongoDB is wired in a later step once the storage contract is settled.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from app.ai.anomalies import AnomalyCode, StageName, StageStatus

TERMINAL = frozenset({StageStatus.COMPLETED, StageStatus.UNCERTAIN, StageStatus.FAILED})
MAIN_STAGES = (StageName.TEXT_EXTRACTION, StageName.PROFILE_EXTRACTION, StageName.ASSESSMENT)

STALE_AFTER = timedelta(minutes=10)
TRANSIENT_CODES = frozenset(
    {
        AnomalyCode.PROVIDER_TIMEOUT,
        AnomalyCode.PROVIDER_ERROR,
        AnomalyCode.EMBEDDING_FAILED,
        AnomalyCode.PROCESSING_INTERRUPTED,
    }
)
MAX_TRANSIENT_RETRIES = 2  # three attempts in total
MAX_SCHEMA_RETRIES = 1
BACKOFF_SECONDS = (2, 8)


class InvalidTransition(ValueError):
    pass


@dataclass(frozen=True)
class ProcessingAttempt:
    application_id: str
    run_id: str
    stage: StageName
    attempt: int
    status: StageStatus
    anomaly_code: AnomalyCode | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None

    @classmethod
    def new(cls, application_id: str, run_id: str, stage: StageName, attempt: int = 1):
        return cls(application_id, run_id, stage, attempt, StageStatus.PENDING)

    def start(self, now: datetime) -> "ProcessingAttempt":
        if self.status is not StageStatus.PENDING:
            raise InvalidTransition("Only a pending attempt can start")
        return replace(self, status=StageStatus.PROCESSING, started_at=now)

    def finish(
        self,
        status: StageStatus,
        now: datetime,
        anomaly_code: AnomalyCode | None = None,
    ) -> "ProcessingAttempt":
        if self.status is not StageStatus.PROCESSING:
            raise InvalidTransition("Only a processing attempt can finish")
        if status not in TERMINAL:
            raise InvalidTransition("Finish with a terminal status")
        return replace(self, status=status, anomaly_code=anomaly_code, finished_at=now)


def retry_delay_seconds(anomaly_code: AnomalyCode | None, attempt: int) -> int | None:
    """Seconds to wait before the next attempt, or None when no retry is allowed.

    `attempt` is the 1-based number of the attempt that just failed.
    """

    if anomaly_code in TRANSIENT_CODES:
        if attempt <= MAX_TRANSIENT_RETRIES:
            # An interrupted run restarts immediately; provider errors back off.
            if anomaly_code is AnomalyCode.PROCESSING_INTERRUPTED:
                return 0
            return BACKOFF_SECONDS[attempt - 1]
        return None
    if anomaly_code is AnomalyCode.SCHEMA_MISMATCH:
        return 0 if attempt <= MAX_SCHEMA_RETRIES else None
    # PDF_* and LANGUAGE_UNSUPPORTED are deterministic: retrying cannot help.
    return None


def next_attempt(failed: ProcessingAttempt) -> ProcessingAttempt | None:
    if failed.status is not StageStatus.FAILED:
        return None
    if retry_delay_seconds(failed.anomaly_code, failed.attempt) is None:
        return None
    return ProcessingAttempt.new(
        failed.application_id, failed.run_id, failed.stage, failed.attempt + 1
    )


def last_attempts(attempts: list[ProcessingAttempt]) -> dict[StageName, ProcessingAttempt]:
    latest: dict[StageName, ProcessingAttempt] = {}
    for item in attempts:
        current = latest.get(item.stage)
        if current is None or item.attempt > current.attempt:
            latest[item.stage] = item
    return latest


def aggregate_status(attempts: list[ProcessingAttempt]) -> str:
    """Aggregate processing_status from the last attempt of each main stage.

    failed wins, then pending/processing, then uncertain, then completed.
    The embedding stage is ignored: its failure never fails the assessment.
    """

    latest = last_attempts(attempts)
    main = [latest.get(stage) for stage in MAIN_STAGES]
    present = [item for item in main if item is not None]
    if not present:
        return StageStatus.PENDING.value
    if any(item.status is StageStatus.FAILED for item in present):
        return StageStatus.FAILED.value
    unfinished = any(item is None or item.status not in TERMINAL for item in main)
    if unfinished:
        started = any(item.status is not StageStatus.PENDING for item in present)
        return StageStatus.PROCESSING.value if started else StageStatus.PENDING.value
    if any(item.status is StageStatus.UNCERTAIN for item in present):
        return StageStatus.UNCERTAIN.value
    return StageStatus.COMPLETED.value


def find_stale(
    attempts: list[ProcessingAttempt], now: datetime, max_age: timedelta = STALE_AFTER
) -> list[ProcessingAttempt]:
    """Latest attempts stuck in processing for longer than max_age (e.g. after a restart)."""

    return [
        item
        for item in last_attempts(attempts).values()
        if item.status is StageStatus.PROCESSING
        and item.started_at is not None
        and now - item.started_at > max_age
    ]


def interrupt(stale: ProcessingAttempt, now: datetime) -> ProcessingAttempt:
    return stale.finish(StageStatus.FAILED, now, AnomalyCode.PROCESSING_INTERRUPTED)
