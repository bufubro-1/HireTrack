"""OWASP API Security Top 10 negative regression suite for #103 (DEL-09-01).

All identities, credentials, requisitions, and applications in this module are
strictly synthetic fixtures exercised against in-memory FastAPI + mongomock.
"""

from __future__ import annotations

import base64
from datetime import UTC, datetime, timedelta
import json
from uuid import uuid4

import bcrypt
from bson import ObjectId
from fastapi.testclient import TestClient
import jwt
import mongomock
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app
from app.runtime_indexes import prepare_runtime_indexes

SECRET = "synthetic-owasp-test-signing-key-00000000"
PASSWORD = "synthetic-owasp-password-123"


class _StubResumeStore:
    def presign_upload(self, *args, **kwargs):
        return {"url": "https://synthetic-bucket.example/put", "headers": {}}

    def inspect_upload(self, *args, **kwargs):
        raise AssertionError("Should not inspect rejected upload initiation")

    def read_object(self, *args, **kwargs):
        raise AssertionError("Should not read rejected upload")


def _seed_security_fixture(monkeypatch):
    mongo = mongomock.MongoClient()
    db = mongo["hiretrack_security_test"]
    prepare_runtime_indexes(db)
    now = datetime.now(UTC)
    pw_hash = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=4)).decode()

    users: dict[str, ObjectId] = {}
    for role in ("administrator", "recruiter", "hiring_manager", "interviewer"):
        users[role] = db.internal_users.insert_one(
            {
                "email": f"{role}@example.com",
                "display_name": f"Synthetic {role}",
                "password_hash": pw_hash,
                "roles": [role],
                "active": True,
                "created_at": now,
                "updated_at": now,
            }
        ).inserted_id

    users["other_hm"] = db.internal_users.insert_one(
        {
            "email": "other-hm@example.com",
            "display_name": "Synthetic Unassigned HM",
            "password_hash": pw_hash,
            "roles": ["hiring_manager"],
            "active": True,
            "created_at": now,
            "updated_at": now,
        }
    ).inserted_id

    job_id = db.job_requisitions.insert_one(
        {
            "title": "Synthetic Platform Engineer",
            "status": "published",
            "description": "Synthetic published requisition for OWASP API negative tests.",
            "location": "Remote",
            "employment_type": "Full-time",
            "qualifications": {"required": ["Python"], "preferred": ["FastAPI"]},
            "responsible_manager_ids": [users["hiring_manager"]],
            "created_at": now,
            "updated_at": now,
            "_audit": [{"id": ObjectId(), "action": "requisition.published", "occurred_at": now}],
        }
    ).inserted_id

    app_id = db.applications.insert_one(
        {
            "job_id": job_id,
            "candidate": {"full_name": "Synthetic Candidate", "email": "candidate@example.com"},
            "state": "Applied",
            "workflow_revision": 0,
            "interviewer_ids": [],
            "_upload_attempts": 0,
            "_upload_secret_hash": "synthetic-internal-token-hash",
            "created_at": now,
            "updated_at": now,
            "_audit": [{"id": ObjectId(), "action": "application.created", "occurred_at": now}],
        }
    ).inserted_id

    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: mongo)
    app = create_app(
        Settings(
            mongodb_uri=SecretStr("mongodb://localhost"),
            mongodb_database="hiretrack_security_test",
            jwt_secret=SecretStr(SECRET),
            application_upload_secret_ttl_seconds=1800,
            resume_upload_url_ttl_seconds=600,
            resume_completion_ttl_seconds=900,
            resume_upload_max_attempts=3,
        ),
        resume_store=_StubResumeStore(),
    )
    return TestClient(app), db, users, job_id, app_id


def _bearer(client: TestClient, email: str) -> dict[str, str]:
    resp = client.post("/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_owasp_api2_broken_authentication_tokens_fail_closed(monkeypatch):
    client, db, users, _, _ = _seed_security_fixture(monkeypatch)
    now = datetime.now(UTC)

    # Unsigned JWT (alg=none attack)
    header = base64.urlsafe_b64encode(json.dumps({"alg": "none", "typ": "JWT"}).encode()).rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(
        json.dumps({"sub": str(users["administrator"]), "iat": int(now.timestamp()), "exp": int((now + timedelta(minutes=10)).timestamp())}).encode()
    ).rstrip(b"=").decode()
    alg_none_token = f"{header}.{payload}."

    wrong_key_token = jwt.encode(
        {"sub": str(users["administrator"]), "iat": now, "exp": now + timedelta(minutes=10)},
        "different-wrong-signing-key-00000000000",
        algorithm="HS256",
    )
    expired_token = jwt.encode(
        {"sub": str(users["administrator"]), "iat": now - timedelta(hours=1), "exp": now - timedelta(seconds=5)},
        SECRET,
        algorithm="HS256",
    )

    with client:
        for bad_header in (
            {},
            {"Authorization": "Basic dXNlcjpwYXNz"},
            {"Authorization": f"Bearer {alg_none_token}"},
            {"Authorization": f"Bearer {wrong_key_token}"},
            {"Authorization": f"Bearer {expired_token}"},
        ):
            res = client.get("/v1/auth/me", headers=bad_header)
            assert res.status_code == 401

        # Password exceeding bcrypt's 72-byte limit must not crash or echo input
        long_pw = "A" * 100
        res_long = client.post("/v1/auth/login", json={"email": "recruiter@example.com", "password": long_pw})
        assert res_long.status_code in (401, 422)
        assert long_pw not in res_long.text

        # Revoking active flag immediately invalidates existing tokens
        valid_headers = _bearer(client, "recruiter@example.com")
        assert client.get("/v1/auth/me", headers=valid_headers).status_code == 200
        db.internal_users.update_one({"_id": users["recruiter"]}, {"$set": {"active": False}})
        assert client.get("/v1/auth/me", headers=valid_headers).status_code == 401


def test_owasp_api1_and_api5_bola_and_bfla_enforced_server_side(monkeypatch):
    client, _, users, job_id, app_id = _seed_security_fixture(monkeypatch)
    valid_transition = {
        "operation_id": str(uuid4()),
        "expected_revision": 0,
        "expected_state": "Applied",
        "target_state": "Screened",
        "reason": "Synthetic authorization boundary test",
    }
    with client:
        interviewer_headers = _bearer(client, "interviewer@example.com")
        other_hm_headers = _bearer(client, "other-hm@example.com")
        recruiter_headers = _bearer(client, "recruiter@example.com")
        admin_headers = _bearer(client, "administrator@example.com")

        # API5: Non-admin roles cannot access admin endpoints
        for non_admin in (recruiter_headers, other_hm_headers, interviewer_headers):
            assert client.get("/v1/users", headers=non_admin).status_code == 403
            assert client.get("/v1/roles", headers=non_admin).status_code == 403
            assert (
                client.put(
                    f"/v1/users/{users['interviewer']}/roles",
                    headers=non_admin,
                    json={"roles": ["administrator"]},
                ).status_code
                == 403
            )

        # API5: Interviewer and Administrator cannot initiate human hiring workflow transitions
        assert client.post("/v1/requisitions", headers=interviewer_headers, json={"title": "Blocked"}).status_code == 403
        assert client.get(f"/v1/applications/{app_id}/audit-records", headers=interviewer_headers).status_code == 403
        assert client.post(f"/v1/applications/{app_id}/transitions", headers=interviewer_headers, json=valid_transition).status_code == 403
        assert client.post(f"/v1/applications/{app_id}/transitions", headers=admin_headers, json=valid_transition).status_code == 403
        assert (
            client.post(
                f"/v1/applications/{app_id}/assessment/reanalysis",
                headers=interviewer_headers,
                json={"idempotency_key": "synthetic-key-1"},
            ).status_code
            == 403
        )

        # API1 (BOLA/IDOR): Unassigned interviewer denied application & assessment; non-responsible HM denied audit & transition
        assert client.get(f"/v1/applications/{app_id}", headers=interviewer_headers).status_code == 404
        assert client.get(f"/v1/applications/{app_id}/assessment", headers=interviewer_headers).status_code == 404
        assert client.get(f"/v1/applications/{app_id}/audit-records", headers=other_hm_headers).status_code == 404
        assert client.post(f"/v1/applications/{app_id}/transitions", headers=other_hm_headers, json=valid_transition).status_code == 404

        # Non-recruiter hiring manager cannot mutate requisition metadata
        assert client.patch(f"/v1/requisitions/{job_id}", headers=other_hm_headers, json={"title": "Hijacked"}).status_code == 403


def test_owasp_api3_mass_assignment_and_sensitive_field_suppression(monkeypatch):
    client, _, _, job_id, app_id = _seed_security_fixture(monkeypatch)
    with client:
        recruiter_headers = _bearer(client, "recruiter@example.com")
        admin_headers = _bearer(client, "administrator@example.com")

        # Mass-assignment extra fields rejected with 422 (extra="forbid")
        assert (
            client.post(
                "/v1/applications",
                json={
                    "job_id": str(job_id),
                    "candidate": {"full_name": "Synthetic Candidate", "email": "mass@example.com"},
                    "state": "Offer",
                },
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/requisitions",
                headers=recruiter_headers,
                json={
                    "title": "Synthetic Engineer",
                    "description": "Synthetic description long enough for validation.",
                    "location": "Remote",
                    "employment_type": "Full-time",
                    "qualifications": {"required": ["Python"], "preferred": []},
                    "status": "published",
                },
            ).status_code
            == 422
        )

        # Sensitive internal fields must never leak in API responses
        me_text = client.get("/v1/auth/me", headers=admin_headers).text
        users_text = client.get("/v1/users", headers=admin_headers).text
        app_text = client.get(f"/v1/applications/{app_id}", headers=recruiter_headers).text
        for body_text in (me_text, users_text, app_text):
            assert "password_hash" not in body_text
            assert "_audit" not in body_text
            assert "_upload_secret_hash" not in body_text


def test_owasp_api8_injection_path_traversal_and_invalid_upload_rejected(monkeypatch):
    client, _, _, job_id, _ = _seed_security_fixture(monkeypatch)
    with client:
        recruiter_headers = _bearer(client, "recruiter@example.com")

        # NoSQL operator injection attempts in JSON payloads fail validation (422)
        nosql_login = client.post(
            "/v1/auth/login",
            json={"email": {"$ne": ""}, "password": {"$ne": ""}},
        )
        assert nosql_login.status_code == 422

        nosql_apply = client.post(
            "/v1/applications",
            json={"job_id": {"$ne": ""}, "candidate": {"full_name": "Inject", "email": "inj@example.com"}},
        )
        assert nosql_apply.status_code == 422

        # Invalid ObjectId / operator identifiers fail cleanly without 500 or tracebacks
        for bad_id in ("not-an-object-id", "$ne", "00000000000000000000000g"):
            res = client.get(f"/v1/applications/{bad_id}", headers=recruiter_headers)
            assert res.status_code in (400, 404, 422)
            assert "Traceback" not in res.text

        # Non-PDF MIME type, missing grant header, and oversized upload initiation fail closed
        created = client.post(
            "/v1/applications",
            json={"job_id": str(job_id), "candidate": {"full_name": "Synthetic Upload", "email": "upload@example.com"}},
        )
        assert created.status_code == 201
        created_body = created.json()
        new_app_id = created_body["application"]["id"]
        upload_secret = created_body["upload_secret"]
        valid_sha = "a" * 64

        missing_secret = client.post(
            f"/v1/applications/{new_app_id}/resume-upload-initiation",
            json={"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 1024, "sha256": valid_sha},
        )
        assert missing_secret.status_code == 401

        bad_mime = client.post(
            f"/v1/applications/{new_app_id}/resume-upload-initiation",
            headers={"X-Application-Upload-Secret": upload_secret},
            json={"filename": "../../etc/passwd.html", "content_type": "text/html", "size_bytes": 1024, "sha256": valid_sha},
        )
        assert bad_mime.status_code == 422

        oversized = client.post(
            f"/v1/applications/{new_app_id}/resume-upload-initiation",
            headers={"X-Application-Upload-Secret": upload_secret},
            json={"filename": "resume.pdf", "content_type": "application/pdf", "size_bytes": 20 * 1024 * 1024, "sha256": valid_sha},
        )
        assert oversized.status_code == 422
