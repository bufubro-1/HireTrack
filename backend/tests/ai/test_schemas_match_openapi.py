from pathlib import Path
from typing import get_args

import pytest
import yaml
from jsonschema import ValidationError as SchemaValidationError
from pydantic import ValidationError

from app.ai.anomalies import AnomalyCode, StageName, StageStatus
from app.ai.schemas import CandidateProfile, CriterionResult
from app.semantic_matching import UnavailableReason
from tests.test_schema_validation import validate_payload

OPENAPI = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "api" / "openapi.yaml").read_text(encoding="utf-8")
)
SPEC = OPENAPI["components"]["schemas"]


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


_SAMPLE_EMBEDDING_SPACE = {
    "model": "gemini-embedding-001",
    "dimensions": 768,
    "normalization": "l2",
    "text_prep_version": "profile-job-v1",
    "index_version": "sem-v1",
}

_SAMPLE_MATCH_ITEM = {
    "application_id": "a" * 24,
    "run_id": "0" * 32,
    "assessment_id": "b" * 24,
    "similarity_score": 0.875,
    "published_at": "2026-11-26T12:00:00Z",
    "is_latest_run": True,
}


def _semantic_match_payload(**overrides):
    payload = {
        "job_id": "c" * 24,
        "advisory_only": True,
        "scoring_basis": "semantic_similarity_v1",
        "distinct_from_fit_rating": True,
        "state": "available",
        "unavailable_reason": None,
        "embedding_space": dict(_SAMPLE_EMBEDDING_SPACE),
        "matches": [dict(_SAMPLE_MATCH_ITEM)],
    }
    payload.update(overrides)
    return payload


def test_semantic_match_unavailable_reasons_match_openapi_enum():
    assert set(get_args(UnavailableReason)) == set(SPEC["SemanticMatchUnavailableReason"]["enum"])


def test_semantic_match_path_contract_in_openapi():
    operation = OPENAPI["paths"]["/requisitions/{requisition_id}/semantic-matches"]["get"]
    assert operation["security"] == [{"bearerAuth": []}]
    assert operation["tags"] == ["Assessments and audit"]
    assert {"200", "401", "403", "404", "422", "503"} <= set(operation["responses"])
    assert {"$ref": "#/components/parameters/RequisitionId"} in operation["parameters"]
    limit_param = next(p for p in operation["parameters"] if isinstance(p, dict) and p.get("name") == "limit")
    assert limit_param["in"] == "query"
    assert limit_param["schema"] == {"type": "integer", "minimum": 1, "maximum": 50, "default": 20}
    resp_200 = operation["responses"]["200"]
    assert set(resp_200) == {"description", "content"}
    assert resp_200["description"] == (
        "Advisory semantic matching result (available, empty, or explicit unavailable state)."
    )
    assert resp_200["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/SemanticMatchResponse"
    }
    resp_503 = operation["responses"]["503"]
    assert set(resp_503) == {"description", "content"}
    assert resp_503["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ErrorResponse"
    }


def test_semantic_match_response_accepts_available_empty_and_unavailable_states():
    validate_payload(_semantic_match_payload(), "SemanticMatchResponse")
    validate_payload(
        _semantic_match_payload(state="empty", matches=[]),
        "SemanticMatchResponse",
    )
    validate_payload(
        _semantic_match_payload(
            state="unavailable",
            unavailable_reason="index_unavailable",
            embedding_space=None,
            matches=[],
        ),
        "SemanticMatchResponse",
    )
    for reason in get_args(UnavailableReason):
        validate_payload(
            _semantic_match_payload(
                state="unavailable",
                unavailable_reason=reason,
                matches=[],
            ),
            "SemanticMatchResponse",
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"vector": [0.1] * 768},
        {"fit_rating": 82.5},
        {"raw_resume_text": "synthetic text"},
        {"advisory_only": False},
        {"distinct_from_fit_rating": False},
        {"scoring_basis": "score_v1"},
        {"state": "unknown_state"},
        {"unavailable_reason": "not_a_known_reason"},
        {"matches": [{**_SAMPLE_MATCH_ITEM, "vector": [0.1] * 768}]},
        {"matches": [{**_SAMPLE_MATCH_ITEM, "fit_rating": 80}]},
        {"embedding_space": {**_SAMPLE_EMBEDDING_SPACE, "model": "other-model"}},
        {"embedding_space": {**_SAMPLE_EMBEDDING_SPACE, "dimensions": 1536}},
        {"embedding_space": {**_SAMPLE_EMBEDDING_SPACE, "normalization": "none"}},
        {"embedding_space": {**_SAMPLE_EMBEDDING_SPACE, "text_prep_version": "v2"}},
    ],
)
def test_semantic_match_response_rejects_invalid_or_extra_fields(overrides):
    with pytest.raises(SchemaValidationError):
        validate_payload(_semantic_match_payload(**overrides), "SemanticMatchResponse")
