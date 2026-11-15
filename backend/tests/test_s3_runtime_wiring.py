"""DEL-02-02 (#85): compose the reviewed S3ResumeStore in the API runtime.

Synthetic only: a stub S3 client stands in for the SDK, the optional real-SDK
check is isolated from host AWS configuration and refuses network access, and
no live bucket, credential or signed URL is used or retained.
"""

import hashlib
import io
import os
import secrets
import socket
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode, urlsplit

import mongomock
import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient
from pymongo.errors import ServerSelectionTimeoutError

from app.main import create_app
from app.resume_storage import S3ResumeStore
from tests.application_support import (
    SYNTHETIC_PDF,
    MemoryResumeStore,
    complete,
    initiate,
    submit,
    synthetic_settings,
)
from tests.ai.synthetic_pdf import make_pdf

SYNTHETIC_REGION = "eu-north-1"
SYNTHETIC_BUCKET = "synthetic-private-bucket"


def s3_settings(**overrides):
    return synthetic_settings(
        s3_region=SYNTHETIC_REGION, s3_resume_bucket=SYNTHETIC_BUCKET, **overrides
    )


class StubS3Client:
    """Versioned, create-only bucket stand-in for the S3 operations the adapter uses."""

    def __init__(self):
        self.objects = {}
        self.current = {}
        self.presigned = []
        self.available = True

    def generate_presigned_url(self, operation, Params, ExpiresIn, HttpMethod):
        if not self.available:
            raise RuntimeError("synthetic provider detail that must not leak")
        self.presigned.append((operation, Params, ExpiresIn, HttpMethod))
        signed_at = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        query = urlencode({"X-Amz-Date": signed_at, "X-Amz-Expires": ExpiresIn})
        return f"https://{Params['Bucket']}.s3.{SYNTHETIC_REGION}.amazonaws.com/{Params['Key']}?{query}"

    def put(self, key, data, content_type="application/pdf"):
        """Simulate the browser's signed, create-only PUT."""

        if key in self.current:
            raise AssertionError("create-only PUT would return 412")
        version = f"synthetic-version-{len(self.objects) + 1}"
        self.objects[key, version] = (content_type, data)
        self.current[key] = version
        return version

    def head_object(self, Bucket, Key):
        if not self.available or Key not in self.current:
            raise RuntimeError("synthetic provider detail that must not leak")
        return {"VersionId": self.current[Key]}

    def get_object(self, Bucket, Key, VersionId):
        if not self.available or (Key, VersionId) not in self.objects:
            raise RuntimeError("synthetic provider detail that must not leak")
        content_type, data = self.objects[Key, VersionId]
        return {"Body": io.BytesIO(data), "ContentType": content_type, "VersionId": VersionId}

    def delete_object(self, Bucket, Key, VersionId):
        raise AssertionError("runtime wiring must not delete resume versions")


@pytest.fixture
def mongo(monkeypatch):
    client = mongomock.MongoClient(tz_aware=True)
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: client)
    return client


@pytest.fixture
def stub_s3(monkeypatch):
    stub = StubS3Client()
    calls = []

    def build(region_name, **kwargs):
        calls.append((region_name, kwargs))
        return stub

    monkeypatch.setattr("app.main.build_s3_client", build)
    stub.build_calls = calls
    return stub


def published_job(db):
    return str(
        db.job_requisitions.insert_one({"status": "published", "title": "Synthetic opening"}).inserted_id
    )


def test_unconfigured_storage_keeps_upload_endpoints_unavailable(mongo, stub_s3):
    settings = synthetic_settings()
    with TestClient(create_app(settings)) as client:
        assert client.app.state.resume_store is None
        job_id = published_job(mongo[settings.mongodb_database])
        response = submit(client, job_id)
    assert response.status_code == 503
    assert response.json() == {"detail": "Resume storage unavailable"}
    assert stub_s3.build_calls == []


@pytest.mark.parametrize("partial", [
    {"s3_region": SYNTHETIC_REGION},
    {"s3_resume_bucket": SYNTHETIC_BUCKET},
])
def test_partial_storage_configuration_fails_at_startup_without_values(stub_s3, partial):
    with pytest.raises(ValueError) as excinfo:
        create_app(synthetic_settings(**partial))
    message = str(excinfo.value)
    assert "S3_REGION" in message and "S3_RESUME_BUCKET" in message
    assert SYNTHETIC_REGION not in message and SYNTHETIC_BUCKET not in message
    assert stub_s3.build_calls == []


def test_configured_storage_composes_the_reviewed_adapter_at_startup(mongo, stub_s3):
    app = create_app(s3_settings())
    # Construction belongs to the lifespan, not to app creation or import.
    assert stub_s3.build_calls == []
    with TestClient(app) as client:
        store = client.app.state.resume_store
        assert isinstance(store, S3ResumeStore)
        assert store.client is stub_s3
        assert store.bucket == SYNTHETIC_BUCKET
    # Only the Region is passed: credentials come from the default chain.
    assert stub_s3.build_calls == [(SYNTHETIC_REGION, {})]


def test_injected_store_takes_precedence_over_configuration(mongo, stub_s3):
    injected = MemoryResumeStore()
    with TestClient(create_app(s3_settings(), resume_store=injected)) as client:
        assert client.app.state.resume_store is injected
    assert stub_s3.build_calls == []


def test_client_construction_failure_is_a_safe_503(mongo, monkeypatch, caplog):
    def failing_build(region_name, **kwargs):
        raise RuntimeError("synthetic provider detail that must not leak")

    monkeypatch.setattr("app.main.build_s3_client", failing_build)
    settings = s3_settings()
    with TestClient(create_app(settings)) as client:
        assert client.app.state.resume_store is None
        response = submit(client, published_job(mongo[settings.mongodb_database]))
    assert response.status_code == 503
    assert response.json() == {"detail": "Resume storage unavailable"}
    assert "synthetic provider detail" not in caplog.text
    assert SYNTHETIC_BUCKET not in caplog.text


def test_signed_put_completion_persists_exact_version_and_pending_intent(mongo, stub_s3):
    settings = s3_settings()
    data = make_pdf(["Synthetic resume for runtime wiring"])
    with TestClient(create_app(settings)) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        before = datetime.now(UTC)
        response = initiate(client, grant, data)
        assert response.status_code == 201
        target = response.json()

        operation, params, expires_in, method = stub_s3.presigned[-1]
        assert (operation, method, expires_in) == ("put_object", "PUT", 600)
        assert params["Bucket"] == SYNTHETIC_BUCKET
        assert params["Key"] == target["object_key"]
        assert params["IfNoneMatch"] == "*"
        assert set(target["upload_headers"]) == {"Content-Type", "If-None-Match", "x-amz-checksum-sha256"}
        expires_at = datetime.fromisoformat(target["expires_at"])
        assert before <= expires_at <= before + timedelta(seconds=601)

        version = stub_s3.put(target["object_key"], data)
        accepted = complete(client, grant, target)
        assert accepted.status_code == 202
        assert accepted.json()["processing_status"] == "pending"

        doc = db.applications.find_one({"_id": ObjectId(grant["application"]["id"])})
        assert doc["resume"]["object_version"] == version
        assert doc["resume"]["object_key"] == target["object_key"]
        assert doc["resume"]["sha256"] == hashlib.sha256(data).hexdigest()
        assert doc["resume"]["processing_status"] == "pending"
        assert doc["_upload"]["state"] == "accepted"

        # A completion retry is idempotent and does not create a second intent.
        replay = complete(client, grant, target)
        assert replay.status_code == 202
        assert db.applications.find_one({"_id": doc["_id"]})["resume"]["run_id"] == doc["resume"]["run_id"]


def test_mismatched_bytes_are_rejected_and_the_version_retained(mongo, stub_s3):
    settings = s3_settings()
    with TestClient(create_app(settings)) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        target = initiate(client, grant, SYNTHETIC_PDF).json()
        version = stub_s3.put(target["object_key"], SYNTHETIC_PDF + b"tampered")
        response = complete(client, grant, target)
        assert response.status_code == 422
        doc = db.applications.find_one({"_id": ObjectId(grant["application"]["id"])})
        assert "resume" not in doc
        assert doc["_upload"]["rejected_version"] == version


def test_storage_outage_at_completion_is_a_safe_503(mongo, stub_s3):
    settings = s3_settings()
    data = make_pdf(["Synthetic resume for runtime wiring"])
    with TestClient(create_app(settings)) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        target = initiate(client, grant, data).json()
        stub_s3.put(target["object_key"], data)
        stub_s3.available = False
        response = complete(client, grant, target)
        assert response.status_code == 503
        assert response.json() == {"detail": "Resume storage unavailable"}
        doc = db.applications.find_one({"_id": ObjectId(grant["application"]["id"])})
        assert "resume" not in doc and doc["_upload"]["state"] == "awaiting_upload"



def test_expired_credentials_are_refused_through_the_composed_store(mongo, stub_s3):
    settings = s3_settings()
    data = make_pdf(["Synthetic resume for runtime wiring"])
    with TestClient(create_app(settings)) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        target = initiate(client, grant, data).json()
        stub_s3.put(target["object_key"], data)
        app_id = ObjectId(grant["application"]["id"])
        past = datetime.now(UTC) - timedelta(seconds=1)

        db.applications.update_one({"_id": app_id}, {"$set": {"_upload.completion_expires_at": past}})
        assert complete(client, grant, target).status_code == 401

        db.applications.update_one({"_id": app_id}, {"$set": {"_upload_secret_expires_at": past}})
        signed = len(stub_s3.presigned)
        assert initiate(client, grant, data).status_code == 401
        assert len(stub_s3.presigned) == signed
        assert "resume" not in db.applications.find_one({"_id": app_id})


def test_replayed_credentials_after_acceptance_create_no_second_intent(mongo, stub_s3):
    settings = s3_settings()
    data = make_pdf(["Synthetic resume for runtime wiring"])
    with TestClient(create_app(settings)) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        target = initiate(client, grant, data).json()
        stub_s3.put(target["object_key"], data)
        assert complete(client, grant, target).status_code == 202
        signed = len(stub_s3.presigned)
        assert initiate(client, grant, data).status_code == 409
        assert len(stub_s3.presigned) == signed
        doc = db.applications.find_one({"_id": ObjectId(grant["application"]["id"])})
        assert doc["_upload_attempts"] == 1


def test_reinitiation_retires_the_rejected_intent_and_caps_issuances(mongo, stub_s3):
    settings = s3_settings()
    data = make_pdf(["Synthetic resume for runtime wiring"])
    with TestClient(create_app(settings)) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        first = initiate(client, grant, SYNTHETIC_PDF).json()
        rejected_version = stub_s3.put(first["object_key"], SYNTHETIC_PDF + b"tampered")
        assert complete(client, grant, first).status_code == 422

        second = initiate(client, grant, data).json()
        assert second["object_key"] != first["object_key"]
        # The replaced completion token no longer authorizes anything.
        assert complete(client, grant, first).status_code == 401
        third = initiate(client, grant, data)
        assert third.status_code == 201
        # Three committed issuances (#82); the fourth is refused before signing.
        signed = len(stub_s3.presigned)
        assert initiate(client, grant, data).status_code == 429
        assert len(stub_s3.presigned) == signed

        version = stub_s3.put(third.json()["object_key"], data)
        assert complete(client, grant, third.json()).status_code == 202
        doc = db.applications.find_one({"_id": ObjectId(grant["application"]["id"])})
        assert doc["resume"]["object_version"] == version
        retired = doc["_retired_uploads"]
        assert [item["object_key"] for item in retired] == [first["object_key"], second["object_key"]]
        assert retired[0]["rejected_version"] == rejected_version


def test_database_failure_at_completion_is_safe_and_retryable(mongo, stub_s3, monkeypatch):
    settings = s3_settings()
    data = make_pdf(["Synthetic resume for runtime wiring"])
    with TestClient(create_app(settings), raise_server_exceptions=False) as client:
        db = mongo[settings.mongodb_database]
        grant = submit(client, published_job(db)).json()
        target = initiate(client, grant, data).json()
        version = stub_s3.put(target["object_key"], data)

        def unavailable(*args, **kwargs):
            raise ServerSelectionTimeoutError("synthetic driver detail that must not leak")

        with monkeypatch.context() as patch:
            patch.setattr(mongomock.collection.Collection, "find_one_and_update", unavailable)
            response = complete(client, grant, target)
        assert response.status_code == 503
        assert response.json() == {"detail": "Database unavailable"}
        app_id = ObjectId(grant["application"]["id"])
        assert "resume" not in db.applications.find_one({"_id": app_id})

        # The same completion token succeeds once the database recovers.
        assert complete(client, grant, target).status_code == 202
        assert db.applications.find_one({"_id": app_id})["resume"]["object_version"] == version


def _refuse_network(*args, **kwargs):
    raise AssertionError("An offline S3 test attempted network access")


@pytest.fixture
def isolated_aws_environment(monkeypatch, tmp_path):
    """Detach the SDK from host AWS configuration and refuse all network access."""

    for name in list(os.environ):
        if name.startswith(("AWS_", "BOTO_")):
            monkeypatch.delenv(name)
    monkeypatch.setenv("AWS_CONFIG_FILE", str(tmp_path / "absent-config"))
    monkeypatch.setenv("AWS_SHARED_CREDENTIALS_FILE", str(tmp_path / "absent-credentials"))
    monkeypatch.setenv("AWS_EC2_METADATA_DISABLED", "true")
    monkeypatch.setattr(socket, "create_connection", _refuse_network)
    monkeypatch.setattr(socket, "getaddrinfo", _refuse_network)
    monkeypatch.setattr(socket.socket, "connect", _refuse_network)


def test_real_sdk_composition_is_offline_and_regional(mongo, isolated_aws_environment):
    pytest.importorskip("boto3")
    with TestClient(create_app(s3_settings())) as client:
        store = client.app.state.resume_store
        assert isinstance(store, S3ResumeStore)
        assert store.bucket == SYNTHETIC_BUCKET
        assert store.client.meta.region_name == SYNTHETIC_REGION


def test_local_mongo_s3_composition_persists_exact_version(stub_s3):
    """Opt-in: the composed adapter against an isolated, localhost-only MongoDB."""

    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if (
        parsed.scheme != "mongodb"
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.username or parsed.password or parsed.query or parsed.fragment
        or parsed.path not in {"", "/"}
    ):
        pytest.fail("Integration test requires an unauthenticated localhost-only MongoDB URI")

    settings = s3_settings(
        mongodb_uri=SecretStr(uri),
        mongodb_database="hiretrack_synthetic_s3_wiring_" + secrets.token_hex(8),
    )
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    data = make_pdf(["Synthetic resume for runtime wiring"])
    try:
        mongo.admin.command("ping")
        db = mongo[settings.mongodb_database]
        with TestClient(create_app(settings)) as client:
            assert isinstance(client.app.state.resume_store, S3ResumeStore)
            grant = submit(client, published_job(db)).json()
            target = initiate(client, grant, data).json()
            version = stub_s3.put(target["object_key"], data)
            assert complete(client, grant, target).status_code == 202
        # A restarted API reads the same durable state and stays idempotent.
        with TestClient(create_app(settings)) as client:
            assert complete(client, grant, target).status_code == 202
        doc = db.applications.find_one({"_id": ObjectId(grant["application"]["id"])})
        assert doc["resume"]["object_version"] == version
        assert doc["resume"]["processing_status"] == "pending"
        assert doc["_upload"]["state"] == "accepted"
    finally:
        mongo.close()  # Retain the isolated synthetic database; no implicit deletion.
