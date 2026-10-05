from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_reports_unconfigured_database_without_leaking_secrets() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "database": {"status": "not_configured"},
    }


def test_root_points_frontend_to_health_endpoint() -> None:
    app = create_app(Settings(mongodb_uri=None))

    with TestClient(app) as client:
        response = client.get("/v1")

    assert response.status_code == 200
    assert response.json()["health"] == "/v1/health"
