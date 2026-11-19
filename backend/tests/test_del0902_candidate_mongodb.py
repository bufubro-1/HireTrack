"""Independent DEL-09-02 acceptance against an opt-in local MongoDB only."""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from itertools import count
from threading import Barrier

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.main import create_app
from app.runtime_indexes import prepare_candidate_indexes
from tests.candidate_access_support import (
    CaptureCodeSender,
    candidate_settings,
    candidate_view,
    exchange_code,
    request_code,
)
from tests.mongo_isolation import require_isolated_local_mongo_uri


@contextmanager
def candidate_database():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    require_isolated_local_mongo_uri(uri)
    if "?" in uri:
        pytest.fail("Independent acceptance requires unauthenticated localhost MongoDB without options")
    # Both this client and the API clients use the same pinned fixture URI.
    direct_uri = f"{uri.rstrip('/')}/?directConnection=true"
    settings = candidate_settings(
        mongodb_uri=SecretStr(direct_uri),
        mongodb_database="hiretrack_synthetic_del0902_" + secrets.token_hex(8),
        s3_region=None,
        s3_resume_bucket=None,
    )
    mongo = MongoClient(direct_uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    try:
        hello = mongo.admin.command("hello")
        if (
            hello.get("isWritablePrimary") is not True
            or "setName" in hello
            or hello.get("isreplicaset")
            or hello.get("msg") == "isdbgrid"
            or "serviceId" in hello
        ):
            pytest.fail("Independent acceptance requires a writable standalone MongoDB server")
        database = mongo[settings.mongodb_database]
        prepare_candidate_indexes(database)
        yield settings, database
    finally:
        mongo.close()  # Keep the randomly named synthetic database for inspection.


def seed_application(db, now):
    record = {
        "_id": ObjectId(), "job_id": ObjectId(), "state": "Applied",
        "created_at": now, "updated_at": now,
        "candidate": {"email": "synthetic@example.com", "full_name": "Synthetic QA"},
        "_audit": [{"reason": "Synthetic private decision rationale"}],
        "scorecards": [{"justification": "Synthetic private interview feedback"}],
    }
    db.applications.insert_one(record)
    return record


def test_shared_candidate_limits_supersession_and_fixed_sessions(monkeypatch, caplog):
    """Two API instances share reservations; restarts/read activity extend no grant."""
    from app import candidate_access

    now = datetime.now(UTC).replace(microsecond=0)
    start = now
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    codes = count(73190528)
    monkeypatch.setattr(candidate_access.secrets, "randbelow", lambda _: next(codes))
    sender = CaptureCodeSender()
    with candidate_database() as (settings, db):
        original = seed_application(db, now)
        other = seed_application(db, now)
        application_id = str(original["_id"])
        with (
            TestClient(create_app(settings, candidate_code_sender=sender)) as first,
            TestClient(create_app(settings, candidate_code_sender=sender)) as second,
        ):
            accepted = request_code(first, application_id)
            assert accepted.status_code == 202 and accepted.content == b""
            assert accepted.headers["cache-control"] == "no-store"
            first_code = sender.messages[-1][1]
            token = exchange_code(first, application_id, first_code).json()["access_token"]
            # A separate app must observe the same cooldown without matching disclosure.
            assert request_code(second, application_id).status_code == 202
            assert len(sender.messages) == 1
            now = start + timedelta(seconds=60)
            request_code(second, application_id)
            superseded_code = sender.messages[-1][1]
            now = start + timedelta(seconds=120)
            request_code(first, application_id)
            latest_code = sender.messages[-1][1]
            assert len(sender.messages) == 3
            assert exchange_code(second, application_id, superseded_code).status_code == 401
            assert candidate_view(second, application_id, token).status_code == 200
            assert candidate_view(second, str(other["_id"]), token).status_code == 404
            now = start + timedelta(seconds=180)
            assert request_code(second, application_id).status_code == 202
            assert len(sender.messages) == 3  # Shared three-in-900-seconds budget.

        with TestClient(create_app(settings, candidate_code_sender=sender)) as restarted:
            now = start + timedelta(seconds=719)
            exchanged = exchange_code(restarted, application_id, latest_code)
            assert exchanged.status_code == 200  # Latest code is 599 seconds old.
            later_token = exchanged.json()["access_token"]
            assert exchange_code(restarted, application_id, latest_code).status_code == 401
            now = start + timedelta(seconds=899)
            view = candidate_view(restarted, application_id, token)
            assert view.status_code == 200
            assert set(view.json()) == {"id", "job_id", "state", "created_at", "updated_at"}
            now = start + timedelta(seconds=900)
            assert candidate_view(restarted, application_id, token).status_code == 401
            assert candidate_view(restarted, application_id, later_token).status_code == 200
            now = start + timedelta(seconds=1618)
            assert candidate_view(restarted, application_id, later_token).status_code == 200
            now = start + timedelta(seconds=1619)
            assert candidate_view(restarted, application_id, later_token).status_code == 401

        assert db.applications.find_one({"_id": original["_id"]}) == original
        assert db.applications.find_one({"_id": other["_id"]}) == other
        metadata = repr(list(db.candidate_access.find()) + list(db.candidate_access_limits.find()))
        for credential in (first_code, superseded_code, latest_code, token, later_token):
            assert credential not in metadata and credential not in caplog.text
        assert "synthetic@example.com" not in metadata


def test_failed_candidate_attempt_budget_survives_api_restart(monkeypatch):
    from app import candidate_access

    now = datetime.now(UTC).replace(microsecond=0)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    sender = CaptureCodeSender()
    with candidate_database() as (settings, db):
        original = seed_application(db, now)
        application_id = str(original["_id"])
        with TestClient(create_app(settings, candidate_code_sender=sender)) as first:
            request_code(first, application_id)
            code = sender.messages[-1][1]
            for _ in range(3):
                assert exchange_code(first, application_id, "incorrect").status_code == 401
        with TestClient(create_app(settings, candidate_code_sender=sender)) as restarted:
            for _ in range(2):
                assert exchange_code(restarted, application_id, "incorrect").status_code == 401
            assert exchange_code(restarted, application_id, code).status_code == 401
        stored = db.candidate_access.find_one({"_id": original["_id"]})
        assert stored["challenge"]["failed_attempts"] == 5
        assert stored["sessions"] == []
        assert db.applications.find_one({"_id": original["_id"]}) == original


def test_simultaneous_candidate_exchange_across_api_instances_issues_one_session(monkeypatch):
    """Both API instances read the same valid challenge before either can consume it."""
    from app import candidate_access

    sender = CaptureCodeSender()
    with candidate_database() as (settings, db):
        original = seed_application(db, datetime.now(UTC).replace(microsecond=0))
        application_id = str(original["_id"])
        with (
            TestClient(create_app(settings, candidate_code_sender=sender)) as first,
            TestClient(create_app(settings, candidate_code_sender=sender)) as second,
        ):
            assert request_code(first, application_id).status_code == 202
            assert len(sender.messages) == 1
            code = sender.messages[0][1]

            both_read = Barrier(2)
            real_code_hmac = candidate_access.code_hmac

            def wait_before_comparing(*args):
                both_read.wait(timeout=10)
                return real_code_hmac(*args)

            with monkeypatch.context() as race:
                race.setattr(candidate_access, "code_hmac", wait_before_comparing)
                with ThreadPoolExecutor(max_workers=2) as executor:
                    first_exchange = executor.submit(exchange_code, first, application_id, code)
                    second_exchange = executor.submit(exchange_code, second, application_id, code)
                    responses = [first_exchange.result(), second_exchange.result()]

            assert sorted(response.status_code for response in responses) == [200, 401]
            winner = next(response for response in responses if response.status_code == 200)
            token = winner.json()["access_token"]
            assert candidate_view(second, application_id, token).status_code == 200
            assert exchange_code(first, application_id, code).status_code == 401

        stored = db.candidate_access.find_one({"_id": original["_id"]})
        assert stored["challenge"]["consumed"] is True
        assert stored["challenge"]["failed_attempts"] == 0
        assert len(stored["sessions"]) == 1
        assert db.applications.find_one({"_id": original["_id"]}) == original
