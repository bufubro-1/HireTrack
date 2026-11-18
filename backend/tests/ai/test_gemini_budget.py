"""AI-DELIVERY-01 section 2: the request budget around the provider transport.

Offline only: scripted transports and no network. The accepted smoke-test envelope is at most 12
requests in total, counting model discovery, processing and every retry, with a stop on the first
429 and no automatic switch to paid usage or another model.
"""

import json
import sys
import threading
import time

import pytest

from app.ai.anomalies import AnomalyCode
from app.ai.gemini import GeminiProvider, ProviderRateLimited, TransportResponse
from app.ai.gemini_budget import MAX_REQUESTS, BudgetExhausted, RequestBudget, RequestRecord
from app.ai.pipeline import run_assessment_pipeline
from app.ai.runner import ProviderError, ProviderTimeout
from tests.ai.synthetic_pdf import LONG_EN, make_pdf

PATH = "/v1beta/models/synthetic-model:generateContent"
PROFILE = {"skills": ["python"], "experience": [], "education": [], "total_experience_years": 2}
CRITERIA = {
    "criteria": [
        {"criterion": "Python experience", "type": "required", "result": "met", "evidence_refs": ["skills[0]"]}
    ]
}


def generated(payload):
    text = json.dumps(payload)
    return TransportResponse(200, {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}]})


def embedded(values):
    return TransportResponse(200, {"embedding": {"values": values}})


class Inner:
    """A scripted transport: returns the items in order (the last repeats); an Exception is raised."""

    def __init__(self, *items, delay=0.0):
        self.items, self.calls, self.delay = list(items), [], delay
        self.lock = threading.Lock()

    def _next(self, method, path, body, timeout):
        with self.lock:
            self.calls.append((method, path, body, timeout))
            item = self.items.pop(0) if len(self.items) > 1 else self.items[0]
        if self.delay:
            time.sleep(self.delay)
        if isinstance(item, Exception):
            raise item
        return item

    def post_json(self, path, body, *, timeout):
        return self._next("POST", path, body, timeout)

    def get_json(self, path, *, timeout):
        return self._next("GET", path, None, timeout)


OK = TransportResponse(200, {"ok": True})


# --- construction --------------------------------------------------------------------


def test_the_default_is_the_accepted_envelope_of_twelve():
    assert MAX_REQUESTS == 12
    budget = RequestBudget(Inner(OK))
    assert budget.limit == 12 and budget.used == 0 and budget.remaining == 12 and budget.refused == 0
    assert budget.stopped_reason is None and budget.ledger() == ()


@pytest.mark.parametrize("limit", [1, 5, 12])
def test_a_smaller_limit_is_allowed(limit):
    assert RequestBudget(Inner(OK), limit=limit).limit == limit


@pytest.mark.parametrize("limit", [0, -1, 13, 100, True, 1.5, "12", None])
def test_a_limit_outside_the_envelope_is_refused(limit):
    with pytest.raises(ValueError):
        RequestBudget(Inner(OK), limit=limit)


def test_a_budget_cannot_be_refilled():
    budget = RequestBudget(Inner(OK))
    assert not any(hasattr(budget, name) for name in ("reset", "refill", "set_limit", "extend"))


# --- counting and refusing -------------------------------------------------------------


def test_exactly_the_limit_reaches_the_inner_transport():
    inner = Inner(OK)
    budget = RequestBudget(inner)
    for _ in range(12):
        assert budget.post_json(PATH, {}, timeout=5) == OK
    assert budget.used == 12 and budget.remaining == 0 and budget.stopped_reason == "exhausted"
    for _ in range(3):
        with pytest.raises(BudgetExhausted):
            budget.post_json(PATH, {}, timeout=5)
    assert len(inner.calls) == 12  # the refused ones never touched the transport
    assert budget.used == 12 and budget.refused == 3


def test_a_refusal_is_a_bare_provider_error():
    budget = RequestBudget(Inner(OK), limit=1)
    budget.post_json(PATH, {}, timeout=5)
    with pytest.raises(BudgetExhausted) as caught:
        budget.post_json(PATH, {}, timeout=5)
    assert isinstance(caught.value, ProviderError) and caught.value.args == () and caught.value.__cause__ is None


def test_failed_requests_are_counted_when_they_are_sent():
    inner = Inner(ProviderTimeout(), RuntimeError("SECRET"), TransportResponse(500, None), OK)
    budget = RequestBudget(inner)
    with pytest.raises(ProviderTimeout):
        budget.post_json(PATH, {}, timeout=5)
    with pytest.raises(RuntimeError):
        budget.post_json(PATH, {}, timeout=5)
    assert budget.post_json(PATH, {}, timeout=5).status == 500
    assert budget.post_json(PATH, {}, timeout=5) == OK
    assert budget.used == 4 and len(inner.calls) == 4  # a timeout, an error and a 500 each used one request


def test_exceptions_and_the_timeout_pass_through_unchanged():
    raised = ProviderTimeout()
    inner = Inner(raised)
    with pytest.raises(ProviderTimeout) as caught:
        RequestBudget(inner).post_json(PATH, {"a": 1}, timeout=12.5)
    assert caught.value is raised
    assert inner.calls == [("POST", PATH, {"a": 1}, 12.5)]


def test_get_json_uses_the_same_budget():
    inner = Inner(OK)
    budget = RequestBudget(inner, limit=2)
    budget.get_json("/v1beta/models/synthetic-model", timeout=5)
    budget.post_json(PATH, {}, timeout=5)
    with pytest.raises(BudgetExhausted):
        budget.get_json("/v1beta/models/synthetic-model", timeout=5)
    assert [c[0] for c in inner.calls] == ["GET", "POST"]


# --- stop on the first 429 ----------------------------------------------------------------


def test_the_first_429_stops_everything_even_with_budget_left():
    inner = Inner(TransportResponse(429, {"error": "quota"}), OK)
    budget = RequestBudget(inner)
    assert budget.post_json(PATH, {}, timeout=5).status == 429  # the answer still reaches the adapter
    assert budget.used == 1 and budget.remaining == 11 and budget.stopped_reason == "rate_limited"
    for _ in range(4):
        with pytest.raises(BudgetExhausted):
            budget.post_json(PATH, {}, timeout=5)
    assert len(inner.calls) == 1 and budget.refused == 4


def test_a_rate_limit_raised_by_the_transport_stops_it_too():
    inner = Inner(ProviderRateLimited(), OK)
    budget = RequestBudget(inner)
    with pytest.raises(ProviderRateLimited):
        budget.post_json(PATH, {}, timeout=5)
    assert budget.stopped_reason == "rate_limited"
    with pytest.raises(BudgetExhausted):
        budget.post_json(PATH, {}, timeout=5)
    assert len(inner.calls) == 1


def test_a_429_from_a_discovery_request_stops_it_as_well():
    inner = Inner(TransportResponse(429, None), OK)
    budget = RequestBudget(inner)
    budget.get_json("/v1beta/models/synthetic-model", timeout=5)
    with pytest.raises(BudgetExhausted):
        budget.post_json(PATH, {}, timeout=5)
    assert len(inner.calls) == 1


@pytest.mark.parametrize("status", [400, 401, 403, 404, 408, 500, 503, 504])
def test_other_statuses_do_not_stop_the_run(status):
    inner = Inner(TransportResponse(status, None), OK)
    budget = RequestBudget(inner)
    budget.post_json(PATH, {}, timeout=5)
    assert budget.stopped_reason is None
    assert budget.post_json(PATH, {}, timeout=5) == OK


def test_the_run_can_be_stopped_by_hand_and_the_reason_is_kept():
    budget = RequestBudget(Inner(OK))
    budget.post_json(PATH, {}, timeout=5)
    budget.stop("operator_cancelled")
    assert budget.stopped_reason == "operator_cancelled"
    with pytest.raises(BudgetExhausted):
        budget.post_json(PATH, {}, timeout=5)


@pytest.mark.parametrize("reason", ["", "has space", "new\nline", "x" * 61, None, 5])
def test_a_stop_reason_must_be_a_short_token(reason):
    with pytest.raises(ValueError):
        RequestBudget(Inner(OK)).stop(reason)


def test_the_first_stop_reason_is_kept():
    budget = RequestBudget(Inner(TransportResponse(429, None)))
    budget.stop("first_reason")
    budget.stop("second_reason")
    with pytest.raises(BudgetExhausted):
        budget.post_json(PATH, {}, timeout=5)
    assert budget.stopped_reason == "first_reason"


def test_a_manual_stop_after_a_429_does_not_replace_the_rate_limit_reason():
    budget = RequestBudget(Inner(TransportResponse(429, None)))
    budget.post_json(PATH, {}, timeout=5)
    budget.stop("operator_cancelled")
    assert budget.stopped_reason == "rate_limited"
    assert budget.summary()["stopped_reason"] == "rate_limited"


# --- what is recorded: metadata only ------------------------------------------------------


def test_an_unexpected_error_is_recorded_without_its_message():
    budget = RequestBudget(Inner(RuntimeError("SECRET key AIza-synthetic and body text")))
    with pytest.raises(RuntimeError):
        budget.post_json(PATH, {}, timeout=5)
    record = budget.ledger()[0]
    assert record.outcome == "error"
    assert "SECRET" not in repr(budget.ledger()) + repr(budget.summary())


def test_the_ledger_describes_each_request_without_any_content():
    secret_body = {"contents": [{"parts": [{"text": "Synthetic resume sentence"}]}]}
    inner = Inner(
        OK,
        TransportResponse(200, {"candidates": "SECRET answer text"}),
        ProviderTimeout("SECRET message"),
    )
    budget = RequestBudget(inner)
    budget.get_json("/v1beta/models/synthetic-model", timeout=5)
    budget.post_json("/v1beta/models/synthetic-model:generateContent", secret_body, timeout=5)
    with pytest.raises(ProviderTimeout):
        budget.post_json("/v1beta/models/embed-model:embedContent", secret_body, timeout=5)
    ledger = budget.ledger()
    assert [(r.index, r.method, r.operation, r.model, r.outcome) for r in ledger] == [
        (1, "GET", "model_get", "synthetic-model", "status:200"),
        (2, "POST", "generate", "synthetic-model", "status:200"),
        (3, "POST", "embed", "embed-model", "timeout"),
    ]
    assert all(isinstance(r, RequestRecord) and r.seconds >= 0 for r in ledger)
    dump = repr(ledger) + repr(budget.summary())
    for text in ("Synthetic resume sentence", "SECRET", "candidates"):
        assert text not in dump
    assert set(vars(ledger[0])) == {"index", "method", "operation", "model", "outcome", "seconds"}


@pytest.mark.parametrize(
    ("method", "path", "operation", "model"),
    [
        ("POST", "/v1beta/models/m1:generateContent", "generate", "m1"),
        ("POST", "/v1beta/models/m1:embedContent", "embed", "m1"),
        ("GET", "/v1beta/models/m1", "model_get", "m1"),
        ("GET", "/v1beta/models", "model_list", None),
        ("POST", "/v1beta/models/m1:somethingElse", "other", "m1"),
    ],
)
def test_requests_are_classified_by_operation(method, path, operation, model):
    budget = RequestBudget(Inner(OK))
    (budget.post_json(path, {}, timeout=5) if method == "POST" else budget.get_json(path, timeout=5))
    record = budget.ledger()[0]
    assert (record.operation, record.model) == (operation, model)


def test_the_ledger_cannot_be_edited_from_outside():
    budget = RequestBudget(Inner(OK))
    budget.post_json(PATH, {}, timeout=5)
    snapshot = budget.ledger()
    assert isinstance(snapshot, tuple)
    with pytest.raises(AttributeError):
        snapshot[0].outcome = "tampered"
    budget.post_json(PATH, {}, timeout=5)
    assert len(snapshot) == 1 and len(budget.ledger()) == 2


def test_the_summary_counts_by_operation_and_outcome():
    inner = Inner(OK, TransportResponse(500, None), ProviderTimeout(), embedded([0.1]))
    budget = RequestBudget(inner, limit=5)
    budget.get_json("/v1beta/models/m1", timeout=5)
    budget.post_json("/v1beta/models/m1:generateContent", {}, timeout=5)
    with pytest.raises(ProviderTimeout):
        budget.post_json("/v1beta/models/m1:generateContent", {}, timeout=5)
    budget.post_json("/v1beta/models/e1:embedContent", {}, timeout=5)
    summary = budget.summary()
    assert summary["limit"] == 5 and summary["used"] == 4 and summary["remaining"] == 1
    assert summary["refused"] == 0 and summary["stopped_reason"] is None
    assert summary["by_operation"] == {"model_get": 1, "generate": 2, "embed": 1}
    assert summary["by_outcome"] == {"status:200": 2, "status:500": 1, "timeout": 1}
    assert isinstance(summary["total_seconds"], float) and summary["total_seconds"] >= 0


# --- concurrency -----------------------------------------------------------------------------


def test_racing_threads_never_get_more_than_the_limit_through():
    inner = Inner(OK, delay=0.005)
    budget = RequestBudget(inner)
    barrier = threading.Barrier(60)
    outcomes = []

    def go():
        barrier.wait(timeout=10)
        try:
            budget.post_json(PATH, {}, timeout=5)
            outcomes.append("sent")
        except BudgetExhausted:
            outcomes.append("refused")

    threads = [threading.Thread(target=go) for _ in range(60)]
    previous = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)  # switch threads constantly, so a check-then-increment without a lock would race
    try:
        [t.start() for t in threads]
        [t.join(timeout=30) for t in threads]
    finally:
        sys.setswitchinterval(previous)
    assert outcomes.count("sent") == 12 and outcomes.count("refused") == 48
    assert len(inner.calls) == 12 and budget.used == 12 and budget.refused == 48
    assert sorted(r.index for r in budget.ledger()) == list(range(1, 13))


class LockDisciplineBudget(RequestBudget):
    """Fails the moment the counters or the stop reason change while the lock is not held."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        object.__setattr__(self, "_ready", True)

    def __setattr__(self, name, value):
        if name in {"_started", "_refused", "_stopped"} and getattr(self, "_ready", False):
            assert self._lock.locked(), f"{name} changed without holding the lock"
        super().__setattr__(name, value)


def test_the_state_only_changes_while_the_lock_is_held():
    # The race is too narrow to hit reliably under the GIL, so the locking rule is checked directly.
    budget = LockDisciplineBudget(Inner(OK, TransportResponse(429, None)), limit=3)
    budget.get_json("/v1beta/models/m1", timeout=5)
    budget.post_json(PATH, {}, timeout=5)  # a 429: stops the run
    for _ in range(2):
        with pytest.raises(BudgetExhausted):
            budget.post_json(PATH, {}, timeout=5)  # refusals
    budget.stop("late_manual_stop")
    assert budget.used == 2 and budget.refused == 2


def test_the_lock_is_a_real_lock():
    assert type(RequestBudget(Inner(OK))._lock) is type(threading.Lock())


# --- through the adapter and the pipeline ----------------------------------------------------


def run_pipeline(provider, sleeps, **kwargs):
    return run_assessment_pipeline(
        application_id="6720a0e2c9e77b0012ab3411", run_id="run-1", pdf_bytes=make_pdf([LONG_EN]),
        required=["Python experience"], preferred=[], provider=provider, sleep=sleeps.append, **kwargs,
    )


def gemini_over(budget):
    return GeminiProvider(model_id="m1", embedding_model_id="e1", transport=budget)


def test_a_clean_run_uses_one_request_per_stage_call():
    inner = Inner(generated(PROFILE), generated(CRITERIA), embedded([0.1, 0.2]))
    budget = RequestBudget(inner)
    gemini = gemini_over(budget)
    result = run_pipeline(gemini, [], embedder=gemini.embed)
    assert result.processing_status == "completed" and result.embedding == [0.1, 0.2]
    assert budget.used == 3 and budget.stopped_reason is None
    assert [r.operation for r in budget.ledger()] == ["generate", "generate", "embed"]


def test_a_429_ends_the_run_without_stage_retries_adding_requests():
    inner = Inner(TransportResponse(429, {"error": "quota"}))
    budget = RequestBudget(inner)
    sleeps = []
    result = run_pipeline(gemini_over(budget), sleeps)
    assert result.processing_status == "failed" and result.anomaly_code is AnomalyCode.PROVIDER_ERROR
    assert result.fit_rating is None
    assert len(inner.calls) == 1  # the stage tried three times, only the first reached the network
    assert budget.used == 1 and budget.refused == 2 and budget.stopped_reason == "rate_limited"
    assert sleeps == [2, 8]


def test_repeated_failures_across_runs_are_capped_at_twelve_requests():
    inner = Inner(TransportResponse(500, None))
    budget = RequestBudget(inner)
    gemini = gemini_over(budget)
    for _ in range(5):  # each failing stage would make three attempts: 15 in all
        assert run_pipeline(gemini, []).processing_status == "failed"
    assert len(inner.calls) == 12 and budget.used == 12 and budget.refused == 3
    assert budget.stopped_reason == "exhausted"


def test_a_refusal_after_the_budget_is_spent_never_produces_a_result():
    inner = Inner(generated(PROFILE), generated(CRITERIA))
    budget = RequestBudget(inner, limit=1)
    result = run_pipeline(gemini_over(budget), [])
    assert result.processing_status == "failed" and result.fit_rating is None and result.criteria == []
    assert len(inner.calls) == 1
