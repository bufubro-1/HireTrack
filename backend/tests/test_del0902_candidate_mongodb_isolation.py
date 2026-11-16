"""Connection-free isolation checks for the DEL-09-02 MongoDB helper (#105)."""

from unittest.mock import Mock

import mongomock
import pytest
from fastapi.testclient import TestClient

from app import main
from tests import test_del0902_candidate_mongodb as acceptance
from tests.candidate_access_support import CaptureCodeSender


@pytest.mark.parametrize("uri", [
    "mongodb://127.0.0.1:27017,remote.example.test:27017",
    "mongodb://localhost:27017,remote.example.test:27017",
    "mongodb://[::1]:27017,remote.example.test:27017",
    "mongodb://remote.example.test:27017,127.0.0.1:27017",
    "mongodb://127.0.0.1:27017,127.0.0.1:27018",
    "mongodb://remote.example.test:27017",
    "mongodb+srv://localhost",
    "mongodb://synthetic:synthetic@localhost:27017",
    "mongodb://localhost:27017/synthetic",
    "mongodb://localhost:27017/?replicaSet=synthetic",
    "mongodb://localhost:27017/#synthetic",
])
def test_candidate_database_rejects_unsafe_uri_before_clients(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    mongo_client = Mock(side_effect=AssertionError("MongoClient must not be constructed"))
    api_factory = Mock(side_effect=AssertionError("API client must not be constructed"))
    monkeypatch.setattr(acceptance, "MongoClient", mongo_client)
    monkeypatch.setattr(acceptance, "create_app", api_factory)

    with pytest.raises(pytest.fail.Exception, match="unauthenticated localhost MongoDB"):
        with acceptance.candidate_database() as (settings, _):
            acceptance.create_app(settings)

    mongo_client.assert_not_called()
    api_factory.assert_not_called()


@pytest.mark.parametrize("uri", [
    "mongodb://localhost",
    "mongodb://localhost:27017/",
    "mongodb://127.0.0.1:27017",
    "mongodb://127.0.0.1:27018/",
    "mongodb://[::1]",
    "mongodb://[::1]:27017/",
])
def test_candidate_database_preserves_single_loopback_execution(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    mongo = Mock()
    database = object()
    mongo.__getitem__ = Mock(return_value=database)
    mongo_client = Mock(return_value=mongo)
    monkeypatch.setattr(acceptance, "MongoClient", mongo_client)
    prepare_indexes = Mock()
    monkeypatch.setattr(acceptance, "prepare_candidate_indexes", prepare_indexes)

    with acceptance.candidate_database() as (settings, db):
        assert db is database
        assert settings.mongodb_uri.get_secret_value() == uri
        assert settings.mongodb_database.startswith("hiretrack_synthetic_del0902_")
        mongo.__getitem__.assert_called_once_with(settings.mongodb_database)
        mongo.admin.command.assert_called_once_with("ping")
        prepare_indexes.assert_called_once_with(database)
        mongo.close.assert_not_called()

    mongo_client.assert_called_once_with(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    mongo.close.assert_called_once_with()


def test_candidate_database_skips_without_opt_in_before_client(monkeypatch):
    monkeypatch.delenv("HIRETRACK_TEST_MONGO_URI", raising=False)
    mongo_client = Mock(side_effect=AssertionError("MongoClient must not be constructed"))
    monkeypatch.setattr(acceptance, "MongoClient", mongo_client)

    with pytest.raises(pytest.skip.Exception, match="Set HIRETRACK_TEST_MONGO_URI"):
        with acceptance.candidate_database():
            pytest.fail("An explicit local MongoDB opt-in is required")

    mongo_client.assert_not_called()


def test_candidate_database_prepares_required_indexes_before_yield(monkeypatch):
    from app.runtime_indexes import verify_candidate_indexes

    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", "mongodb://127.0.0.1:27017")
    mongo = mongomock.MongoClient(tz_aware=True)
    monkeypatch.setattr(acceptance, "MongoClient", lambda *args, **kwargs: mongo)

    with acceptance.candidate_database() as (settings, database):
        assert database.name == settings.mongodb_database
        verify_candidate_indexes(database)
        assert database.candidate_access.count_documents({}) == 0
        assert database.candidate_access_limits.count_documents({}) == 0
        assert database.applications.count_documents({}) == 0


@pytest.mark.parametrize("ambient_s3", [
    pytest.param({}, id="absent"),
    pytest.param({"S3_REGION": "eu-north-1"}, id="region-only"),
    pytest.param({"S3_RESUME_BUCKET": "synthetic-unrelated-bucket"}, id="bucket-only"),
    pytest.param({
        "S3_REGION": "eu-north-1",
        "S3_RESUME_BUCKET": "synthetic-unrelated-bucket",
    }, id="complete"),
])
def test_candidate_database_never_constructs_ambient_s3(monkeypatch, ambient_s3):
    """Candidate persistence checks must not activate an unrelated AWS provider."""
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", "mongodb://127.0.0.1:27017")
    for name in ("S3_REGION", "S3_RESUME_BUCKET"):
        monkeypatch.delenv(name, raising=False)
    for name, value in ambient_s3.items():
        monkeypatch.setenv(name, value)

    # Block both database construction boundaries before entering the helper.
    mongo = mongomock.MongoClient(tz_aware=True)
    monkeypatch.setattr(acceptance, "MongoClient", lambda *args, **kwargs: mongo)
    monkeypatch.setattr(main, "MongoClient", lambda *args, **kwargs: mongo)
    sdk_factory = Mock(side_effect=AssertionError("No live S3 factory is allowed"))
    monkeypatch.setattr(main, "build_s3_client", sdk_factory)
    sender = CaptureCodeSender()

    with acceptance.candidate_database() as (settings, database):
        with TestClient(acceptance.create_app(settings, candidate_code_sender=sender)) as client:
            assert client.app.state.mongo_database is database
            assert client.app.state.candidate_code_sender is sender
            assert client.app.state.resume_store is None

    # Startup catches provider exceptions, so a sentinel exception alone is insufficient.
    sdk_factory.assert_not_called()
    assert settings.s3_region is None
    assert settings.s3_resume_bucket is None
