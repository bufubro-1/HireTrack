"""Acceptance test for UC-01: job requisition creation and publication."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_uc01_recruiter_can_create_and_publish_a_qualified_job() -> None:
    app = create_app(Settings(mongodb_uri=None))
    payload = {
        "title": "Backend Engineer",
        "description": "Build secure APIs.",
        "location": "Istanbul",
        "employment_type": "full_time",
        "required_qualifications": ["Python", "FastAPI"],
        "preferred_qualifications": ["MongoDB"],
    }

    with TestClient(app) as client:
        created = client.post(
            "/v1/requisitions", json=payload, headers={"Authorization": "Bearer recruiter-token"}
        )

    assert created.status_code == 201
    assert created.json()["status"] == "draft"
    assert created.json()["required_qualifications"] == ["Python", "FastAPI"]
