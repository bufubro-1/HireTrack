from datetime import UTC, datetime, timedelta

import pytest

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.processing import (
    InvalidTransition,
    ProcessingAttempt,
    aggregate_status,
    find_stale,
    interrupt,
    next_attempt,
    retry_delay_seconds,
)

NOW = datetime(2026, 11, 1, 12, 0, tzinfo=UTC)
T, P, A, E = (
    StageName.TEXT_EXTRACTION,
    StageName.PROFILE_EXTRACTION,
    StageName.ASSESSMENT,
    StageName.EMBEDDING,
)


def attempt(stage, status, number=1, code=None, started=None):
    return ProcessingAttempt("app-1", "run-1", stage, number, status, code, started)


def test_attempt_lifecycle_and_immutability():
    pending = ProcessingAttempt.new("app-1", "run-1", T)
    running = pending.start(NOW)
    done = running.finish(StageStatus.COMPLETED, NOW)
    assert (pending.status, running.status, done.status) == (
        StageStatus.PENDING,
        StageStatus.PROCESSING,
        StageStatus.COMPLETED,
    )
    with pytest.raises(InvalidTransition):
        done.finish(StageStatus.FAILED, NOW)  # terminal records never change
    with pytest.raises(InvalidTransition):
        pending.finish(StageStatus.COMPLETED, NOW)  # cannot skip processing
    with pytest.raises(InvalidTransition):
        running.finish(StageStatus.PROCESSING, NOW)  # must be terminal


@pytest.mark.parametrize(
    ("code", "attempt_no", "expected"),
    [
        (AnomalyCode.PROVIDER_TIMEOUT, 1, 2),
        (AnomalyCode.PROVIDER_ERROR, 2, 8),
        (AnomalyCode.PROVIDER_TIMEOUT, 3, None),  # at most 2 retries
        (AnomalyCode.EMBEDDING_FAILED, 1, 2),
        (AnomalyCode.SCHEMA_MISMATCH, 1, 0),
        (AnomalyCode.SCHEMA_MISMATCH, 2, None),  # one retry only
        (AnomalyCode.PROCESSING_INTERRUPTED, 1, 0),
        (AnomalyCode.PDF_NO_TEXT, 1, None),
        (AnomalyCode.PDF_ENCRYPTED, 1, None),
        (AnomalyCode.PDF_CORRUPT, 1, None),
        (AnomalyCode.LANGUAGE_UNSUPPORTED, 1, None),
        (None, 1, None),
    ],
)
def test_retry_policy(code, attempt_no, expected):
    assert retry_delay_seconds(code, attempt_no) == expected


def test_next_attempt_only_for_retryable_failures():
    failed = attempt(P, StageStatus.FAILED, 1, AnomalyCode.PROVIDER_ERROR)
    following = next_attempt(failed)
    assert following.attempt == 2 and following.status is StageStatus.PENDING
    assert following.run_id == failed.run_id and following.stage is failed.stage
    assert next_attempt(attempt(T, StageStatus.FAILED, 1, AnomalyCode.PDF_NO_TEXT)) is None
    assert next_attempt(attempt(T, StageStatus.COMPLETED)) is None


def test_aggregate_pending_and_processing():
    assert aggregate_status([]) == "pending"
    assert aggregate_status([attempt(T, StageStatus.PENDING)]) == "pending"
    assert aggregate_status([attempt(T, StageStatus.PROCESSING)]) == "processing"
    # text extraction done, later stages not started yet -> still processing
    assert aggregate_status([attempt(T, StageStatus.COMPLETED)]) == "processing"


def test_aggregate_failed_wins_then_uncertain_then_completed():
    done = [attempt(T, StageStatus.COMPLETED), attempt(P, StageStatus.COMPLETED)]
    assert aggregate_status(done + [attempt(A, StageStatus.COMPLETED)]) == "completed"
    assert aggregate_status(done + [attempt(A, StageStatus.UNCERTAIN)]) == "uncertain"
    failed = attempt(A, StageStatus.FAILED, 1, AnomalyCode.PROVIDER_ERROR)
    assert aggregate_status([attempt(T, StageStatus.UNCERTAIN), failed]) == "failed"


def test_aggregate_uses_last_attempt_only():
    attempts = [
        attempt(T, StageStatus.COMPLETED),
        attempt(P, StageStatus.FAILED, 1, AnomalyCode.PROVIDER_ERROR),
        attempt(P, StageStatus.COMPLETED, 2),
        attempt(A, StageStatus.COMPLETED),
    ]
    assert aggregate_status(attempts) == "completed"


def test_embedding_failure_does_not_fail_the_assessment():
    attempts = [
        attempt(T, StageStatus.COMPLETED),
        attempt(P, StageStatus.COMPLETED),
        attempt(A, StageStatus.COMPLETED),
        attempt(E, StageStatus.FAILED, 3, AnomalyCode.EMBEDDING_FAILED),
    ]
    assert aggregate_status(attempts) == "completed"


def test_stale_processing_attempts_are_interrupted_after_ten_minutes():
    old = attempt(T, StageStatus.PROCESSING, started=NOW - timedelta(minutes=11))
    fresh = attempt(P, StageStatus.PROCESSING, started=NOW - timedelta(minutes=9))
    stale = find_stale([old, fresh], NOW)
    assert stale == [old]
    broken = interrupt(old, NOW)
    assert broken.status is StageStatus.FAILED
    assert broken.anomaly_code is AnomalyCode.PROCESSING_INTERRUPTED
    assert next_attempt(broken).attempt == 2  # reopened per the retry rules
