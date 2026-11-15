"""DEL-08-03 (#102): reviewed SES runtime-client construction.

Synthetic only: no network, no real credentials and no real addresses. The
optional SDK check uses obviously fake keys, is isolated from host AWS
configuration, refuses network access and never calls SES.
"""

import os
import socket
import sys
from types import ModuleType, SimpleNamespace

import pytest
from pydantic import ValidationError

from app.candidate_access_delivery import SesCandidateCodeSender
from app.config import Settings


class _RecordingConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        for name, value in kwargs.items():
            setattr(self, name, value)


class _RecordingSession:
    def __init__(self):
        self.calls = []

    def client(self, service_name, **kwargs):
        self.calls.append((service_name, kwargs))
        return SimpleNamespace(meta=SimpleNamespace(config=kwargs["config"]))


@pytest.fixture
def fake_botocore(monkeypatch):
    botocore = ModuleType("botocore")
    config_module = ModuleType("botocore.config")
    config_module.Config = _RecordingConfig
    botocore.config = config_module
    monkeypatch.setitem(sys.modules, "botocore", botocore)
    monkeypatch.setitem(sys.modules, "botocore.config", config_module)


def test_import_requires_no_aws_sdk(monkeypatch):
    import importlib

    for name in ("boto3", "botocore", "botocore.config"):
        monkeypatch.setitem(sys.modules, name, None)
    monkeypatch.delitem(sys.modules, "app.ses_client", raising=False)
    ses_client = importlib.import_module("app.ses_client")
    assert ses_client.SES_CONNECT_TIMEOUT_SECONDS == 3
    assert ses_client.SES_READ_TIMEOUT_SECONDS == 5
    assert ses_client.SES_TOTAL_MAX_ATTEMPTS == 1


def test_client_config_is_bounded_and_disables_sdk_retries(fake_botocore):
    from app.ses_client import ses_client_config

    config = ses_client_config()
    assert config.kwargs == {
        "connect_timeout": 3,
        "read_timeout": 5,
        "retries": {"total_max_attempts": 1, "mode": "standard"},
    }


def test_built_client_uses_ses_v1_region_and_reviewed_config(fake_botocore):
    from app.ses_client import build_ses_client

    session = _RecordingSession()
    client = build_ses_client("eu-north-1", session=session)
    assert len(session.calls) == 1
    service_name, kwargs = session.calls[0]
    assert service_name == "ses"
    # Credentials come only from the AWS default chain; none are passed here.
    assert set(kwargs) == {"region_name", "config"}
    assert kwargs["region_name"] == "eu-north-1"
    assert client.meta.config.retries == {"total_max_attempts": 1, "mode": "standard"}


def test_built_client_is_accepted_by_the_code_sender(fake_botocore):
    from app.ses_client import build_ses_client

    client = build_ses_client("eu-north-1", session=_RecordingSession())
    sender = SesCandidateCodeSender(client, "sender@example.com")
    assert sender.client is client


@pytest.mark.parametrize("region", ["", " eu-north-1", "EU-NORTH-1", "eu-north", "https://example.com", None, 1])
def test_invalid_region_is_refused_before_any_client_is_built(fake_botocore, region):
    from app.ses_client import build_ses_client

    session = _RecordingSession()
    with pytest.raises(ValueError, match="SES region"):
        build_ses_client(region, session=session)
    assert session.calls == []


def test_settings_expose_only_secret_free_ses_references(monkeypatch):
    monkeypatch.setenv("SES_REGION", "eu-north-1")
    monkeypatch.setenv("SES_SENDER_EMAIL", "sender@example.com")
    settings = Settings(_env_file=None)
    assert settings.ses_region == "eu-north-1"
    assert settings.ses_sender_email == "sender@example.com"
    assert not [name for name in Settings.model_fields if name.startswith("ses_") and ("key" in name or "secret" in name)]


def test_ses_settings_default_to_unconfigured(monkeypatch):
    monkeypatch.delenv("SES_REGION", raising=False)
    monkeypatch.delenv("SES_SENDER_EMAIL", raising=False)
    settings = Settings(_env_file=None)
    assert settings.ses_region is None and settings.ses_sender_email is None


@pytest.mark.parametrize("name,value", [("SES_REGION", "Stockholm"), ("SES_SENDER_EMAIL", "not-an-address")])
def test_invalid_ses_settings_are_rejected(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def _refuse_network(*args, **kwargs):
    raise AssertionError("An offline SES test attempted network access")


@pytest.fixture
def isolated_aws_environment(monkeypatch, tmp_path):
    """Detach the SDK from host AWS configuration and refuse all network access.

    Explicit synthetic credentials alone skip the default provider chain, but
    host profiles, config files and environment settings would still be read.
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


def test_isolated_aws_environment_refuses_network(isolated_aws_environment):
    with pytest.raises(AssertionError, match="network access"):
        socket.create_connection(("192.0.2.1", 443), timeout=0.1)
    assert not [name for name in os.environ if name.startswith("AWS_") and "KEY" in name]


def test_real_sdk_client_satisfies_the_sender_contract_offline(isolated_aws_environment):
    boto3 = pytest.importorskip("boto3")
    from app.ses_client import build_ses_client

    # Obviously fake keys: construction is local and nothing is sent. Production
    # code keeps the default credential chain; only this test injects a session.
    session = boto3.session.Session(
        aws_access_key_id="synthetic-access-key-id",
        aws_secret_access_key="synthetic-secret-not-real",
    )
    client = build_ses_client("eu-north-1", session=session)
    assert session.get_credentials().method == "explicit"
    assert client.meta.service_model.service_name == "ses"
    assert client.meta.region_name == "eu-north-1"
    assert client.meta.config.connect_timeout == 3
    assert client.meta.config.read_timeout == 5
    assert client.meta.config.retries["total_max_attempts"] == 1
    SesCandidateCodeSender(client, "sender@example.com")
