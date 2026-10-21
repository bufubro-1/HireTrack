import logging

from fastapi import Depends
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo.errors import ConfigurationError, ServerSelectionTimeoutError

from app.config import Settings
from app.main import create_app, get_database


class FakeMongoClient:
    def __init__(self, *, ping_error: Exception | None = None) -> None:
        self.admin = self
        self.ping_error = ping_error
        self.closed = False
        self.database_names: list[str] = []

    def __getitem__(self, name: str) -> object:
        self.database_names.append(name)
        return self

    def command(self, name: str) -> dict[str, int]:
        assert name == "ping"
        if self.ping_error is not None:
            raise self.ping_error
        return {"ok": 1}

    def close(self) -> None:
        self.closed = True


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


def test_health_reports_connected_database_and_closes_client(monkeypatch) -> None:
    fake_client = FakeMongoClient()
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: fake_client)
    app = create_app(
        Settings(
            mongodb_uri=SecretStr("mongodb://synthetic.invalid"),
            mongodb_database="hiretrack_test",
        )
    )
    app.add_api_route(
        "/test/database",
        lambda database=Depends(get_database): {"available": database is fake_client},
    )

    with TestClient(app) as client:
        response = client.get("/v1/health")
        database_response = client.get("/test/database")
        assert fake_client.database_names == ["hiretrack_test"]

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": {"status": "connected"},
    }
    assert database_response.json() == {"available": True}
    assert fake_client.closed


def test_health_reports_unavailable_database_without_secret_or_driver_error(
    monkeypatch, caplog
) -> None:
    secret = "synthetic-password-never-log"
    fake_client = FakeMongoClient(
        ping_error=ServerSelectionTimeoutError(f"connection failed: {secret}")
    )
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: fake_client)
    app = create_app(Settings(mongodb_uri=SecretStr(f"mongodb://user:{secret}@invalid")))

    with caplog.at_level(logging.DEBUG), TestClient(app) as client:
        response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "database": {"status": "unavailable"},
    }
    assert secret not in response.text
    assert secret not in caplog.text
    assert fake_client.closed


def test_database_dependency_denies_unconfigured_database() -> None:
    app = create_app(Settings(mongodb_uri=None))
    app.add_api_route("/test/database", lambda database=Depends(get_database): {"ok": True})

    with TestClient(app) as client:
        response = client.get("/test/database")

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}


def test_invalid_mongo_configuration_degrades_without_exposing_uri(monkeypatch) -> None:
    secret = "synthetic-invalid-uri"

    def reject_uri(*args, **kwargs):
        raise ConfigurationError(f"invalid URI: {secret}")

    monkeypatch.setattr("app.main.MongoClient", reject_uri)
    app = create_app(Settings(mongodb_uri=SecretStr(secret)))

    with TestClient(app) as client:
        response = client.get("/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "database": {"status": "unavailable"},
    }
    assert secret not in response.text
