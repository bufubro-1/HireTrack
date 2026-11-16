"""Connection-free isolation checks for the DEL-09-02 MongoDB helper (#105)."""

from unittest.mock import Mock

import pytest

from tests import test_del0902_candidate_mongodb as acceptance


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

    with acceptance.candidate_database() as (settings, db):
        assert db is database
        assert settings.mongodb_uri.get_secret_value() == uri
        assert settings.mongodb_database.startswith("hiretrack_synthetic_del0902_")
        mongo.__getitem__.assert_called_once_with(settings.mongodb_database)
        mongo.admin.command.assert_called_once_with("ping")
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
