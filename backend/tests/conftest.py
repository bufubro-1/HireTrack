
import os
import socket

import pytest
from tests.fixture_data import (
    make_job_payload,
    make_candidate_payload,
    make_application_payload,
    make_internal_user,
)



from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

from tests.fixture_data import (
    make_job_payload,
    make_candidate_payload,
    make_application_payload,
)


def _refuse_network(*args, **kwargs):
    raise AssertionError("An offline AWS SDK test attempted network access")


@pytest.fixture
def isolated_aws_environment(monkeypatch, tmp_path):
    """Detach the AWS SDK from host configuration and refuse all network access.

    Shared by the offline S3 and SES SDK tests. Explicit synthetic credentials
    skip the provider chain, but host profiles, config files and settings such
    as AWS_ENDPOINT_URL_S3 would still be read and could change the client or
    the presigned URL.
    """

    for name in list(os.environ):
        if name.startswith(("AWS_", "BOTO_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "absent-config"))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "absent-credentials"))
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    monkeypatch.setattr(socket, "create_connection", _refuse_network)
    monkeypatch.setattr(socket, "getaddrinfo", _refuse_network)
    monkeypatch.setattr(socket.socket, "connect", _refuse_network)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "pending_endpoint: acceptance test for an API route not implemented yet",
    )


# -----------------------------
# FASTAPI TEST FIXTURES
# -----------------------------

@pytest.fixture
def test_app():
    """Create an isolated FastAPI app without MongoDB."""
    return create_app(Settings(mongodb_uri=None))


@pytest.fixture
def client(test_app):
    """Provide an HTTP test client with proper cleanup."""
    with TestClient(test_app) as test_client:
        yield test_client


# -----------------------------
# TEST DATA FIXTURES
# -----------------------------

@pytest.fixture
def job_payload():
    """Provide a fresh job requisition payload."""
    return make_job_payload()


@pytest.fixture
def candidate_payload():
    """Provide fresh synthetic candidate data."""
    return make_candidate_payload()


@pytest.fixture
def application_payload():
    """Provide a fresh application payload."""
    return make_application_payload()




@pytest.fixture
def recruiter_user():
    return make_internal_user("recruiter")


@pytest.fixture
def hiring_manager_user():
    return make_internal_user("hiring_manager")


@pytest.fixture
def interviewer_user():
    return make_internal_user("interviewer")


@pytest.fixture
def administrator_user():
    return make_internal_user("administrator")

