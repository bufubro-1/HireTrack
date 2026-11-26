"""DEL-03-02-D01 (14 November record and 26 November addendum): one validated, immutable policy.

The initial MVP values are PM-accepted starting values, not measured guarantees; these tests
pin the object's shape and the sizing rule behind them, nothing about real runtime behavior.
"""

import dataclasses
import math

import pytest

from app.ai.processing import BACKOFF_SECONDS, MAX_TRANSIENT_RETRIES
from app.worker_policy import INITIAL_MVP_POLICY, PROVIDER_STAGES, WorkerPolicy

BASE = dict(lease_seconds=315, max_lease_seconds=1020, max_attempts=3, provider_timeout_seconds=90.0)


def test_the_initial_mvp_policy_matches_the_recorded_values():
    assert INITIAL_MVP_POLICY.lease_seconds == 315
    assert INITIAL_MVP_POLICY.max_lease_seconds == 1020
    assert INITIAL_MVP_POLICY.max_attempts == 3
    assert INITIAL_MVP_POLICY.provider_timeout_seconds == 90.0


def test_the_stage_call_budget_is_three_calls_plus_both_backoffs():
    assert INITIAL_MVP_POLICY.stage_call_budget_seconds == 3 * 90 + 2 + 8 == 280


def test_the_attempt_call_budget_covers_all_three_provider_stages():
    assert PROVIDER_STAGES == 3
    assert INITIAL_MVP_POLICY.attempt_call_budget_seconds == 3 * 280 == 840
    assert INITIAL_MVP_POLICY.max_lease_seconds - INITIAL_MVP_POLICY.attempt_call_budget_seconds == 180


def test_the_budget_follows_the_stage_retry_constants():
    expected = (MAX_TRANSIENT_RETRIES + 1) * 90.0 + sum(BACKOFF_SECONDS)
    assert INITIAL_MVP_POLICY.stage_call_budget_seconds == expected


def test_the_policy_is_immutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        INITIAL_MVP_POLICY.lease_seconds = 1


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("lease_seconds", 0), ("lease_seconds", -1), ("lease_seconds", True),
        ("lease_seconds", 315.0), ("lease_seconds", "315"), ("lease_seconds", None),
        ("max_lease_seconds", 314),  # shorter than one lease
        ("max_lease_seconds", True), ("max_lease_seconds", 1020.0),
        ("max_attempts", 0), ("max_attempts", -1), ("max_attempts", True),
        ("max_attempts", 2.5), ("max_attempts", "3"),
        ("provider_timeout_seconds", 0), ("provider_timeout_seconds", -1),
        ("provider_timeout_seconds", math.nan), ("provider_timeout_seconds", math.inf),
        ("provider_timeout_seconds", 120.01), ("provider_timeout_seconds", True),
        ("provider_timeout_seconds", "45"), ("provider_timeout_seconds", None),
    ],
)
def test_invalid_values_are_rejected(field, value):
    with pytest.raises(ValueError):
        WorkerPolicy(**{**BASE, field: value})


def test_the_lease_must_outlast_one_stage_worst_case_call_budget():
    WorkerPolicy(**{**BASE, "lease_seconds": 281})  # 280 s budget, one second of slack
    for lease in (280, 279, 60):
        with pytest.raises(ValueError):
            WorkerPolicy(**{**BASE, "lease_seconds": lease})


def test_a_shorter_provider_timeout_allows_a_shorter_lease():
    policy = WorkerPolicy(lease_seconds=26, max_lease_seconds=600, max_attempts=3, provider_timeout_seconds=5.0)
    assert policy.stage_call_budget_seconds == 25


def test_boundary_values_are_accepted():
    WorkerPolicy(lease_seconds=180, max_lease_seconds=180, max_attempts=1, provider_timeout_seconds=45.0)
    WorkerPolicy(lease_seconds=371, max_lease_seconds=600, max_attempts=3, provider_timeout_seconds=120.0)
    WorkerPolicy(lease_seconds=180, max_lease_seconds=600, max_attempts=3, provider_timeout_seconds=45)  # int is fine


def test_rejection_does_not_echo_the_value():
    secret = "synthetic-secret-in-a-value"
    with pytest.raises(ValueError) as caught:
        WorkerPolicy(**{**BASE, "max_attempts": secret})
    assert secret not in str(caught.value)
