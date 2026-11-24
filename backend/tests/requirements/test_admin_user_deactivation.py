"""TDD requirements & concurrency tests for ADMIN-LIFECYCLE-01 (#96):
administrator-controlled internal account deactivation.

All identities and credentials are strictly synthetic fixtures.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import bcrypt
from bson import ObjectId
from fastapi.testclient import TestClient
import mongomock
from pydantic import SecretStr
import yaml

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


def test_deactivate_refuses_self_and_last_active_administrator(monkeypatch):
    client, db, ids = _make_fixture(monkeypatch)
    with client:
        admin_headers = _login(client, "admin@example.com")

        # Self-deactivation refused with 409
        self_res = client.post(f"/v1/users/{ids['admin']}/deactivate", headers=admin_headers)
        assert self_res.status_code == 409
        assert db.internal_users.find_one({"_id": ids["admin"]})["active"] is True

        # Deactivating second admin succeeds while first admin remains active
        second_res = client.post(f"/v1/users/{ids['admin2']}/deactivate", headers=admin_headers)
        assert second_res.status_code == 200
        assert second_res.json()["active"] is False

        # Repeating deactivation on the already-inactive second admin stays idempotent (200)
        repeat_second = client.post(f"/v1/users/{ids['admin2']}/deactivate", headers=admin_headers)
        assert repeat_second.status_code == 200
        assert repeat_second.json()["active"] is False

        # Self-deactivation as sole active admin still refused with 409
        sole_res = client.post(f"/v1/users/{ids['admin']}/deactivate", headers=admin_headers)
        assert sole_res.status_code == 409
        assert db.internal_users.count_documents({"active": True, "roles": "administrator"}) == 1


def test_concurrent_cross_admin_deactivation_preserves_at_least_one_active_admin(monkeypatch):
    client, db, ids = _make_fixture(monkeypatch)
    with client:
        headers_a = _login(client, "admin@example.com")
        headers_b = _login(client, "admin2@example.com")

        def call_deactivate(target_id: ObjectId, headers: dict[str, str]) -> int:
            return client.post(f"/v1/users/{target_id}/deactivate", headers=headers).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            fut_a = pool.submit(call_deactivate, ids["admin2"], headers_a)
            fut_b = pool.submit(call_deactivate, ids["admin"], headers_b)
            statuses = sorted([fut_a.result(), fut_b.result()])

        assert db.internal_users.count_documents({"active": True, "roles": "administrator"}) >= 1
        assert statuses[0] == 200
        assert statuses[1] in (401, 409)


def test_deactivation_action_is_registered_in_audit_materializer_and_openapi():
    entity_type, allowed_actions = _SOURCES["internal_users"]
    assert entity_type == "user"
    assert "user.deactivated" in allowed_actions

    spec_path = Path(__file__).resolve().parents[3] / "api" / "openapi.yaml"
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    op = spec["paths"]["/users/{user_id}/deactivate"]["post"]
    assert op["operationId"] == "deactivateUser"
    for code in ("200", "401", "403", "404", "409", "503"):
        assert code in op["responses"]
