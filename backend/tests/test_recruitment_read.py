"""Synthetic authentication and protected MongoDB read scenarios."""

from datetime import UTC, datetime, timedelta
from hashlib import sha256

import bcrypt
import jwt
import mongomock
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo.errors import AutoReconnect

from app.config import Settings
from app.main import create_app
from app.runtime_indexes import prepare_runtime_indexes

SECRET = "synthetic-test-only-signing-key-000000000"
PASSWORD = "synthetic-password-123"
STAFF_ORIGIN = "https://staff.example.com"
STAFF_HEADERS = {"Origin": STAFF_ORIGIN, "Sec-Fetch-Site": "same-origin"}
STAFF_COOKIE = "hiretrack_staff_restore"


def make_client(monkeypatch, role="recruiter"):
    mongo = mongomock.MongoClient()
    db = mongo["hiretrack_test"]
    prepare_runtime_indexes(db)
    user_id = db.internal_users.insert_one({"email": "staff@example.com", "password_hash": bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode(), "roles": [role], "active": True}).inserted_id
    db.job_requisitions.insert_one({"title": "Synthetic opening", "status": "draft", "description": "Synthetic description only", "location": "Remote", "employment_type": "Full-time", "qualifications": {}, "created_at": datetime.now(UTC), "updated_at": datetime.now(UTC), "private_field": "must-not-be-exposed"})
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: mongo)
    app = create_app(Settings(mongodb_uri=SecretStr("mongodb://localhost"), mongodb_database="hiretrack_test", jwt_secret=SecretStr(SECRET), cors_origins=f"{STAFF_ORIGIN},https://other.example.com"))
    return TestClient(app), db, user_id


def staff_login(client, headers=STAFF_HEADERS):
    return client.post(f"{STAFF_ORIGIN}/v1/auth/login", headers=headers, json={"email": "staff@example.com", "password": PASSWORD})


def test_staff_restores_current_authority_and_keeps_the_original_expiry(monkeypatch):
    client, db, user_id = make_client(monkeypatch)
    with client:
        login = staff_login(client)
        assert login.status_code == 200
        assert login.headers["x-staff-session-restorable"] == "true"
        cookie = login.cookies[STAFF_COOKIE]
        assert {"HttpOnly", "Secure", "SameSite=strict", "Path=/v1/auth"} <= {
            part.strip() for part in login.headers["set-cookie"].split(";")[1:]
        }
        assert "Domain=" not in login.headers["set-cookie"]
        record = db.staff_sessions.find_one()
        assert record["_id"] == sha256(cookie.encode()).hexdigest()
        assert cookie not in login.text
        assert login.headers["cache-control"] == "no-store"
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["interviewer"]}})
        restored = client.post(f"{STAFF_ORIGIN}/v1/auth/restore", headers=STAFF_HEADERS)
        assert restored.status_code == 200
        before, after = [jwt.decode(response.json()["access_token"], SECRET, algorithms=["HS256"]) for response in (login, restored)]
        assert before["exp"] == after["exp"]
        assert restored.headers["cache-control"] == "no-store"
        bearer = {"Authorization": f"Bearer {restored.json()['access_token']}"}
        assert client.get(f"{STAFF_ORIGIN}/v1/auth/me", headers=bearer).json()["roles"] == ["interviewer"]
        assert client.get(f"{STAFF_ORIGIN}/v1/requisitions", headers=bearer).status_code == 403


@pytest.mark.parametrize("condition", ["expired", "invalid", "inactive", "invalid-role", "revoked"])
def test_staff_session_denials(monkeypatch, condition):
    client, db, user_id = make_client(monkeypatch)
    with client:
        login = staff_login(client)
        cookie = login.cookies[STAFF_COOKIE]
        if condition == "expired":
            db.staff_sessions.drop_index("ttl_staff_sessions")
            db.staff_sessions.update_one({}, {"$set": {"expires_at": datetime.now(UTC) - timedelta(seconds=1)}})
        elif condition == "invalid":
            client.cookies.clear()
            client.cookies.set(STAFF_COOKIE, "x" * len(cookie))
        elif condition == "inactive":
            db.internal_users.update_one({"_id": user_id}, {"$set": {"active": False}})
        elif condition == "invalid-role":
            db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["invalid-synthetic-role"]}})
        else:
            logout = client.post(f"{STAFF_ORIGIN}/v1/auth/logout", headers=STAFF_HEADERS)
            assert logout.status_code == 204
            assert "Max-Age=0" in logout.headers["set-cookie"]
            assert client.post(f"{STAFF_ORIGIN}/v1/auth/restore", headers=STAFF_HEADERS).status_code == 401
            client.cookies.set(STAFF_COOKIE, cookie)
        restored = client.post(f"{STAFF_ORIGIN}/v1/auth/restore", headers=STAFF_HEADERS)
        assert restored.status_code == 401
        assert restored.headers["cache-control"] == "no-store"


def test_staff_login_rejects_untrusted_origin(monkeypatch):
    client, db, _ = make_client(monkeypatch)
    with client:
        login = staff_login(client, {**STAFF_HEADERS, "Origin": "https://untrusted.example.com"})
    assert login.status_code == 403
    assert "set-cookie" not in login.headers
    assert "access_token" not in login.json()
    assert db.staff_sessions.count_documents({}) == 0


@pytest.mark.parametrize("headers", [{}, {"Origin": STAFF_ORIGIN}, {**STAFF_HEADERS, "Sec-Fetch-Site": "same-site"}])
def test_staff_login_without_same_origin_metadata_issues_only_bearer(monkeypatch, headers):
    client, db, _ = make_client(monkeypatch)
    with client:
        login = staff_login(client, headers)
    assert login.status_code == 200
    assert login.json()["access_token"]
    assert "set-cookie" not in login.headers
    assert "x-staff-session-restorable" not in login.headers
    assert db.staff_sessions.count_documents({}) == 0


def test_staff_login_fails_closed_when_session_insert_fails(monkeypatch):
    client, db, _ = make_client(monkeypatch)

    def offline(*args, **kwargs):
        raise AutoReconnect("synthetic internal database detail")

    monkeypatch.setattr(db.staff_sessions, "insert_one", offline)
    with client:
        login = staff_login(client)
    assert login.status_code == 503
    assert login.json() == {"detail": "Database unavailable"}
    assert login.headers["cache-control"] == "no-store"
    assert "set-cookie" not in login.headers
    assert "x-staff-session-restorable" not in login.headers


def test_staff_session_cookie_endpoints_reject_untrusted_origins(monkeypatch):
    client, _, _ = make_client(monkeypatch)
    with client:
        assert staff_login(client).status_code == 200
        for headers in ({}, {"Origin": STAFF_ORIGIN}, {"Origin": "https://other.example.com"}, {**STAFF_HEADERS, "Sec-Fetch-Site": "same-site"}, {**STAFF_HEADERS, "Origin": "https://untrusted.example.com"}):
            for endpoint in ("restore", "logout"):
                assert client.post(f"{STAFF_ORIGIN}/v1/auth/{endpoint}", headers=headers).status_code == 403
        assert client.post(f"{STAFF_ORIGIN}/v1/auth/restore", headers=STAFF_HEADERS).status_code == 200


def test_staff_session_storage_failure_preserves_the_cookie_for_retry(monkeypatch):
    client, db, _ = make_client(monkeypatch)

    def offline(*args, **kwargs):
        raise AutoReconnect("synthetic internal database detail")

    with client:
        assert staff_login(client).status_code == 200
        with monkeypatch.context() as unavailable:
            unavailable.setattr(db.staff_sessions, "find_one", offline)
            unavailable.setattr(db.staff_sessions, "delete_one", offline)
            for endpoint in ("restore", "logout"):
                response = client.post(f"{STAFF_ORIGIN}/v1/auth/{endpoint}", headers=STAFF_HEADERS)
                assert response.status_code == 503
                assert response.headers["cache-control"] == "no-store"
                assert "set-cookie" not in response.headers
                assert "internal database detail" not in response.text
        assert client.post(f"{STAFF_ORIGIN}/v1/auth/logout", headers=STAFF_HEADERS).status_code == 204
        assert client.post(f"{STAFF_ORIGIN}/v1/auth/restore", headers=STAFF_HEADERS).status_code == 401


def test_login_and_protected_requisition_read(monkeypatch):
    client, db, _ = make_client(monkeypatch)
    with client:
        assert client.get("/v1/requisitions").status_code == 401
        invalid = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": "short"})
        assert invalid.status_code == 422 and "short" not in invalid.text
        invalid_email = client.post("/v1/auth/login", json={"email": "invalid-email", "password": PASSWORD})
        assert invalid_email.status_code == 422 and PASSWORD not in invalid_email.text
        response = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert response.status_code == 200
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        profile = client.get("/v1/auth/me", headers=headers)
        assert profile.status_code == 200
        assert "password_hash" not in profile.json()
        result = client.get("/v1/requisitions", headers=headers)
        assert result.status_code == 200
        assert result.json()["items"][0]["title"] == "Synthetic opening"
        assert "private_field" not in result.text
        assert db.job_requisitions.count_documents({}) == 1


def test_denies_wrong_password_expired_token_and_inactive_user(monkeypatch):
    client, db, user_id = make_client(monkeypatch)
    with client:
        assert client.post("/v1/auth/login", json={"email": "staff@example.com", "password": "wrong-password-123"}).status_code == 401
        now = datetime.now(UTC)
        expired = jwt.encode({"sub": str(user_id), "iat": now - timedelta(hours=1), "exp": now - timedelta(minutes=1)}, SECRET, algorithm="HS256")
        assert client.get("/v1/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401
        bad_subject = jwt.encode({"sub": "invalid-id", "iat": now, "exp": now + timedelta(minutes=1)}, SECRET, algorithm="HS256")
        assert client.get("/v1/auth/me", headers={"Authorization": f"Bearer {bad_subject}"}).status_code == 401
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        db.internal_users.update_one({"_id": user_id}, {"$set": {"active": False}})
        assert client.get("/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_wrong_role_is_forbidden(monkeypatch):
    client, _, _ = make_client(monkeypatch, "interviewer")
    with client:
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        assert client.get("/v1/requisitions", headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_hiring_manager_can_read_but_not_modify_requisitions(monkeypatch):
    client, db, _ = make_client(monkeypatch, "hiring_manager")
    job = db.job_requisitions.find_one({"status": "draft"})
    with client:
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get("/v1/requisitions", headers=headers).status_code == 200
        assert client.patch(f"/v1/requisitions/{job['_id']}", headers=headers, json={"title": "New title"}).status_code == 403
        assert db.job_requisitions.find_one({"_id": job["_id"]})["title"] == job["title"]


def test_requisition_pagination_and_invalid_cursor(monkeypatch):
    client, db, _ = make_client(monkeypatch)
    db.job_requisitions.insert_one({"title": "Second synthetic opening"})
    with client:
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        first = client.get("/v1/requisitions?limit=1", headers=headers).json()
        second = client.get("/v1/requisitions", params={"limit": 1, "cursor": first["next_cursor"]}, headers=headers).json()
        assert len(first["items"]) == len(second["items"]) == 1
        assert first["items"][0]["id"] != second["items"][0]["id"]
        assert second["next_cursor"] is None
        assert client.get("/v1/requisitions?cursor=invalid", headers=headers).status_code == 422


def test_missing_signing_key_fails_closed(monkeypatch):
    mongo = mongomock.MongoClient()
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: mongo)
    app = create_app(Settings(mongodb_uri=SecretStr("mongodb://localhost"), jwt_secret=None))
    with TestClient(app) as client:
        assert client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).status_code == 503


def test_create_requisition_requires_role_validates_and_records_actor(monkeypatch):
    client, db, user_id = make_client(monkeypatch)
    payload = {"title": "Synthetic role", "description": "A synthetic job description for testing.", "location": "Remote", "employment_type": "Full-time", "qualifications": {"required": ["Python"], "preferred": []}}
    with client:
        assert client.post("/v1/requisitions", json=payload).status_code == 401
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        assert client.post("/v1/requisitions", headers=headers, json={**payload, "title": ""}).status_code == 422
        assert db.job_requisitions.count_documents({}) == 1
        result = client.post("/v1/requisitions", headers=headers, json=payload)
        assert result.status_code == 201
        assert result.json()["status"] == "draft" and "_audit" not in result.json()
        assert client.get("/v1/jobs").json()["items"] == []
        job_id = result.json()["id"]
        assert client.post(f"/v1/requisitions/{job_id}/publish").status_code == 401
        published = client.post(f"/v1/requisitions/{job_id}/publish", headers=headers)
        assert published.status_code == 200 and published.json()["status"] == "published"
        assert [item["id"] for item in client.get("/v1/jobs").json()["items"]] == [job_id]
        assert client.post(f"/v1/requisitions/{job_id}/publish", headers=headers).status_code == 422
        stored = db.job_requisitions.find_one({"title": "Synthetic role"})
        assert stored["_audit"][0]["actor_id"] == str(user_id)
        assert stored["_audit"][0]["action"] == "requisition.created"
        assert stored["_audit"][1]["action"] == "requisition.published"
        assert len({event["id"] for event in stored["_audit"]}) == 2
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["interviewer"]}})
        assert client.post("/v1/requisitions", headers=headers, json=payload).status_code == 403
        assert db.job_requisitions.count_documents({}) == 2


def test_publish_rejects_malformed_legacy_draft(monkeypatch):
    client, db, _ = make_client(monkeypatch)
    job_id = db.job_requisitions.insert_one({"title": "Incomplete", "status": "draft"}).inserted_id
    with client:
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        result = client.post(f"/v1/requisitions/{job_id}/publish", headers={"Authorization": f"Bearer {token}"})
        assert result.status_code == 422
        assert db.job_requisitions.find_one({"_id": job_id})["status"] == "draft"


def test_public_job_detail_only_exposes_published_jobs(monkeypatch):
    client, db, _ = make_client(monkeypatch)
    draft = db.job_requisitions.find_one({"status": "draft"})
    with client:
        assert client.get(f"/v1/jobs/{draft['_id']}").status_code == 404
        assert client.get("/v1/jobs/not-an-id").status_code == 404
        db.job_requisitions.update_one({"_id": draft["_id"]}, {"$set": {"status": "published"}})
        response = client.get(f"/v1/jobs/{draft['_id']}")
        assert response.status_code == 200
        assert response.json()["id"] == str(draft["_id"])
        assert "private_field" not in response.json()
        db.job_requisitions.update_one({"_id": draft["_id"]}, {"$set": {"status": "closed"}})
        assert client.get(f"/v1/jobs/{draft['_id']}").status_code == 404


def test_close_requisition_requires_authorization_and_removes_public_access(monkeypatch):
    client, db, user_id = make_client(monkeypatch)
    job = db.job_requisitions.find_one({"status": "draft"})
    db.job_requisitions.update_one({"_id": job["_id"]}, {"$set": {"status": "published"}})
    path = f"/v1/requisitions/{job['_id']}/close"
    with client:
        assert client.post(path).status_code == 401
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["interviewer"]}})
        assert client.post(path, headers=headers).status_code == 403
        assert db.job_requisitions.find_one({"_id": job["_id"]})["status"] == "published"
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["recruiter"]}})
        assert client.post(path, headers=headers).status_code == 200
        assert client.get(f"/v1/jobs/{job['_id']}").status_code == 404
        assert client.post(path, headers=headers).status_code == 422
        assert db.job_requisitions.find_one({"_id": job["_id"]})["_audit"][0]["action"] == "requisition.closed"


def test_requisition_update_validation_authorization_and_audit(monkeypatch):
    client, db, user_id = make_client(monkeypatch)
    job = db.job_requisitions.find_one({"status": "draft"})
    path = f"/v1/requisitions/{job['_id']}"
    with client:
        assert client.patch(path, json={"title": "New title"}).status_code == 401
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["interviewer"]}})
        assert client.patch(path, headers=headers, json={"title": "New title"}).status_code == 403
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["recruiter"]}})
        for payload in ({}, {"title": None}, {"status": "published"}, {"title": "x"}):
            assert client.patch(path, headers=headers, json=payload).status_code == 422
        assert db.job_requisitions.find_one({"_id": job["_id"]})["title"] == job["title"]
        response = client.patch(path, headers=headers, json={"title": "New title"})
        assert response.status_code == 200 and response.json()["title"] == "New title"
        assert db.job_requisitions.find_one({"_id": job["_id"]})["_audit"][0]["action"] == "requisition.updated"
        db.job_requisitions.update_one({"_id": job["_id"]}, {"$set": {"status": "published"}})
        assert client.patch(path, headers=headers, json={"title": "Other title"}).status_code == 422


def test_admin_user_and_role_management(monkeypatch):
    client, db, admin_id = make_client(monkeypatch, "administrator")
    payload = {"email": "new@example.com", "display_name": "Synthetic User", "password": PASSWORD, "roles": ["recruiter"]}
    with client:
        assert client.post("/v1/users", json=payload).status_code == 401
        token = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD}).json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        invalid = client.post("/v1/users", headers=headers, json={**payload, "roles": ["bad"]})
        assert invalid.status_code == 422 and PASSWORD not in invalid.text
        invalid = client.post("/v1/users", headers=headers, json={**payload, "password": "é" * 60})
        assert invalid.status_code == 422 and "é" * 60 not in invalid.text
        created = client.post("/v1/users", headers=headers, json=payload)
        assert created.status_code == 201 and "password" not in created.text
        assert client.post("/v1/users", headers=headers, json=payload).status_code == 409
        assert client.post("/v1/auth/login", json={"email": payload["email"], "password": PASSWORD}).status_code == 200
        new_id = created.json()["id"]
        assert client.get("/v1/roles", headers=headers).status_code == 200
        assert "password_hash" not in client.get("/v1/users", headers=headers).text
        assert client.put(f"/v1/users/{new_id}/roles", headers=headers, json={"roles": ["interviewer", "interviewer"]}).status_code == 422
        assert client.put(f"/v1/users/{new_id}/roles", headers=headers, json={"roles": ["interviewer"]}).json()["roles"] == ["interviewer"]
        assert db.internal_users.find_one({"email": payload["email"]})["_audit"][-1]["actor_id"] == str(admin_id)
        db.internal_users.update_one({"_id": admin_id}, {"$set": {"roles": ["recruiter"]}})
        assert client.get("/v1/users", headers=headers).status_code == 403
        assert client.put(f"/v1/users/{new_id}/roles", headers=headers, json={"roles": ["administrator"]}).status_code == 403


def test_dummy_bcrypt_digest_is_runtime_generated_and_cached():
    from app import recruitment

    assert not hasattr(recruitment, "_DUMMY_HASH")
    recruitment._dummy_hash.cache_clear()
    first = recruitment._dummy_hash()
    second = recruitment._dummy_hash()
    assert isinstance(first, bytes)
    assert first.startswith(b"$2b$12$")
    assert first == second

    recruitment._dummy_hash.cache_clear()
    regenerated = recruitment._dummy_hash()
    assert regenerated.startswith(b"$2b$12$")
    assert regenerated != first


def test_login_uses_runtime_dummy_digest_for_missing_inactive_and_malformed_hashes(monkeypatch):
    from app import recruitment

    client, db, user_id = make_client(monkeypatch)
    seen_hashes: list[bytes] = []
    real_checkpw = bcrypt.checkpw

    def spy_checkpw(password: bytes, hashed: bytes) -> bool:
        seen_hashes.append(hashed)
        return real_checkpw(password, hashed)

    monkeypatch.setattr(recruitment.bcrypt, "checkpw", spy_checkpw)
    dummy = recruitment._dummy_hash()

    with client:
        # 1. Unknown email exercises dummy hash and returns 401
        missing = client.post("/v1/auth/login", json={"email": "nobody@example.com", "password": PASSWORD})
        assert missing.status_code == 401 and missing.json()["detail"] == "Invalid credentials"
        assert seen_hashes[-1] == dummy

        # 2. Malformed stored password_hash falls back to dummy hash and returns 401 (no 500)
        db.internal_users.update_one({"_id": user_id}, {"$set": {"password_hash": "not-a-valid-bcrypt-hash"}})
        malformed = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert malformed.status_code == 401 and malformed.json()["detail"] == "Invalid credentials"
        assert seen_hashes[-1] == dummy

        # 3. Missing password_hash field falls back to dummy hash and returns 401 (no 500)
        db.internal_users.update_one({"_id": user_id}, {"$unset": {"password_hash": ""}})
        unset_hash = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert unset_hash.status_code == 401 and unset_hash.json()["detail"] == "Invalid credentials"
        assert seen_hashes[-1] == dummy

        # 4. Inactive account with valid hash still exercises dummy hash and returns 401
        valid_hash = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()
        db.internal_users.update_one({"_id": user_id}, {"$set": {"password_hash": valid_hash, "active": False}})
        inactive = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert inactive.status_code == 401 and inactive.json()["detail"] == "Invalid credentials"
        assert seen_hashes[-1] == dummy

        # 5. Reactivated account succeeds normally
        db.internal_users.update_one({"_id": user_id}, {"$set": {"active": True}})
        ok = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert ok.status_code == 200 and "access_token" in ok.json()
