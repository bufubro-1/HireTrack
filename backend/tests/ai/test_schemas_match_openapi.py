from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.schemas import CandidateProfile, CriterionResult

SPEC = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "api" / "openapi.yaml").read_text(encoding="utf-8")
)["components"]["schemas"]


def test_anomaly_codes_match_openapi_enum():
    assert {c.value for c in AnomalyCode} == set(SPEC["AiAnomalyCode"]["enum"])


def test_stage_enums_match_openapi():
    assert {s.value for s in StageName} == set(SPEC["AiStageName"]["enum"])
    assert {s.value for s in StageStatus} == set(SPEC["AiStageStatus"]["enum"])


def test_profile_fields_match_openapi():
    assert set(CandidateProfile.model_fields) == set(SPEC["CandidateProfile"]["properties"])
    assert set(CriterionResult.model_fields) == set(SPEC["CriterionResult"]["properties"])


@pytest.mark.parametrize("forbidden", ["name", "email", "phone", "employer", "graduation_year"])
def test_profile_rejects_personal_fields(forbidden):
    data = {"skills": [], "experience": [], "education": [], "total_experience_years": 0}
    data[forbidden] = "x"
    with pytest.raises(ValidationError):
        CandidateProfile(**data)


def test_experience_years_are_validated():
    data = {
        "skills": [],
        "experience": [{"title": "dev", "start_year": 2022, "end_year": 2020, "skills_used": []}],
        "education": [],
        "total_experience_years": 0,
    }
    with pytest.raises(ValidationError):
        CandidateProfile(**data)
