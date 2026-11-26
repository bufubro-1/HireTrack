"""An experience entry may have no start year (the resume does not state one); a stated year is still checked.

Found by the second live smoke run (#99): the model answered ``null`` for ``start_year`` when the resume has no
dates, and the old required integer rejected every answer.
"""

from datetime import date

import pytest
from jsonschema import ValidationError as SchemaValidationError
from pydantic import ValidationError

from app.ai.gemini_prompts import PROFILE_SYSTEM_INSTRUCTION, _profile_lines
from app.ai.schemas import CandidateProfile
from tests.test_schema_validation import validate_payload


def _profile(**experience):
    entry = {"title": "dev", "skills_used": [], **experience}
    return {"skills": [], "experience": [entry], "education": [], "total_experience_years": 0}


def _validate(implementation, payload):
    if implementation == "pydantic":
        return CandidateProfile.model_validate(payload), ValidationError
    return validate_payload(payload, "CandidateProfile"), SchemaValidationError


@pytest.mark.parametrize("implementation", ["pydantic", "openapi"])
@pytest.mark.parametrize(
    "years,accepted",
    [
        ({"start_year": None}, True),
        ({}, True),  # the key may be left out
        ({"start_year": None, "end_year": None}, True),
        ({"start_year": None, "end_year": 2024}, True),  # nothing to compare with
        ({"start_year": 2020, "end_year": None}, True),
        ({"start_year": 2020, "end_year": 2020}, True),
        ({"start_year": 1969}, False),
        ({"start_year": 2020.5}, False),
        ({"start_year": True}, False),
        ({"start_year": 2020, "end_year": 1969}, False),
    ],
)
def test_start_year_is_optional_but_a_stated_year_is_checked(implementation, years, accepted):
    payload = _profile(**years)
    if accepted:
        _validate(implementation, payload)
    else:
        error = ValidationError if implementation == "pydantic" else SchemaValidationError
        with pytest.raises(error):
            _validate(implementation, payload)


def test_end_before_start_is_still_rejected_by_the_application():
    # The OpenAPI schema cannot compare two fields; only the application rule does.
    with pytest.raises(ValidationError, match="at least start_year"):
        CandidateProfile.model_validate(_profile(start_year=2022, end_year=2020))


def test_a_start_year_text_is_rejected_by_the_contract():
    with pytest.raises(SchemaValidationError):
        validate_payload(_profile(start_year="2020"), "CandidateProfile")


def test_a_future_start_year_is_still_rejected():
    with pytest.raises(ValidationError, match="future"):
        CandidateProfile.model_validate(_profile(start_year=date.today().year + 1))


def test_missing_start_year_is_stored_as_none():
    profile = CandidateProfile.model_validate(_profile(start_year=None))
    assert profile.experience[0].start_year is None


@pytest.mark.parametrize(
    "years,expected",
    [
        ({"start_year": None, "end_year": None}, "years=not stated"),
        ({"start_year": None, "end_year": 2024}, "years=not stated-2024"),
        ({"start_year": 2020, "end_year": None}, "years=2020-present"),
        ({"start_year": 2020, "end_year": 2022}, "years=2020-2022"),
    ],
)
def test_assessment_prompt_line_says_when_the_start_is_not_stated(years, expected):
    profile = CandidateProfile.model_validate(_profile(**years))
    line = _profile_lines(profile)[0]
    fields = line.split(": ", 1)[1].split("; ")
    assert expected in fields
    assert "None" not in line


def test_profile_prompt_tells_the_model_to_use_null_not_a_guess():
    assert "start_year" in PROFILE_SYSTEM_INSTRUCTION
    assert "start_year or null" in PROFILE_SYSTEM_INSTRUCTION
    assert "never guess a year" in PROFILE_SYSTEM_INSTRUCTION.lower()
