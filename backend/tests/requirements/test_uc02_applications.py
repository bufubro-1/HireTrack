"""Acceptance test for UC-02: candidate application and PDF validation."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_uc02_candidate_can_apply_and_initiate_pdf_upload() -> None:
    app = create_app(Settings(mongodb_uri=None))
    application = {
        "job_id": "published-job-1",
        "candidate": {"full_name": "Test Candidate", "email": "candidate@example.test"},
    }

    with TestClient(app) as client:
        response = client.post("/v1/applications", json=application)
        assert response.status_code == 201
        assert response.json()["state"] == "Applied"

        upload = client.post(
            f"/v1/applications/{response.json()['id']}/resume-upload-initiation",
            json={"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 25},
        )

    assert upload.status_code == 201
    assert upload.json()["object_key"]
    assert upload.json()["upload_url"]
