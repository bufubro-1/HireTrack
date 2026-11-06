"""Acceptance test for UC-08: candidate-safe status notifications."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_uc08_status_change_creates_a_candidate_safe_notification_event() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.get(
            "/v1/applications/application-1/notification-events",
            headers={"Authorization": "Bearer recruiter-token"},
        )

    assert response.status_code == 200
    event = response.json()[0]
    assert event["transition"] == "Screened"
    assert event["delivery_status"] in {"pending", "sent", "failed"}
    assert "raw_ai_output" not in event
