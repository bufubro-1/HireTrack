"""Acceptance test for NFR-03: protected APIs require authentication."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_nfr03_protected_requisition_creation_requires_a_valid_jwt() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.post("/v1/requisitions", json={"title": "Backend Engineer"})

    assert response.status_code == 401
    assert response.json()["detail"] == "Authentication required"
