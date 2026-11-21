
from pathlib import Path

import pytest
import yaml
from jsonschema import (
    Draft202012Validator,
    FormatChecker,
    ValidationError,
)

from tests.fixture_data import (
    make_job_payload,
    make_candidate_payload,
    make_application_payload,
)


# Locate the project's OpenAPI contract.
OPENAPI_PATH = (
    Path(__file__).resolve().parents[2]
    / "api"
    / "openapi.yaml"
)


# Load OpenAPI schemas.
with OPENAPI_PATH.open(encoding="utf-8") as file:
    openapi = yaml.safe_load(file)

schemas = openapi["components"]["schemas"]


def validate_payload(payload, schema_name):
    """
    Validate synthetic test data against the OpenAPI contract.

    Preserve the original #/components/schemas/...
    references so nested schemas resolve correctly.
    """
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": f"#/components/schemas/{schema_name}",
        "components": {
            "schemas": schemas,
        },
    }

    validator = Draft202012Validator(
        schema,
        format_checker=FormatChecker(),
    )

    validator.validate(payload)


# --------------------------------------------------
# POSITIVE TESTS
# --------------------------------------------------

def test_valid_job_schema():
    """A valid job requisition must match the contract."""
    validate_payload(
        make_job_payload(),
        "JobRequisitionInput",
    )


def test_valid_candidate_schema():
    """Valid candidate contact data must be accepted."""
    validate_payload(
        make_candidate_payload(),
        "CandidateContact",
    )


def test_valid_application_schema():
    """A valid application must match the contract."""
    validate_payload(
        make_application_payload(),
        "ApplicationCreate",
    )


# --------------------------------------------------
# NEGATIVE TESTS
# --------------------------------------------------

@pytest.mark.parametrize(
    "field,invalid_value",
    [
        ("title", "AB"),
        ("description", "Short"),
        ("location", ""),
        ("employment_type", ""),
    ],
)
def test_invalid_job_schema(field, invalid_value):
    """
    Job requisitions with invalid field lengths
    must be rejected by schema validation.
    """
    payload = make_job_payload()
    payload[field] = invalid_value

    with pytest.raises(ValidationError):
        validate_payload(
            payload,
            "JobRequisitionInput",
        )


def test_invalid_candidate_email_schema():
    """Invalid candidate email addresses must be rejected."""
    payload = make_candidate_payload()
    payload["email"] = "invalid-email"

    with pytest.raises(ValidationError):
        validate_payload(
            payload,
            "CandidateContact",
        )


def test_candidate_status_contract_rejects_unapproved_fields():
    payload = {
        "id": "0" * 24, "job_id": "1" * 24, "state": "Applied",
        "created_at": "2026-11-13T00:00:00Z", "profile": {"skills": ["private"]},
    }
    with pytest.raises(ValidationError):
        validate_payload(payload, "CandidateApplicationView")
