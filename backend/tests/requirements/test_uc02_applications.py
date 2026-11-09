"""Acceptance tests for UC-02 application and upload-initiation contracts."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_uc02_candidate_can_apply_and_initiate_pdf_upload() -> None:
    app = create_app(Settings(mongodb_uri=None))
    application = {
        "job_id": "published-job-1",
        "candidate": {"full_name": "Test Candidate", "email": "candidate@example.test"},
    }

    with TestClient(app) as client:
        response = client.post("/v1/applications", json=application)
        assert response.status_code == 201
        assert response.json()["application"]["state"] == "Applied"
        upload_secret = response.json()["upload_secret"]
        application_id = response.json()["application"]["id"]

        upload = client.post(
            f"/v1/applications/{application_id}/resume-upload-initiation",
            json={"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 25},
            headers={"X-Application-Upload-Secret": upload_secret},
        )

    assert upload.status_code == 201
    assert upload.json()["object_key"]
    assert upload.json()["upload_url"]


def test_uc02_upload_initiation_rejects_missing_application_secret() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.post(
            "/v1/applications/aaaaaaaaaaaaaaaaaaaaaaaa/resume-upload-initiation",
            json={"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 25},
        )

    assert response.status_code == 401
