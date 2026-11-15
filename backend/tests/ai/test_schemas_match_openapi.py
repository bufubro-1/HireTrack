from pathlib import Path

import pytest
import yaml
from jsonschema import ValidationError as SchemaValidationError
from pydantic import ValidationError

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.schemas import CandidateProfile, CriterionResult
from tests.test_schema_validation import validate_payload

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


@pytest.mark.parametrize("implementation", ["pydantic", "openapi"])
@pytest.mark.parametrize(
    "reference,accepted",
    [
        ("skills[0]", True),
        ("skills[12]", True),
        ("experience[0]", True),
        ("experience[12]", True),
        ("education[0]", True),
        ("education[12]", True),
        ("", False),
        ("skills0", False),
        ("skill[0]", False),
        ("Skills[0]", False),
        ("[0]", False),
        ("skills[]", False),
        ("skills[-1]", False),
        ("skills[1.5]", False),
        ("skills[abc]", False),
        ("skills[0][1]", False),
        (" skills[0]", False),
        ("skills[0] ", False),
        ("skills[0]suffix", False),
        ("skills[0]\n", False),
        ("skills[0]\r", False),
        ("skills[0]\r\n", False),
    ],
)
def test_evidence_reference_format_matches_contract(implementation, reference, accepted):
    payload = {
        "criterion": "Synthetic requirement",
        "type": "required",
        "result": "met",
        "evidence_refs": [reference],
    }
    if implementation == "pydantic":
        def validate():
            return CriterionResult.model_validate(payload)
        error = ValidationError
    else:
        def validate():
            return validate_payload(payload, "CriterionResult")
        error = SchemaValidationError

    if accepted:
        validate()
    else:
        with pytest.raises(error):
            validate()
