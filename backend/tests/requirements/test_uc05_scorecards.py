"""Acceptance test for UC-05: assigned interviewer scorecards."""

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


pytestmark = pytest.mark.pending_endpoint


def test_uc05_assigned_interviewer_can_submit_a_structured_scorecard() -> None:
    app = create_app(Settings(mongodb_uri=None))
    payload = {"technical_score": 4, "communication_score": 5, "feedback": "Strong API design."}

    with TestClient(app) as client:
        response = client.post(
            "/v1/applications/application-in-interview/scorecards",
            json=payload,
            headers={"Authorization": "Bearer assigned-interviewer-token"},
        )

    assert response.status_code == 201
    assert response.json()["interviewer_id"] == "assigned-interviewer"
    assert response.json()["feedback"] == "Strong API design."
