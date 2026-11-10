"""Acceptance test for UC-03: advisory AI assessment visibility."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_uc03_recruiter_sees_an_advisory_assessment_with_uncertainty() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.get(
            "/v1/applications/application-1/assessment",
            headers={"Authorization": "Bearer recruiter-token"},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["advisory_only"] is True
    assert "qualification_gaps" in body
    assert "uncertainty" in body
