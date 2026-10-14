"""Acceptance test for UC-07: administrator role management."""

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_uc07_administrator_can_assign_a_role_with_an_audit_record() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.put(
            "/v1/users/user-1/roles",
            json={"roles": ["recruiter"]},
            headers={"Authorization": "Bearer administrator-token"},
        )

    assert response.status_code == 200
    assert response.json()["roles"] == ["recruiter"]
    assert response.json()["audit_recorded"] is True
