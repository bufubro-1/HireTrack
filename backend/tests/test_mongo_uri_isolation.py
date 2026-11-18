"""Connection-free checks for the opt-in local MongoDB URI guard (#86 / #138)."""

import pytest

from tests import mongo_isolation
from tests.mongo_isolation import require_isolated_local_mongo_uri


@pytest.fixture(autouse=True)
def forbid_mongo_clients(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("the URI guard must not construct a MongoClient")

    monkeypatch.setattr("pymongo.MongoClient", refuse)
    monkeypatch.setattr("pymongo.mongo_client.MongoClient", refuse)


@pytest.mark.parametrize(
    "uri",
    [
        "mongodb://127.0.0.1:27017,remote.example.test:27017",
        "mongodb://remote.example.test:27017,127.0.0.1:27017",
        "mongodb://127.0.0.1:27017,localhost:27018",
        "mongodb://remote.example.test:27017",
        "mongodb://user:secret@127.0.0.1:27017",
        "mongodb://127.0.0.1:27017/?replicaSet=rs0",
        "mongodb://127.0.0.1:27017/hiretrack",
        "mongodb://127.0.0.1:27017/#fragment",
        "mongodb+srv://cluster.example.test",
        "http://127.0.0.1:27017",
        "mongodb://%2Ftmp%2Fmongodb-27017.sock",
        "mongodb://127.0.0.1:99999",
        "",
    ],
)
def test_guard_rejects_non_isolated_uris_without_connecting(uri):
    with pytest.raises(pytest.fail.Exception, match="unauthenticated localhost-only"):
        require_isolated_local_mongo_uri(uri)


@pytest.mark.parametrize(
    "uri",
    [
        "mongodb://127.0.0.1:27017",
        "mongodb://127.0.0.1",
        "mongodb://localhost:27017/",
        "mongodb://[::1]:27017",
    ],
)
def test_guard_accepts_single_loopback_seed(uri):
    require_isolated_local_mongo_uri(uri)


def test_guard_does_not_resolve_or_connect(monkeypatch):
    def refuse_dns(*_args, **_kwargs):
        raise AssertionError("the URI guard must not perform name resolution")

    monkeypatch.setattr("socket.getaddrinfo", refuse_dns)
    with pytest.raises(pytest.fail.Exception):
        require_isolated_local_mongo_uri("mongodb://127.0.0.1:27017,remote.example.test:27017")
    require_isolated_local_mongo_uri("mongodb://localhost:27017")


def test_application_list_integration_uses_the_guard_before_any_client():
    from tests import test_local_application_list_mongodb_integration as integration

    assert integration.require_isolated_local_mongo_uri is mongo_isolation.require_isolated_local_mongo_uri


def test_application_list_integration_rejects_mixed_seed_before_clients(monkeypatch):
    from tests import test_local_application_list_mongodb_integration as integration

    def refuse(*_args, **_kwargs):
        raise AssertionError("no client may be built for a rejected URI")

    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", "mongodb://127.0.0.1:27017,remote.example.test:27017")
    monkeypatch.setattr(integration, "MongoClient", refuse)
    monkeypatch.setattr(integration, "create_app", refuse)
    monkeypatch.setattr(integration, "synthetic_settings", refuse)
    with pytest.raises(pytest.fail.Exception, match="unauthenticated localhost-only"):
        integration.test_local_mongo_application_list_scope_filters_and_pages()


def test_application_list_integration_still_skips_without_uri(monkeypatch):
    from tests import test_local_application_list_mongodb_integration as integration

    monkeypatch.delenv("HIRETRACK_TEST_MONGO_URI", raising=False)
    with pytest.raises(pytest.skip.Exception):
        integration.test_local_mongo_application_list_scope_filters_and_pages()
