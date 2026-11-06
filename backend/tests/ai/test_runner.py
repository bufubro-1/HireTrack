from datetime import UTC, datetime

from pydantic import BaseModel

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.runner import (
    ProviderError,
    ProviderTimeout,
    SchemaMismatch,
    StageResult,
    classify_exception,
    run_stage,
)

SECRET = "candidate@example.test synthetic resume text"
VERSIONS = {"model_version": "mock-1", "prompt_version": "p1", "schema_version": "s1"}


class FlakyCall:
    """Raises the given errors in order, then returns a result."""

    def __init__(self, errors, result=None):
        self.errors = list(errors)
        self.result = result or StageResult(StageStatus.COMPLETED, value="profile")
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return self.result


def run(call, **kwargs):
    sleeps = []
    outcome = run_stage(
        application_id="app-1",
        run_id="run-1",
        stage=StageName.PROFILE_EXTRACTION,
        call=call,
        ok_action="ai.profile.generated",
        fail_action="ai.profile.failed",
        versions=VERSIONS,
        sleep=sleeps.append,
        clock=lambda: datetime(2026, 11, 1, 12, 0, tzinfo=UTC),
        **kwargs,
    )
    return outcome, sleeps


def test_success_first_try_records_one_attempt_and_one_event():
    call = FlakyCall([])
    outcome, sleeps = run(call)
    assert outcome.value == "profile" and sleeps == []
    assert [a.attempt for a in outcome.attempts] == [1]
    assert outcome.final.status is StageStatus.COMPLETED
    assert [e["action"] for e in outcome.audit_events] == ["ai.profile.generated"]
    assert outcome.audit_events[0]["model_version"] == "mock-1"


def test_timeout_then_success_retries_with_backoff():
    call = FlakyCall([ProviderTimeout(SECRET)])
    outcome, sleeps = run(call)
    assert call.calls == 2 and sleeps == [2]
    assert [a.status for a in outcome.attempts] == [StageStatus.FAILED, StageStatus.COMPLETED]
    assert outcome.attempts[0].anomaly_code is AnomalyCode.PROVIDER_TIMEOUT
    assert [a.attempt for a in outcome.attempts] == [1, 2]
    assert [e["action"] for e in outcome.audit_events] == [
        "ai.profile.failed",
        "ai.profile.generated",
    ]


def test_provider_error_stops_after_two_retries():
    call = FlakyCall([ProviderError(SECRET)] * 5)
    outcome, sleeps = run(call)
    assert call.calls == 3 and sleeps == [2, 8]
    assert outcome.final.status is StageStatus.FAILED
    assert outcome.final.anomaly_code is AnomalyCode.PROVIDER_ERROR
    assert outcome.value is None


def test_schema_mismatch_retries_once_without_waiting():
    call = FlakyCall([SchemaMismatch(SECRET)] * 5)
    outcome, sleeps = run(call)
    assert call.calls == 2 and sleeps == []
    assert outcome.final.anomaly_code is AnomalyCode.SCHEMA_MISMATCH


def test_deterministic_pdf_failure_is_not_retried():
    call = FlakyCall(
        [], StageResult(StageStatus.FAILED, anomaly_code=AnomalyCode.PDF_NO_TEXT)
    )
    outcome, sleeps = run(call)
    assert call.calls == 1 and sleeps == []
    assert outcome.final.anomaly_code is AnomalyCode.PDF_NO_TEXT


def test_uncertain_result_is_kept_and_not_retried():
    call = FlakyCall(
        [],
        StageResult(
            StageStatus.UNCERTAIN, "partial", AnomalyCode.PDF_TEXT_TRUNCATED
        ),
    )
    outcome, _ = run(call)
    assert call.calls == 1
    assert outcome.final.status is StageStatus.UNCERTAIN
    assert outcome.audit_events[0]["action"] == "ai.profile.generated"
    assert outcome.audit_events[0]["anomaly_code"] == "PDF_TEXT_TRUNCATED"


def test_exception_text_never_reaches_attempts_or_audit():
    call = FlakyCall([ProviderError(SECRET)] * 3)
    outcome, _ = run(call)
    dump = repr(outcome.attempts) + repr(outcome.audit_events)
    assert "candidate@example.test" not in dump
    assert "synthetic resume text" not in dump


def test_pydantic_validation_error_maps_to_schema_mismatch():
    class Model(BaseModel):
        value: int

    try:
        Model(value="not-an-int")
    except Exception as exc:  # noqa: BLE001
        assert classify_exception(exc) is AnomalyCode.SCHEMA_MISMATCH
    assert classify_exception(TimeoutError()) is AnomalyCode.PROVIDER_TIMEOUT
    assert classify_exception(RuntimeError(SECRET)) is AnomalyCode.PROVIDER_ERROR


def test_masked_counts_and_reference_are_audited_as_counts_and_tokens():
    outcome, _ = run(
        FlakyCall([]),
        input_reference="resume_metadata/abc123",
        masked_counts={"email": 1, "phone": 2},
    )
    event = outcome.audit_events[0]
    assert event["masked_counts"] == {"email": 1, "phone": 2}
    assert event["input_reference"] == "resume_metadata/abc123"
