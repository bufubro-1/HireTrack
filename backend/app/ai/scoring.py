"""Code-computed fit rating (score_v1) and the uncertainty rule (W2-D07b, W2-D07c)."""

from __future__ import annotations

from dataclasses import dataclass

from app.ai.anomalies import AnomalyCode
from app.ai.schemas import CriterionOutcome, CriterionResult, CriterionType

RATING_BASIS = "score_v1"
REQUIRED_WEIGHT = 0.7
PREFERRED_WEIGHT = 0.3
UNCERTAIN_UNKNOWN_SHARE = 0.5

_POINTS = {
    CriterionOutcome.MET: 1.0,
    CriterionOutcome.PARTIALLY_MET: 0.5,
    CriterionOutcome.NOT_MET: 0.0,
}


@dataclass(frozen=True)
class ScoreResult:
    fit_rating: int | None
    qualification_gaps: list[str]
    uncertain: bool
    anomaly_code: AnomalyCode | None


def _average(criteria: list[CriterionResult]) -> float | None:
    known = [_POINTS[c.result] for c in criteria if c.result in _POINTS]
    return sum(known) / len(known) if known else None


def score_criteria(criteria: list[CriterionResult]) -> ScoreResult:
    required = [c for c in criteria if c.type is CriterionType.REQUIRED]
    preferred = [c for c in criteria if c.type is CriterionType.PREFERRED]
    required_avg = _average(required)
    preferred_avg = _average(preferred)

    if required_avg is not None and preferred_avg is not None:
        score = REQUIRED_WEIGHT * required_avg + PREFERRED_WEIGHT * preferred_avg
    elif required_avg is not None:
        score = required_avg
    elif preferred_avg is not None:
        score = preferred_avg
    else:
        score = None

    gaps = [
        c.criterion
        for c in criteria
        if c.result in (CriterionOutcome.NOT_MET, CriterionOutcome.PARTIALLY_MET)
    ][:30]

    scope = required or criteria
    unknown = sum(1 for c in scope if c.result is CriterionOutcome.UNKNOWN)
    uncertain = bool(scope) and unknown / len(scope) >= UNCERTAIN_UNKNOWN_SHARE

    return ScoreResult(
        fit_rating=None if score is None else round(100 * score),
        qualification_gaps=gaps,
        uncertain=uncertain,
        anomaly_code=AnomalyCode.LOW_CONFIDENCE if uncertain else None,
    )
