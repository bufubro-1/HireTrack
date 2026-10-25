
from fastapi.testclient import TestClient
from tests.fixture_data import make_pipeline_actor_cases

def test_client_fixture_health(client: TestClient) -> None:
    response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "database": {"status": "not_configured"},
    }


def test_job_fixture(job_payload):
    assert job_payload["title"] == "Backend Developer"
    assert len(job_payload["description"]) >= 20
    assert "required" in job_payload["qualifications"]



def test_candidate_fixture(candidate_payload):
    assert candidate_payload["full_name"] == "Test Candidate"
    assert candidate_payload["email"] == "candidate@example.com"


def test_application_fixture(application_payload):
    assert len(application_payload["job_id"]) == 24
    assert application_payload["candidate"]["email"] == "candidate@example.com"




def test_job_payload_can_be_modified(job_payload):
    job_payload["title"] = "Modified Title"
    assert job_payload["title"] == "Modified Title"


def test_job_payload_starts_clean(job_payload):
    assert job_payload["title"] == "Backend Developer"




def test_recruiter_fixture(recruiter_user):
    assert recruiter_user["roles"] == ["recruiter"]
    assert recruiter_user["active"] is True


def test_hiring_manager_fixture(hiring_manager_user):
    assert hiring_manager_user["roles"] == ["hiring_manager"]


def test_interviewer_fixture(interviewer_user):
    assert interviewer_user["roles"] == ["interviewer"]


def test_administrator_fixture(administrator_user):
    assert administrator_user["roles"] == ["administrator"]



import pytest

from tests.fixture_data import (
    make_job_payload,
    make_candidate_payload,
    make_internal_user,
)


@pytest.mark.parametrize(
    "field,invalid_value",
    [
        ("title", "AB"),
        ("description", "Short"),
        ("location", ""),
        ("employment_type", ""),
    ],
)
def test_invalid_job_payload_cases(field, invalid_value):
    payload = make_job_payload()
    payload[field] = invalid_value

    assert payload[field] == invalid_value
    assert payload != make_job_payload()


def test_invalid_candidate_email_case():
    candidate = make_candidate_payload()
    candidate["email"] = "invalid-email"

    assert "@" not in candidate["email"]


def test_unsupported_user_role():
    with pytest.raises(ValueError, match="Unsupported role"):
        make_internal_user("super_admin")



from tests.fixture_data import make_pipeline_transition_cases


@pytest.mark.parametrize(
    "case",
    make_pipeline_transition_cases(),
    ids=lambda case: (
        f"{case['current_state']} -> {case['target_state']}"
    ),
)
def test_pipeline_transition_fixture(case):
    allowed_transitions = {
        ("Applied", "Screened"),
        ("Applied", "Rejected"),
        ("Screened", "Technical Interview"),
        ("Screened", "Rejected"),
        ("Technical Interview", "Offer"),
        ("Technical Interview", "Rejected"),
    }

    actual = (
        case["current_state"],
        case["target_state"],
    ) in allowed_transitions

    assert actual == case["allowed"]

    from tests.fixture_data import make_pipeline_actor_cases


@pytest.mark.parametrize(
    "case",
    make_pipeline_actor_cases(),
    ids=lambda case: (
        f"{case['role']}-"
        f"{'authorized' if case['has_application_access'] else 'unrelated'}"
    ),
)
def test_pipeline_actor_fixture(case):
    """Verify synthetic actor cases match the documented access rules."""

    role = case["role"]
    has_access = case["has_application_access"]

    expected_allowed = (
        role in {"recruiter", "hiring_manager"}
        and has_access
    )

    assert case["allowed"] == expected_allowed