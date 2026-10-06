"""Acceptance test for UC-02: candidate application and PDF validation."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_uc02_candidate_can_apply_to_a_published_job_with_a_pdf_resume() -> None:
    app = create_app(Settings(mongodb_uri=None))
    form = {"job_id": "published-job-1", "name": "Test Candidate", "email": "candidate@example.test"}

    with TestClient(app) as client:
        response = client.post(
            "/v1/applications",
            data=form,
            files={"resume": ("resume.pdf", b"%PDF-1.4 synthetic resume", "application/pdf")},
        )

    assert response.status_code == 201
    assert response.json()["state"] == "Applied"
    assert response.json()["resume"]["mime_type"] == "application/pdf"
