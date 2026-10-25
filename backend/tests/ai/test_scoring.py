from app.ai.anomalies import AnomalyCode
from app.ai.schemas import CriterionOutcome as O
from app.ai.schemas import CriterionResult, CriterionType
from app.ai.scoring import score_criteria


def crit(text, kind, outcome):
    return CriterionResult(criterion=text, type=kind, result=outcome, evidence_refs=[])


R, P = CriterionType.REQUIRED, CriterionType.PREFERRED


def test_all_met_scores_100():
    result = score_criteria([crit("a", R, O.MET), crit("b", P, O.MET)])
    assert result.fit_rating == 100
    assert not result.uncertain


def test_weighted_score_and_gaps():
    result = score_criteria(
        [crit("a", R, O.MET), crit("b", R, O.NOT_MET), crit("c", P, O.PARTIALLY_MET)]
    )
    # required avg 0.5, preferred avg 0.5 -> 100 * (0.7*0.5 + 0.3*0.5) = 50
    assert result.fit_rating == 50
    assert result.qualification_gaps == ["b", "c"]


def test_weight_moves_to_required_when_no_preferred_known():
    result = score_criteria([crit("a", R, O.MET), crit("b", P, O.UNKNOWN)])
    assert result.fit_rating == 100


def test_all_unknown_has_no_rating_and_is_uncertain():
    result = score_criteria([crit("a", R, O.UNKNOWN), crit("b", P, O.UNKNOWN)])
    assert result.fit_rating is None
    assert result.uncertain
    assert result.anomaly_code is AnomalyCode.LOW_CONFIDENCE


def test_half_of_required_unknown_is_uncertain():
    result = score_criteria([crit("a", R, O.MET), crit("b", R, O.UNKNOWN)])
    assert result.uncertain
    assert result.fit_rating == 100  # score still produced, flagged for the recruiter


def test_below_half_unknown_is_not_uncertain():
    result = score_criteria(
        [crit("a", R, O.MET), crit("b", R, O.MET), crit("c", R, O.UNKNOWN)]
    )
    assert not result.uncertain


def test_no_required_uses_all_criteria_for_threshold():
    result = score_criteria([crit("a", P, O.UNKNOWN), crit("b", P, O.MET)])
    assert result.uncertain
