
import json
from hashlib import sha256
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


AUDIT_KEY_EXAMPLE = schemas["AiAuditSourceEventKey"]["examples"][0]


def test_ai_audit_key_example_has_stable_canonical_id():
    validate_payload(AUDIT_KEY_EXAMPLE, "AiAuditSourceEventKey")
    digest = sha256(b"hiretrack:audit:ai:v1:" + AUDIT_KEY_EXAMPLE.encode("ascii"))
    assert digest.hexdigest()[:24] == "4e04f04fb2b75f94015dcc57"


@pytest.mark.parametrize(("stage", "attempt", "outcome"), [
    ("text_extraction", 1, "interrupted"),
    ("text_extraction", 1, "failed"),
    ("assessment", 2, "uncertain"),
    ("text_extraction", 1, "completed"),
])
def test_ai_audit_key_allows_stage_and_interrupted_outcomes(stage, attempt, outcome):
    fields = json.loads(AUDIT_KEY_EXAMPLE)
    key = json.dumps(fields[:4] + [stage, attempt, outcome], separators=(",", ":"))
    validate_payload(key, "AiAuditSourceEventKey")


@pytest.mark.parametrize(("old", "new"), [
    ('[1,', '["v1",'),
    ('[1,', '[2,'),
    ('"0123456789abcdef0123456789abcdef"', '"0123456789ABCDEF0123456789ABCDEF"'),
    ('"0123456789abcdef0123456789abcdef"', '"short-run-id"'),
    (',2,', ',0,'),
    (',1,', ',0,'),
    (',2,', ',02,'),
    (',1,', ',01,'),
    (',2,', ',2147483648,'),
    (',1,', ',2147483648,'),
    (',2,', ',2147483650,'),
    (',2,', ',2200000000,'),
    (',2,', ',3000000000,'),
    (',1,', ',9999999999,'),
    ('"assessment",1,"completed"', '"worker",0,"failed"'),
    ('"completed"', '"processing"'),
    ('[1,', '[ 1,'),
    (']', ']\n'),
])
def test_ai_audit_key_rejects_noncanonical_forms(old, new):
    with pytest.raises(ValidationError):
        validate_payload(AUDIT_KEY_EXAMPLE.replace(old, new), "AiAuditSourceEventKey")


@pytest.mark.parametrize(("worker_attempt", "stage_attempt"), [
    (1, 1),
    (999999999, 1000000000),
    (1999999999, 2099999999),
    (2147483647, 1),
    (1, 2147483647),
    (2147483647, 2147483647),
])
def test_ai_audit_key_accepts_int32_attempt_bounds(worker_attempt, stage_attempt):
    fields = json.loads(AUDIT_KEY_EXAMPLE)
    fields[3] = worker_attempt
    fields[5] = stage_attempt
    key = json.dumps(fields, separators=(",", ":"))
    validate_payload(key, "AiAuditSourceEventKey")


def test_audit_records_scope_source_keys_to_ai_service_outcomes():
    record = {
        "id": "4e04f04fb2b75f94015dcc57",
        "actor_type": "service",
        "service_name": "ai-pipeline",
        "action": "ai.assessment.generated",
        "entity_type": "application",
        "entity_id": "0123456789abcdef01234567",
        "occurred_at": "2026-11-18T12:00:00Z",
    }
    validate_payload(record, "AuditRecord")
    keyed_record = record | {"source_event_key": AUDIT_KEY_EXAMPLE}
    validate_payload(keyed_record, "AuditRecord")
    for fields in (
        {"actor_type": "human_user"},
        {"service_name": "other-service"},
        {"entity_type": "requisition"},
        {"action": "ai.assessment.viewed"},
    ):
        with pytest.raises(ValidationError):
            validate_payload(keyed_record | fields, "AuditRecord")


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
