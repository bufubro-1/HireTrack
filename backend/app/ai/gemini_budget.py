"""Request budget for the bounded live smoke test (AI-DELIVERY-01 section 2).

The accepted envelope is at most 12 API requests in total, counting model discovery, processing
and every retry, with a stop on the first 429 and no automatic switch to paid usage or another
model. This wrapper sits around a transport and enforces exactly that, so the limit does not
depend on how many times a stage retries:

- every request counts when it is sent, whether it succeeds, fails or times out;
- once the budget is spent, or the run was stopped, a call is refused with ``BudgetExhausted``
  without touching the network (a refusal is counted separately and is not a request);
- the first 429, returned or raised, stops the whole run even with budget left, and a later
  stage retry is refused like any other call;
- a stop is never overwritten and the budget cannot be refilled or its limit raised;
- what is kept is metadata only: the operation, the model id, the outcome and the duration of
  each request. No path parameters beyond the model id, no bodies, headers, answers, keys or
  exception messages.

The limit is a hard ceiling of 12 on purpose: a broader check needs a new decision and a code
change, not a constructor argument.
"""

from __future__ import annotations

import re
import threading
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.ai.gemini import ProviderRateLimited, TransportResponse
from app.ai.runner import ProviderError, ProviderTimeout

MAX_REQUESTS = 12

_MODEL_PATH = re.compile(r"/v1beta/models/([A-Za-z0-9_.-]{1,120})(?::([A-Za-z]{1,40}))?")
_REASON = re.compile(r"[A-Za-z0-9_.:-]{1,60}")


class BudgetExhausted(ProviderError):
    """No request was sent: the budget is spent or the run was stopped."""


@dataclass(frozen=True)
class RequestRecord:
    index: int
    method: str
    operation: str  # generate, embed, model_get, model_list or other
    model: str | None
    outcome: str  # status:<code>, timeout, rate_limited, error or aborted
    seconds: float


def _describe(path: str) -> tuple[str, str | None]:
    if path == "/v1beta/models":
        return "model_list", None
    match = _MODEL_PATH.fullmatch(path)
    if match is None:
        return "other", None
    model, action = match.groups()
    if action is None:
        return "model_get", model
    return {"generateContent": "generate", "embedContent": "embed"}.get(action, "other"), model


class RequestBudget:
    """Wraps a transport that has ``post_json`` (and optionally ``get_json``)."""

    def __init__(self, inner: Any, *, limit: int = MAX_REQUESTS) -> None:
        if type(limit) is not int or not 1 <= limit <= MAX_REQUESTS:
            raise ValueError("limit must be an integer from 1 to 12")
        self._inner = inner
        self._limit = limit
        self._lock = threading.Lock()
        self._started = 0
        self._refused = 0
        self._stopped: str | None = None
        self._records: list[RequestRecord] = []

    # --- the transport calls ------------------------------------------------------------

    def post_json(self, path: str, body: dict[str, Any], *, timeout: float) -> TransportResponse:
        return self._send("POST", path, lambda: self._inner.post_json(path, body, timeout=timeout))

    def get_json(self, path: str, *, timeout: float) -> TransportResponse:
        return self._send("GET", path, lambda: self._inner.get_json(path, timeout=timeout))

    # --- state ----------------------------------------------------------------------------

    @property
    def limit(self) -> int:
        return self._limit

    @property
    def used(self) -> int:
        return self._started

    @property
    def remaining(self) -> int:
        return self._limit - self._started

    @property
    def refused(self) -> int:
        return self._refused

    @property
    def stopped_reason(self) -> str | None:
        if self._stopped is not None:
            return self._stopped
        return "exhausted" if self._started >= self._limit else None

    def stop(self, reason: str) -> None:
        """Stop the run by hand; the first stop reason is kept."""

        if not isinstance(reason, str) or _REASON.fullmatch(reason) is None:
            raise ValueError("reason must be a short token")
        self._stop_once(reason)

    def ledger(self) -> tuple[RequestRecord, ...]:
        with self._lock:
            return tuple(sorted(self._records, key=lambda record: record.index))

    def summary(self) -> dict[str, Any]:
        records = self.ledger()
        return {
            "limit": self._limit,
            "used": self._started,
            "remaining": self.remaining,
            "refused": self._refused,
            "stopped_reason": self.stopped_reason,
            "by_operation": dict(Counter(record.operation for record in records)),
            "by_outcome": dict(Counter(record.outcome for record in records)),
            "total_seconds": round(sum(record.seconds for record in records), 3),
        }

    # --- internals ----------------------------------------------------------------------------

    def _stop_once(self, reason: str) -> None:
        with self._lock:
            if self._stopped is None:
                self._stopped = reason

    def _send(self, method: str, path: str, call: Callable[[], TransportResponse]) -> TransportResponse:
        operation, model = _describe(path)
        with self._lock:
            if self._stopped is not None or self._started >= self._limit:
                self._refused += 1
                raise BudgetExhausted() from None
            self._started += 1
            index = self._started
        began = time.monotonic()
        outcome = "aborted"
        try:
            response = call()
            outcome = f"status:{response.status}"
            if response.status == 429:
                self._stop_once("rate_limited")
            return response
        except ProviderRateLimited:
            outcome = "rate_limited"
            self._stop_once("rate_limited")
            raise
        except ProviderTimeout:
            outcome = "timeout"
            raise
        except Exception:
            outcome = "error"
            raise
        finally:
            record = RequestRecord(index, method, operation, model, outcome, round(time.monotonic() - began, 3))
            with self._lock:
                self._records.append(record)
