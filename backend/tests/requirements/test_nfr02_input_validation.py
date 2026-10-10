"""Acceptance test for NFR-02: protected API inputs are validated."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_nfr02_invalid_requisition_input_returns_a_meaningful_422_response() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.post(
            "/v1/requisitions",
            json={"title": ""},
            headers={"Authorization": "Bearer recruiter-token"},
        )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] in {"title", "description"}
