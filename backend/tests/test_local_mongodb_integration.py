"""Opt-in integration test against an isolated localhost MongoDB instance."""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from urllib.parse import urlsplit

import bcrypt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.config import Settings
from app.main import create_app
from app.runtime_indexes import prepare_candidate_indexes
from tests.application_support import staff_headers, synthetic_settings
from tests.workflow_support import operation, ratings


def _bootstrap_database():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if (
        parsed.scheme != "mongodb"
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.username or parsed.password or parsed.query
        or parsed.path not in {"", "/"}
    ):
        pytest.fail("Bootstrap integration requires an unauthenticated localhost-only MongoDB URI")
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    return mongo, mongo["hiretrack_synthetic_bootstrap_" + secrets.token_hex(8)]


def test_local_mongo_bootstrap_concurrent_provisioning_and_login():
    from threading import Barrier
    from app.bootstrap_admin import BootstrapConflict, provision_administrator

    mongo, db = _bootstrap_database()
    barrier = Barrier(4)

    def provision(index):
        barrier.wait(timeout=10)
        try:
            provision_administrator(db, email=f"synthetic-admin-{index}@example.com", display_name="Synthetic Administrator", password="synthetic-password-123")
            return "created"
        except BootstrapConflict:
            return "refused"

    try:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(provision, range(4)))
        assert results.count("created") == 1
        assert results.count("refused") == 3
        assert db.internal_users.count_documents({}) == 1
        stored = db.internal_users.find_one()
        settings = Settings(_env_file=None, mongodb_uri=SecretStr(os.environ["HIRETRACK_TEST_MONGO_URI"]), mongodb_database=db.name, jwt_secret=SecretStr(secrets.token_urlsafe(48)))
        for _ in range(2):
            with TestClient(create_app(settings)) as client:
                login = client.post("/v1/auth/login", json={"email": stored["email"], "password": "synthetic-password-123"})
                assert login.status_code == 200
                headers = {"Authorization": "Bearer " + login.json()["access_token"]}
                assert client.get("/v1/roles", headers=headers).status_code == 200
        assert db.internal_users.find_one() == stored
    finally:
        mongo.close()


def test_local_mongo_bootstrap_duplicate_data_and_incompatible_indexes():
    from app.user_identity import UserDataConflict, UserIndexError, prepare_user_indexes, verify_user_indexes
    from pymongo.errors import DuplicateKeyError

    mongo, db = _bootstrap_database()
    try:
        duplicate = db.duplicate_users
        duplicate.insert_many([{"email": "duplicate@example.com"}, {"email": "duplicate@example.com"}])
        with pytest.raises(UserDataConflict):
            prepare_user_indexes(duplicate)
        assert duplicate.count_documents({}) == 2
        assert "uq_internal_users_email" not in duplicate.index_information()

        incompatible = db.incompatible_users
        incompatible.create_index("email", name="uq_internal_users_email", unique=True, collation={"locale": "en", "strength": 2})
        with pytest.raises(UserIndexError):
            prepare_user_indexes(incompatible)
        assert incompatible.count_documents({}) == 0

        ready = db.internal_users
        prepare_user_indexes(ready)
        prepare_user_indexes(ready)
        verify_user_indexes(ready)
        ready.insert_one({"email": "unique@example.com"})
        with pytest.raises(DuplicateKeyError):
            ready.insert_one({"email": "unique@example.com"})
        assert ready.count_documents({}) == 1
    finally:
        mongo.close()


def test_local_mongo_login_and_read_survive_app_restart():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if (
        parsed.scheme != "mongodb"
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.path not in {"", "/"}
    ):
        pytest.fail(
            "Integration test requires an unauthenticated localhost-only MongoDB URI"
        )

    db_name = "hiretrack_synthetic_" + secrets.token_hex(8)
    password = "synthetic-password-123"
    settings = Settings(
        mongodb_uri=SecretStr(uri),
        mongodb_database=db_name,
        jwt_secret=SecretStr(secrets.token_urlsafe(48)),
    )
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000)
    try:
        mongo.admin.command("ping")
        db = mongo[db_name]
        db.internal_users.insert_one(
            {
                "email": "recruiter@example.com",
                "password_hash": bcrypt.hashpw(
                    password.encode(), bcrypt.gensalt(rounds=4)
                ).decode(),
                "roles": ["recruiter"],
                "active": True,
            }
        )
        db.job_requisitions.insert_one(
            {
                "title": "Synthetic backend role",
                "description": "A synthetic role for integration tests.",
                "location": "Remote",
                "employment_type": "Full-time",
                "qualifications": {"required": ["Python"]},
                "status": "draft",
                "created_at": datetime.now(UTC),
                "updated_at": datetime.now(UTC),
            }
        )
        with TestClient(create_app(settings)) as client:
            assert client.get("/v1/health").json()["database"]["status"] == "connected"
            assert client.get("/v1/requisitions").status_code == 401
            response = client.post(
                "/v1/auth/login",
                json={"email": "recruiter@example.com", "password": password},
            )
            assert response.status_code == 200
            headers = {"Authorization": "Bearer " + response.json()["access_token"]}
            assert (
                client.get("/v1/requisitions", headers=headers).json()["items"][0][
                    "title"
                ]
                == "Synthetic backend role"
            )
            payload = {
                "title": "Synthetic created role",
                "description": "A synthetic job description for testing.",
                "location": "Remote",
                "employment_type": "Full-time",
                "qualifications": {"required": ["Python"], "preferred": []},
            }
            created = client.post("/v1/requisitions", json=payload, headers=headers)
            assert created.status_code == 201 and created.json()["status"] == "draft"
            assert client.get("/v1/jobs").json()["items"] == []
            published = client.post(
                f"/v1/requisitions/{created.json()['id']}/publish", headers=headers
            )
            assert (
                published.status_code == 200
                and published.json()["status"] == "published"
            )
            assert (
                datetime.fromisoformat(published.json()["updated_at"]).tzinfo
                is not None
            )
            assert [
                item["title"] for item in client.get("/v1/jobs").json()["items"]
            ] == ["Synthetic created role"]
        with TestClient(create_app(settings)) as client:
            titles = {
                item["title"]
                for item in client.get("/v1/requisitions", headers=headers).json()[
                    "items"
                ]
            }
            assert (
                "Synthetic backend role" in titles
                and "Synthetic created role" in titles
            )
            stored = db.job_requisitions.find_one({"title": "Synthetic created role"})
            assert stored["_audit"][0]["action"] == "requisition.created"
            assert stored["_audit"][1]["action"] == "requisition.published"
    finally:
        mongo.close()


def test_del04_local_mongo_replay_scorecard_history_and_restart():
    """Real MongoDB verifies CAS/replay persistence beyond the in-memory double."""
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if (
        parsed.scheme != "mongodb"
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.path not in {"", "/"}
    ):
        pytest.fail(
            "Integration test requires an unauthenticated localhost-only MongoDB URI"
        )
    db_name = "hiretrack_synthetic_del04_" + secrets.token_hex(8)
    settings = synthetic_settings(mongodb_uri=SecretStr(uri), mongodb_database=db_name)
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    try:
        mongo.admin.command("ping")
        db = mongo[db_name]
        recruiter, _ = staff_headers(db)
        interviewer, interviewer_id = staff_headers(db, "interviewer")
        manager, manager_id = staff_headers(db, "hiring_manager")
        now = datetime.now(UTC)
        job_id = db.job_requisitions.insert_one(
            {"status": "published", "title": "Synthetic DEL-04 role"}
        ).inserted_id
        app_id = db.applications.insert_one(
            {
                "job_id": job_id,
                "candidate": {
                    "full_name": "Synthetic Applicant",
                    "email": "synthetic@example.test",
                },
                "state": "Applied",
                "created_at": now,
                "updated_at": now,
            }
        ).inserted_id
        root = f"/v1/applications/{app_id}"
        transition_body = operation(expected_state="Applied", target_state="Screened")
        with TestClient(create_app(settings)) as client:
            assert (
                client.put(
                    f"/v1/requisitions/{job_id}/responsible-managers",
                    headers=recruiter,
                    json=operation(manager_ids=[str(manager_id)]),
                ).status_code
                == 200
            )
            with ThreadPoolExecutor(max_workers=4) as pool:
                statuses = list(
                    pool.map(
                        lambda _: (
                            client.post(
                                root + "/transitions",
                                headers=manager,
                                json=transition_body,
                            ).status_code
                        ),
                        range(8),
                    )
                )
            assert statuses == [200] * 8
            assert (
                client.post(
                    root + "/transitions",
                    headers=manager,
                    json=operation(
                        1, expected_state="Screened", target_state="Technical Interview"
                    ),
                ).status_code
                == 200
            )
            assert (
                client.put(
                    root + "/interviewers",
                    headers=recruiter,
                    json=operation(2, interviewer_ids=[str(interviewer_id)]),
                ).status_code
                == 200
            )
            created = client.post(
                root + "/scorecards",
                headers=interviewer,
                json=operation(3, criteria=ratings()),
            )
            assert created.status_code == 201
            card_id = created.json()["id"]
            submit_body = operation(4)
            with ThreadPoolExecutor(max_workers=4) as pool:
                statuses = list(
                    pool.map(
                        lambda _: (
                            client.post(
                                root + f"/scorecards/{card_id}/submit",
                                headers=interviewer,
                                json=submit_body,
                            ).status_code
                        ),
                        range(8),
                    )
                )
            assert statuses == [200] * 8
        with TestClient(create_app(settings)) as restarted:
            replayed = restarted.post(
                root + "/transitions", headers=manager, json=transition_body
            )
            assert (
                replayed.status_code == 200
                and replayed.json()["workflow_revision"] == 1
            )
            assert replayed.json()["state"] == "Screened"
            reopened = restarted.post(
                root + f"/scorecards/{card_id}/reopen",
                headers=recruiter,
                json=operation(5),
            )
            assert reopened.status_code == 201
            items = restarted.get(root + "/scorecards", headers=interviewer).json()[
                "items"
            ]
            assert (
                len(items) == 2
                and items[0]["status"] == "submitted"
                and items[1]["status"] == "draft"
            )
            assert items[1]["previous_version_id"] == items[0]["id"]
            assert items[0]["criteria"] == ratings()
            saved = db.applications.find_one({"_id": app_id})
            assert (
                saved["workflow_revision"] == 6
                and saved["state"] == "Technical Interview"
            )
            assert len(saved["_transitions"]) == len(saved["_notification_events"]) == 2
            assert len(saved["_workflow_operations"]) == len(saved["_audit"]) == 6
    finally:
        mongo.close()


def test_local_mongo_candidate_exchange_is_atomic_and_survives_restart():
    from concurrent.futures import ThreadPoolExecutor
    from bson import ObjectId
    from tests.candidate_access_support import (
        CaptureCodeSender, candidate_settings, candidate_view, exchange_code, request_code,
    )

    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if (parsed.scheme != "mongodb" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
            or parsed.username or parsed.password or parsed.query or parsed.path not in {"", "/"}):
        pytest.fail("Integration test requires an unauthenticated localhost-only MongoDB URI")
    settings = candidate_settings(mongodb_uri=SecretStr(uri), mongodb_database="hiretrack_synthetic_del05_" + secrets.token_hex(8))
    sender = CaptureCodeSender()
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000)
    try:
        mongo.admin.command("ping")
        db = mongo[settings.mongodb_database]
        prepare_candidate_indexes(db)
        now = datetime.now(UTC)
        application_id = str(db.applications.insert_one({
            "job_id": ObjectId(), "state": "Applied", "created_at": now,
            "candidate": {"email": "synthetic@example.com", "full_name": "Synthetic Candidate"},
        }).inserted_id)
        with TestClient(create_app(settings, candidate_code_sender=sender)) as client:
            assert request_code(client, application_id).status_code == 202
            code = sender.messages[-1][1]
            with ThreadPoolExecutor(max_workers=6) as executor:
                results = list(executor.map(lambda _: exchange_code(client, application_id, code), range(6)))
            statuses = [result.status_code for result in results]
            assert statuses.count(200) == 1 and statuses.count(401) == 5
            token = next(result.json()["access_token"] for result in results if result.status_code == 200)
        with TestClient(create_app(settings, candidate_code_sender=sender)) as client:
            assert candidate_view(client, application_id, token).status_code == 200
            assert exchange_code(client, application_id, code).status_code == 401
            assert request_code(client, application_id).status_code == 202
            message_count = len(sender.messages)
            assert message_count == 1  # Restart does not reset the shared cooldown.
        assert db.applications.find_one()["state"] == "Applied"
    finally:
        mongo.close()  # Retain the isolated synthetic database; no implicit deletion.
