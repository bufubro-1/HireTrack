"""DEL-02-01 (#81): reviewed S3 runtime-client construction.

Synthetic only: no network and no real credentials. The optional SDK checks
presign with obviously fake keys, are isolated from host AWS configuration,
refuse network access and never contact S3.
"""

import importlib
import os
import socket
import sys
from types import ModuleType, SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.resume_storage import S3ResumeStore

SYNTHETIC_BUCKET = "synthetic-private-bucket"


class _RecordingConfig:
    def __init__(self, **kwargs):
        self.kwargs = kwargs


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
    for name in ("boto3", "botocore", "botocore.config"):
        monkeypatch.setitem(sys.modules, name, None)
    monkeypatch.delitem(sys.modules, "app.s3_client", raising=False)
    s3_client = importlib.import_module("app.s3_client")
    assert s3_client.S3_CONNECT_TIMEOUT_SECONDS == 3
    assert s3_client.S3_READ_TIMEOUT_SECONDS == 10
    assert s3_client.S3_TOTAL_MAX_ATTEMPTS == 2


def test_client_config_pins_sigv4_regional_virtual_host_and_bounds(fake_botocore):
    from app.s3_client import s3_client_config

    assert s3_client_config().kwargs == {
        "signature_version": "s3v4",
        "s3": {"addressing_style": "virtual"},
        "connect_timeout": 3,
        "read_timeout": 10,
        "retries": {"total_max_attempts": 2, "mode": "standard"},
        "request_checksum_calculation": "when_required",
        "response_checksum_validation": "when_required",
    }


def test_built_client_passes_only_region_and_config(fake_botocore):
    from app.s3_client import build_s3_client

    session = _RecordingSession()
    build_s3_client("eu-north-1", session=session)
    assert len(session.calls) == 1
    service_name, kwargs = session.calls[0]
    assert service_name == "s3"
    # Credentials come only from the AWS default chain; none are passed here.
    assert set(kwargs) == {"region_name", "config"}
    assert kwargs["region_name"] == "eu-north-1"


@pytest.mark.parametrize("region", ["", " eu-north-1", "EU-NORTH-1", "eu-north", "https://example.com", None, 1])
def test_invalid_region_is_refused_before_any_client_is_built(fake_botocore, region):
    from app.s3_client import build_s3_client

    session = _RecordingSession()
    with pytest.raises(ValueError, match="S3 region"):
        build_s3_client(region, session=session)
    assert session.calls == []


def test_settings_expose_only_secret_free_s3_references(monkeypatch):
    monkeypatch.setenv("S3_REGION", "eu-north-1")
    monkeypatch.setenv("S3_RESUME_BUCKET", SYNTHETIC_BUCKET)
    settings = Settings(_env_file=None)
    assert settings.s3_region == "eu-north-1"
    assert settings.s3_resume_bucket == SYNTHETIC_BUCKET
    assert not [name for name in Settings.model_fields if name.startswith("s3_") and ("key" in name or "secret" in name)]


def test_s3_settings_default_to_unconfigured(monkeypatch):
    monkeypatch.delenv("S3_REGION", raising=False)
    monkeypatch.delenv("S3_RESUME_BUCKET", raising=False)
    settings = Settings(_env_file=None)
    assert settings.s3_region is None and settings.s3_resume_bucket is None


@pytest.mark.parametrize("name,value", [
    ("S3_REGION", "Stockholm"),
    ("S3_RESUME_BUCKET", "Synthetic-Bucket"),
    # Dots break TLS for virtual-hosted-style URLs.
    ("S3_RESUME_BUCKET", "synthetic.private.bucket"),
    ("S3_RESUME_BUCKET", "ab"),
    ("S3_RESUME_BUCKET", "-synthetic-bucket"),
    ("S3_RESUME_BUCKET", "arn:aws:s3:::synthetic-private-bucket"),
])
def test_invalid_s3_settings_are_rejected(monkeypatch, name, value):
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def _refuse_network(*args, **kwargs):
    raise AssertionError("An offline S3 test attempted network access")


@pytest.fixture
def isolated_aws_environment(monkeypatch, tmp_path):
    """Detach the SDK from host AWS configuration and refuse all network access.

    Explicit synthetic credentials skip the provider chain, but host profiles,
    config files and settings such as AWS_ENDPOINT_URL_S3 would still be read
    and could change the presigned URL.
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
    assert not [name for name in os.environ if name.startswith("AWS_") and ("KEY" in name or "ENDPOINT" in name)]


def _offline_sdk_store():
    boto3 = pytest.importorskip("boto3")
    from app.s3_client import build_s3_client

    # Obviously fake keys: presigning is local and nothing is sent. Production
    # code keeps the default credential chain; only these tests inject a session.
    session = boto3.session.Session(
        aws_access_key_id="synthetic-access-key-id",
        aws_secret_access_key="synthetic-secret-not-real",
    )
    assert session.get_credentials().method == "explicit"
    return S3ResumeStore(build_s3_client("eu-north-1", session=session), SYNTHETIC_BUCKET)


def test_real_sdk_presigns_against_the_regional_virtual_host_offline(isolated_aws_environment):
    target = _offline_sdk_store().create_target("synthetic.pdf", "0" * 64, 600)
    url = urlsplit(target.url)
    assert url.scheme == "https"
    assert url.netloc == f"{SYNTHETIC_BUCKET}.s3.eu-north-1.amazonaws.com"
    query = parse_qs(url.query)
    assert query["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    assert query["X-Amz-Expires"] == ["600"]
    assert "/eu-north-1/s3/aws4_request" in query["X-Amz-Credential"][0]


def test_real_sdk_signed_headers_match_the_browser_headers_offline(isolated_aws_environment):
    target = _offline_sdk_store().create_target("synthetic.pdf", "0" * 64, 600)
    query = parse_qs(urlsplit(target.url).query)
    signed = set(query["X-Amz-SignedHeaders"][0].split(";"))
    # The browser must send exactly the returned headers; the SDK must not add
    # its own checksum headers or query parameters to the signed request.
    assert signed == {"host"} | {name.lower() for name in target.headers}
    assert not [name for name in query if name.lower().startswith("x-amz-checksum") or name.lower() == "x-amz-sdk-checksum-algorithm"]
