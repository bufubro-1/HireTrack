"""Connection-free regressions for the opt-in acceptance database boundary."""

import pytest
from pymongo.uri_parser import parse_uri

from tests import test_del0902_candidate_mongodb as acceptance


@pytest.mark.parametrize("uri", [
    "mongodb://127.0.0.1:27017,remote.example.test:27017",
    "mongodb://localhost,127.0.0.1",
    "mongodb://remote.example.test",
    "mongodb://user:pass@localhost",
    "mongodb://localhost/database",
    "mongodb://localhost/?replicaSet=remote",
    "mongodb://localhost/?directConnection=false",
    "mongodb://localhost/#fragment",
    "mongodb+srv://localhost",
])
def test_unsafe_uri_rejected_before_clients(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    def forbidden(*args, **kwargs):
        raise AssertionError("Client constructed before URI rejection")
    monkeypatch.setattr(acceptance, "MongoClient", forbidden)
    monkeypatch.setattr(acceptance, "create_app", forbidden)
    with pytest.raises(pytest.fail.Exception, match="unauthenticated localhost"):
        with acceptance.candidate_database():
            pytest.fail("Unsafe URI reached database fixture")


@pytest.mark.parametrize("uri", [
    "mongodb://localhost", "mongodb://127.0.0.1:27017/", "mongodb://[::1]:27017",
])
def test_single_loopback_reaches_client_without_connection(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    class Validated(Exception):
        pass
    def client(actual, **kwargs):
        parsed = parse_uri(actual)
        assert parsed["nodelist"] == parse_uri(uri)["nodelist"]
        assert parsed["options"]["directConnection"] is True
        raise Validated
    monkeypatch.setattr(acceptance, "MongoClient", client)
    with pytest.raises(Validated):
        with acceptance.candidate_database():
            pytest.fail("Connection-free probe must stop at client construction")


def test_missing_opt_in_skips_before_client(monkeypatch):
    monkeypatch.delenv("HIRETRACK_TEST_MONGO_URI", raising=False)
    def forbidden(*args, **kwargs):
        raise AssertionError("Client constructed without opt-in")
    monkeypatch.setattr(acceptance, "MongoClient", forbidden)
    with pytest.raises(pytest.skip.Exception):
        with acceptance.candidate_database():
            pytest.fail("Missing opt-in reached database fixture")
