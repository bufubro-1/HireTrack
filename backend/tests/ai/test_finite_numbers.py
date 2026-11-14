"""PR #125 review: non-finite profile numbers must never reach persistence or a JSON response.

`1e400` overflows to infinity while parsing, so rejecting the JSON constants alone is not
enough; the shared schema has to refuse non-finite numbers. Synthetic data only.
"""

import json
import math
from datetime import UTC, datetime

import pytest
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.ai.anomalies import AnomalyCode
from app.ai.provider import MockProvider
from app.ai.schemas import CandidateProfile
from app.application_workflow import assessment_view
from tests.ai.test_persistence import application_document
from tests.ai.test_pipeline import profile, run

BASE = {"skills": ["python"], "experience": [], "education": [], "total_experience_years": 3}


@pytest.mark.parametrize("value", [math.inf, -math.inf, math.nan, 1e400, -1e400])
def test_the_profile_schema_rejects_non_finite_experience(value):
    with pytest.raises(ValueError):
        CandidateProfile.model_validate({**BASE, "total_experience_years": value})


@pytest.mark.parametrize("literal", ["1e400", "-1e400", "Infinity", "-Infinity", "NaN"])
def test_the_profile_schema_rejects_non_finite_json_literals(literal):
    raw = json.dumps(BASE).replace('"total_experience_years": 3', f'"total_experience_years": {literal}')
    with pytest.raises(ValueError):
        CandidateProfile.model_validate_json(raw)


@pytest.mark.parametrize("value", [0, 3, 3.5, 40])
def test_finite_experience_is_still_accepted(value):
    assert CandidateProfile.model_validate({**BASE, "total_experience_years": value}).total_experience_years == value


def test_a_provider_answer_with_infinite_experience_fails_as_a_schema_mismatch():
    class Overflow(MockProvider):
        calls = 0

        def extract_profile(self, masked_text):
            Overflow.calls += 1
            return {**BASE, "total_experience_years": float("inf")}

    result, sleeps = run(provider=Overflow())
    assert result.processing_status == "failed" and result.anomaly_code is AnomalyCode.SCHEMA_MISMATCH
    assert Overflow.calls == 2 and sleeps == []  # one retry, then terminal
    assert result.profile is None and result.criteria == []


def served(document):
    """What the API would send: the assessment view rendered through the JSON encoder."""
    view = assessment_view(application_document(), document)
    return view, json.loads(JSONResponse(content=jsonable_encoder(view)).body)


def test_a_valid_result_is_persisted_and_serialized():
    result, _ = run(provider=MockProvider(profile(["python", "fastapi"])))
    view, body = served(result.to_persistence())
    assert body["processing_status"] == "completed" and view["profile"]["total_experience_years"] == 3


def test_a_stored_document_with_infinite_experience_is_shown_as_invalid_not_crashed():
    result, _ = run(provider=MockProvider(profile(["python", "fastapi"])))
    document = result.to_persistence()
    document["profile"]["total_experience_years"] = math.inf  # e.g. written before this check
    view, body = served(document)  # must not raise "Out of range float values"
    assert body["processing_status"] == "failed" and body["anomaly_code"] == "SCHEMA_MISMATCH"
    assert "profile" not in body and "fit_rating" not in body
    assert datetime.now(UTC)  # the view is plain JSON
