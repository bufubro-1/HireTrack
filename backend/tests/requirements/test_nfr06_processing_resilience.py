"""Acceptance test for NFR-06: failed resume processing is recoverable and auditable."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_nfr06_failed_resume_processing_preserves_application_and_records_anomaly() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.get(
            "/v1/applications/application-with-failed-resume/processing-status",
            headers={"Authorization": "Bearer recruiter-token"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["application_exists"] is True
    assert body["status"] == "failed"
    assert body["anomaly_recorded"] is True
