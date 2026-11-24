"""TDD requirements & concurrency tests for ADMIN-LIFECYCLE-01 (#96):
administrator-controlled internal account deactivation.

All identities and credentials are strictly synthetic fixtures.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
import os
from pathlib import Path
import secrets
from threading import Barrier
from urllib.parse import urlsplit

import bcrypt
from bson import ObjectId
from fastapi.testclient import TestClient
import mongomock
from pydantic import SecretStr
from pymongo import MongoClient
from pymongo.errors import OperationFailure
import pytest
import yaml

from app import recruitment
from app.audit_materializer import _SOURCES
from app.config import Settings
from app.main import create_app

SECRET = "synthetic-deactivation-signing-key-00000"
PASSWORD = "synthetic-password-123"


def _make_fixture(monkeypatch):
    mongo = mongomock.MongoClient()
    db = mongo["hiretrack_deactivate_test"]
    now = datetime.now(UTC)
    db.internal_users.create_index("email", unique=True, name="uq_internal_users_email")
    pw_hash = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()

    def add_user(email: str, roles: list[str], *, active: bool = True) -> ObjectId:
        return db.internal_users.insert_one(
            {
                "email": email,
                "display_name": f"Synthetic {email.split('@')[0]}",
                "password_hash": pw_hash,
                "roles": roles,
                "active": active,
                "created_at": now,
                "updated_at": now,
                "_audit": [
                    {
                        "id": ObjectId(),
                        "actor_type": "human_user",
                        "actor_id": str(ObjectId()),
                        "action": "user.created",
                        "occurred_at": now,
                    }
                ],
            }
        ).inserted_id

    ids = {
        "admin": add_user("admin@example.com", ["administrator"]),
        "admin2": add_user("admin2@example.com", ["administrator"]),
        "dual_admin": add_user("dual-admin@example.com", ["administrator", "recruiter"]),
        "recruiter": add_user("recruiter@example.com", ["recruiter"]),
        "hiring_manager": add_user("hm@example.com", ["hiring_manager"]),
        "interviewer": add_user("interviewer@example.com", ["interviewer"]),
    }

    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: mongo)
    app = create_app(
        Settings(
            mongodb_uri=SecretStr("mongodb://localhost"),
            mongodb_database="hiretrack_deactivate_test",
            jwt_secret=SecretStr(SECRET),
        )
    )
    return TestClient(app), db, ids


def _login(client: TestClient, email: str) -> dict[str, str]:
    res = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_deactivate_enforces_admin_only_authorization_and_404_for_missing(monkeypatch):
    client, db, ids = _make_fixture(monkeypatch)
    target = str(ids["recruiter"])
    with client:
        # Unauthenticated -> 401
        assert client.post(f"/v1/users/{target}/deactivate").status_code == 401

        # Non-admin roles -> 403
        for email in ("recruiter@example.com", "hm@example.com", "interviewer@example.com"):
            headers = _login(client, email)
            assert client.post(f"/v1/users/{target}/deactivate", headers=headers).status_code == 403

        admin_headers = _login(client, "admin@example.com")
        # Invalid & missing IDs -> 404
        assert client.post("/v1/users/not-an-id/deactivate", headers=admin_headers).status_code == 404
        assert client.post(f"/v1/users/{ObjectId()}/deactivate", headers=admin_headers).status_code == 404

        # Target remains untouched
        stored = db.internal_users.find_one({"_id": ids["recruiter"]})
        assert stored["active"] is True
        assert [e["action"] for e in stored["_audit"]] == ["user.created"]


def test_deactivate_staff_account_revokes_existing_token_and_is_idempotent(monkeypatch):
    client, db, ids = _make_fixture(monkeypatch)
    with client:
        admin_headers = _login(client, "admin@example.com")
        recruiter_headers = _login(client, "recruiter@example.com")
        assert client.get("/v1/auth/me", headers=recruiter_headers).status_code == 200

        # First deactivation succeeds and records exactly one audit entry
        res = client.post(f"/v1/users/{ids['recruiter']}/deactivate", headers=admin_headers)
        assert res.status_code == 200
        body = res.json()
        assert body["id"] == str(ids["recruiter"])
        assert body["active"] is False
        assert "password_hash" not in res.text
        assert "_audit" not in res.text

        stored = db.internal_users.find_one({"_id": ids["recruiter"]})
        assert stored["active"] is False
        deact_events = [e for e in stored["_audit"] if e["action"] == "user.deactivated"]
        assert len(deact_events) == 1
        assert deact_events[0]["actor_type"] == "human_user"
        assert deact_events[0]["actor_id"] == str(ids["admin"])

        # Existing token is rejected immediately on the next protected request, and login fails
        assert client.get("/v1/auth/me", headers=recruiter_headers).status_code == 401
        assert client.get("/v1/requisitions", headers=recruiter_headers).status_code == 401
        assert client.post("/v1/auth/login", json={"email": "recruiter@example.com", "password": PASSWORD}).status_code == 401

        # Repeat deactivation is idempotent and appends NO duplicate audit event
        repeat = client.post(f"/v1/users/{ids['recruiter']}/deactivate", headers=admin_headers)
        assert repeat.status_code == 200
        assert repeat.json()["active"] is False
        stored_after = db.internal_users.find_one({"_id": ids["recruiter"]})
        assert len([e for e in stored_after["_audit"] if e["action"] == "user.deactivated"]) == 1


def test_deactivate_refuses_self_and_administrator_accounts(monkeypatch):
    client, db, ids = _make_fixture(monkeypatch)
    with client:
        admin_headers = _login(client, "admin@example.com")

        # Self-deactivation refused with 409
        self_res = client.post(f"/v1/users/{ids['admin']}/deactivate", headers=admin_headers)
        assert self_res.status_code == 409
        assert db.internal_users.find_one({"_id": ids["admin"]})["active"] is True

        # Active administrator accounts (single-role or multi-role) are refused atomically with 409
        for key in ("admin2", "dual_admin"):
            res = client.post(f"/v1/users/{ids[key]}/deactivate", headers=admin_headers)
            assert res.status_code == 409
            stored = db.internal_users.find_one({"_id": ids[key]})
            assert stored["active"] is True
            assert [e["action"] for e in stored["_audit"]] == ["user.created"]

        assert db.internal_users.count_documents({"active": True, "roles": "administrator"}) == 3


def test_concurrent_independent_apps_cross_admin_and_faults_preserve_admins(monkeypatch):
    _, db, ids = _make_fixture(monkeypatch)
    assert not hasattr(recruitment, "_ADMIN_DEACTIVATE_LOCK")

    settings = Settings(
        mongodb_uri=SecretStr("mongodb://localhost"),
        mongodb_database="hiretrack_deactivate_test",
        jwt_secret=SecretStr(SECRET),
    )
    client_a = TestClient(create_app(settings))
    client_b = TestClient(create_app(settings))
    with client_a, client_b:
        headers_a = _login(client_a, "admin@example.com")
        headers_b = _login(client_b, "admin2@example.com")

        # 1. Independent-app concurrent cross-admin deactivation: both refused with 409, zero writes
        barrier = Barrier(2)

        def call_cross(client: TestClient, target_id: ObjectId, headers: dict[str, str]) -> int:
            barrier.wait(timeout=5)
            return client.post(f"/v1/users/{target_id}/deactivate", headers=headers).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            fut_a = pool.submit(call_cross, client_a, ids["admin2"], headers_a)
            fut_b = pool.submit(call_cross, client_b, ids["admin"], headers_b)
            assert [fut_a.result(), fut_b.result()] == [409, 409]

        assert db.internal_users.count_documents({"active": True, "roles": "administrator"}) == 3

        # 2. Concurrent role promotion right before find_one_and_update cannot deactivate a newly promoted admin
        original_fau = db.internal_users.find_one_and_update
        promoted = {"done": False}

        def promote_then_fau(filter_doc, update_doc, *args, **kwargs):
            if not promoted["done"] and filter_doc.get("_id") == ids["hiring_manager"]:
                promoted["done"] = True
                db.internal_users.update_one(
                    {"_id": ids["hiring_manager"]},
                    {"$set": {"roles": ["administrator", "hiring_manager"]}},
                )
            return original_fau(filter_doc, update_doc, *args, **kwargs)

        monkeypatch.setattr(db.internal_users, "find_one_and_update", promote_then_fau)
        race_res = client_a.post(f"/v1/users/{ids['hiring_manager']}/deactivate", headers=headers_a)
        monkeypatch.setattr(db.internal_users, "find_one_and_update", original_fau)
        assert race_res.status_code == 409
        hm_doc = db.internal_users.find_one({"_id": ids["hiring_manager"]})
        assert hm_doc["active"] is True
        assert [e["action"] for e in hm_doc["_audit"]] == ["user.created"]

        # 3. Database failure during fallback read after non-matching admin predicate returns 503 and leaves admins active
        original_find_one = db.internal_users.find_one

        def fail_on_target_read(filter_doc, *args, **kwargs):
            if filter_doc == {"_id": ids["admin2"]}:
                raise OperationFailure("synthetic database unavailability")
            return original_find_one(filter_doc, *args, **kwargs)

        monkeypatch.setattr(db.internal_users, "find_one", fail_on_target_read)
        fault_res = client_a.post(f"/v1/users/{ids['admin2']}/deactivate", headers=headers_a)
        monkeypatch.setattr(db.internal_users, "find_one", original_find_one)
        assert fault_res.status_code == 503
        assert db.internal_users.find_one({"_id": ids["admin2"]})["active"] is True
        assert db.internal_users.count_documents({"active": True, "roles": "administrator"}) == 4

        # 4. Independent-app concurrent staff deactivation is idempotent and appends exactly one audit event
        staff_barrier = Barrier(2)

        def call_staff(client: TestClient, headers: dict[str, str]) -> tuple[int, bool]:
            staff_barrier.wait(timeout=5)
            resp = client.post(f"/v1/users/{ids['recruiter']}/deactivate", headers=headers)
            return resp.status_code, resp.json()["active"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            r1 = pool.submit(call_staff, client_a, headers_a)
            r2 = pool.submit(call_staff, client_b, headers_b)
            assert r1.result() == (200, False)
            assert r2.result() == (200, False)

        recruiter_doc = db.internal_users.find_one({"_id": ids["recruiter"]})
        assert recruiter_doc["active"] is False
        assert len([e for e in recruiter_doc["_audit"] if e["action"] == "user.deactivated"]) == 1


def test_deactivation_action_is_registered_in_audit_materializer_and_openapi():
    entity_type, allowed_actions = _SOURCES["internal_users"]
    assert entity_type == "user"
    assert "user.deactivated" in allowed_actions

    spec_path = Path(__file__).resolve().parents[3] / "api" / "openapi.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    op = spec["paths"]["/users/{user_id}/deactivate"]["post"]
    assert op["operationId"] == "deactivateUser"
    assert "administrator" in op["description"].lower()
    assert "administrator" in op["responses"]["409"]["description"].lower()
    assert "last active administrator" not in op["description"].lower()
    for code in ("200", "401", "403", "404", "409", "503"):
        assert code in op["responses"]


def _local_mongo_database():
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
        pytest.fail("Real-MongoDB deactivation integration requires an unauthenticated localhost-only URI")
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    db_name = "hiretrack_synthetic_deactivate_" + secrets.token_hex(8)
    return mongo, uri, mongo[db_name]


def test_local_mongo_deactivation_atomic_predicate_under_concurrency():
    mongo, uri, db = _local_mongo_database()
    try:
        now = datetime.now(UTC)
        db.internal_users.create_index("email", unique=True, name="uq_internal_users_email")
        pw_hash = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()

        def insert_user(email: str, roles: list[str]) -> ObjectId:
            return db.internal_users.insert_one(
                {
                    "email": email,
                    "display_name": f"Synthetic {email.split('@')[0]}",
                    "password_hash": pw_hash,
                    "roles": roles,
                    "active": True,
                    "created_at": now,
                    "updated_at": now,
                    "_audit": [
                        {
                            "id": ObjectId(),
                            "actor_type": "human_user",
                            "actor_id": str(ObjectId()),
                            "action": "user.created",
                            "occurred_at": now,
                        }
                    ],
                }
            ).inserted_id

        admin_a = insert_user("admin-a@example.com", ["administrator"])
        admin_b = insert_user("admin-b@example.com", ["administrator"])
        staff = insert_user("staff@example.com", ["recruiter"])

        settings = Settings(
            _env_file=None,
            mongodb_uri=SecretStr(uri),
            mongodb_database=db.name,
            jwt_secret=SecretStr(SECRET),
        )
        with TestClient(create_app(settings)) as client_a, TestClient(create_app(settings)) as client_b:
            headers_a = _login(client_a, "admin-a@example.com")
            headers_b = _login(client_b, "admin-b@example.com")

            # Concurrent cross-admin deactivation against real MongoDB -> both 409, zero writes
            admin_barrier = Barrier(2)

            def cross(client: TestClient, target: ObjectId, headers: dict[str, str]) -> int:
                admin_barrier.wait(timeout=10)
                return client.post(f"/v1/users/{target}/deactivate", headers=headers).status_code

            with ThreadPoolExecutor(max_workers=2) as pool:
                fut_a = pool.submit(cross, client_a, admin_b, headers_a)
                fut_b = pool.submit(cross, client_b, admin_a, headers_b)
                assert [fut_a.result(), fut_b.result()] == [409, 409]
            assert db.internal_users.count_documents({"active": True, "roles": "administrator"}) == 2

            # Concurrent staff deactivation against real MongoDB -> both 200, single audit event
            staff_barrier = Barrier(2)

            def deactivate_staff(client: TestClient, headers: dict[str, str]) -> tuple[int, bool]:
                staff_barrier.wait(timeout=10)
                resp = client.post(f"/v1/users/{staff}/deactivate", headers=headers)
                return resp.status_code, resp.json()["active"]

            with ThreadPoolExecutor(max_workers=2) as pool:
                fut_staff_a = pool.submit(deactivate_staff, client_a, headers_a)
                fut_staff_b = pool.submit(deactivate_staff, client_b, headers_b)
                assert fut_staff_a.result() == (200, False)
                assert fut_staff_b.result() == (200, False)

            stored_staff = db.internal_users.find_one({"_id": staff})
            assert stored_staff["active"] is False
            assert len([e for e in stored_staff["_audit"] if e["action"] == "user.deactivated"]) == 1
    finally:
        mongo.drop_database(db.name)
        mongo.close()
