import logging
from pathlib import Path

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo.errors import ConfigurationError, ServerSelectionTimeoutError

from app.config import Settings, get_settings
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


@pytest.fixture
def runtime_settings_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def test_api_settings_keep_environment_and_dotenv_without_staging_opt_in(
    monkeypatch, runtime_settings_directory
):
    monkeypatch.delenv("HIRETRACK_STAGING_SECRETS_DIR", raising=False)
    monkeypatch.delenv("JWT_SECRET", raising=False)
    monkeypatch.setenv("MONGODB_URI", "mongodb://synthetic-env.invalid")
    (runtime_settings_directory / ".env").write_text(
        "MONGODB_URI=mongodb://synthetic-dotenv.invalid\nJWT_SECRET=synthetic-dotenv-key\n",
        encoding="utf-8",
    )
    settings = get_settings()
    assert settings.mongodb_uri.get_secret_value() == "mongodb://synthetic-env.invalid"
    assert settings.jwt_secret.get_secret_value() == "synthetic-dotenv-key"


def test_staging_api_reads_mounted_values_verbatim(monkeypatch, runtime_settings_directory):
    directory = runtime_settings_directory
    monkeypatch.setenv("HIRETRACK_STAGING_SECRETS_DIR", str(directory))
    monkeypatch.setenv("MONGODB_URI", "mongodb://synthetic-env.invalid")
    monkeypatch.setenv("JWT_SECRET", "synthetic-env-key")
    mongo_uri = "mongodb://synthetic-file.invalid"
    jwt_secret = " synthetic-file-key-'$\\-é "
    (directory / "mongodb_uri").write_bytes(mongo_uri.encode("utf-8"))
    (directory / "jwt_secret").write_bytes(jwt_secret.encode("utf-8"))
    settings = get_settings()
    assert settings.mongodb_uri.get_secret_value() == mongo_uri
    assert settings.jwt_secret.get_secret_value() == jwt_secret


@pytest.mark.parametrize(
    "value",
    [
        None,
        b"",
        b" \t ",
        b"synthetic-private-file\n",
        b"synthetic-private-file\r",
        b"synthetic-private-file\r\n",
        b"synthetic-private-file\x00",
        b"synthetic-private-file\xff",
    ],
)
@pytest.mark.parametrize("filename", ["mongodb_uri", "jwt_secret"])
def test_staging_api_refuses_invalid_files_with_environment_fallback(
    monkeypatch, runtime_settings_directory, filename, value
):
    directory = runtime_settings_directory
    monkeypatch.setenv("HIRETRACK_STAGING_SECRETS_DIR", str(directory))
    monkeypatch.setenv("MONGODB_URI", "mongodb://synthetic-private-env.invalid")
    monkeypatch.setenv("JWT_SECRET", "synthetic-private-env-key")
    for name, valid in [
        ("mongodb_uri", b"mongodb://synthetic-private-valid.invalid"),
        ("jwt_secret", b"synthetic-private-valid-key"),
    ]:
        contents = value if name == filename else valid
        if contents is not None:
            (directory / name).write_bytes(contents)

    with pytest.raises(ValueError, match=rf"^Invalid staging secret file: {filename}\.$") as error:
        create_app()

    assert error.value.__suppress_context__ or error.value.__context__ is None


def test_staging_api_refuses_unreadable_file_with_sanitized_error(
    monkeypatch, runtime_settings_directory
):
    directory = runtime_settings_directory
    monkeypatch.setenv("HIRETRACK_STAGING_SECRETS_DIR", str(directory))
    monkeypatch.setenv("MONGODB_URI", "mongodb://synthetic-private-env.invalid")
    (directory / "mongodb_uri").touch()

    def unreadable(path):
        raise PermissionError("synthetic-private-os-error")

    monkeypatch.setattr(Path, "read_bytes", unreadable)
    with pytest.raises(ValueError, match=r"^Invalid staging secret file: mongodb_uri\.$") as error:
        create_app()
    assert error.value.__suppress_context__


@pytest.mark.parametrize("directory", ["", "synthetic-relative"])
def test_staging_api_refuses_invalid_opt_in_directory(monkeypatch, runtime_settings_directory, directory):
    monkeypatch.setenv("HIRETRACK_STAGING_SECRETS_DIR", directory)
    with pytest.raises(ValueError, match=r"^HIRETRACK_STAGING_SECRETS_DIR must be an absolute path\.$"):
        create_app()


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
