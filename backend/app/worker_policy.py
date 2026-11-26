"""The durable worker's runtime policy as one validated, immutable object (DEL-03-02-D01).

The initial MVP values started from the PM-accepted record on 14 November 2026 and were updated
by the dated 26 November 2026 addendum in docs/decisions.md (DEL-03-02-D01 / #99). They are not
measured performance guarantees, and the operational confirmation (clock source and skew,
runtime configuration) still belongs to #75 before WORKER_ENABLED=true. This module only makes
the values explicit and checks that they are consistent with each other; it does not enforce any
runtime limit by itself: renewal stops at ``max_lease_seconds``, a lease that is not renewed
expires, and a publication after expiry is refused, but running work is not cancelled.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from app.ai.processing import BACKOFF_SECONDS, MAX_TRANSIENT_RETRIES

# Same ceiling as the provider adapter accepts for a single call.
MAX_PROVIDER_TIMEOUT_SECONDS = 120.0
# Profile extraction, criterion assessment, and optional embedding.
PROVIDER_STAGES = 3


@dataclass(frozen=True)
class WorkerPolicy:
    lease_seconds: int  # renewable claim; renewal never revives an expired lease
    max_lease_seconds: int  # ceiling from the start of one worker attempt, across all stages
    max_attempts: int  # total worker attempts per logical run (claims, not stage retries)
    provider_timeout_seconds: float  # bound for each provider call

    def __post_init__(self) -> None:
        for name in ("lease_seconds", "max_lease_seconds", "max_attempts"):
            value = getattr(self, name)
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        timeout = self.provider_timeout_seconds
        if (
            isinstance(timeout, bool)
            or not isinstance(timeout, int | float)
            or not math.isfinite(timeout)
            or not 0 < timeout <= MAX_PROVIDER_TIMEOUT_SECONDS
        ):
            raise ValueError(
                f"provider_timeout_seconds must be a finite number in (0, {MAX_PROVIDER_TIMEOUT_SECONDS:g}]"
            )
        if self.max_lease_seconds < self.lease_seconds:
            raise ValueError("max_lease_seconds must be at least lease_seconds")
        if self.lease_seconds <= self.stage_call_budget_seconds:
            raise ValueError(
                "lease_seconds must exceed the worst-case provider call and backoff budget of one stage"
            )

    @property
    def stage_call_budget_seconds(self) -> float:
        """Worst case for one provider stage: every attempt times out, with both backoff waits.

        Renewal happens between stages, not inside one, so a lease shorter than this can expire
        while a single stage is still retrying.
        """

        return (MAX_TRANSIENT_RETRIES + 1) * float(self.provider_timeout_seconds) + sum(BACKOFF_SECONDS)

    @property
    def attempt_call_budget_seconds(self) -> float:
        """Worst-case provider call and backoff budget across all provider stages of one attempt."""

        return PROVIDER_STAGES * self.stage_call_budget_seconds


# 3 x 90 s + 2 s + 8 s = 280 s per provider stage, inside a 315 s lease (35 s per-stage slack).
# Across 3 provider stages (profile, assessment, optional embedding): 3 x 280 s = 840 s inside a
# 1050 s ceiling (210 s cumulative slack > 12 x 15 s = 180 s for extraction, renewals, assessment
# insert, optional ai_embeddings insert, and fenced update). Updated from 45 s / 180 s / 600 s to
# 90 s / 315 s / 1020 s after live Gemini smoke runs #1, #2, and #4 (#99), and increased by +30 s
# (1020 -> 1050 s) to accommodate the 12th required DB operation (ai_embeddings.insert_one) per the
# dated 26 November 2026 Phase B addendum in docs/decisions.md.
INITIAL_MVP_POLICY = WorkerPolicy(
    lease_seconds=315, max_lease_seconds=1050, max_attempts=3, provider_timeout_seconds=90.0
)
