"""Acceptance test for UC-04: human-controlled pipeline transitions."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_uc04_ai_identity_cannot_reject_an_application() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.post(
            "/v1/applications/application-1/transitions",
            json={"target_state": "Rejected", "reason": "AI recommendation"},
            headers={"Authorization": "Bearer ai-service-token"},
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Only authorized human users may make this transition."
