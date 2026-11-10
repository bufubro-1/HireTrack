"""Acceptance test for UC-06: authorized application filtering."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_uc06_unauthenticated_application_filtering_is_denied() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.get("/v1/applications?job_id=job-1&state=Applied")

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"
