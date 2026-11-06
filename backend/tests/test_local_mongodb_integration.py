"""Opt-in integration test against an isolated localhost MongoDB instance."""

import os
import secrets
from datetime import UTC, datetime
from urllib.parse import urlsplit

import bcrypt
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.config import Settings
from app.main import create_app


def test_local_mongo_login_and_read_survive_app_restart():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if parsed.scheme != "mongodb" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.username or parsed.password or parsed.query or parsed.path not in {"", "/"}:
        pytest.fail("Integration test requires an unauthenticated localhost-only MongoDB URI")

    db_name = "hiretrack_synthetic_" + secrets.token_hex(8)
    password = "synthetic-password-123"
    settings = Settings(mongodb_uri=SecretStr(uri), mongodb_database=db_name, jwt_secret=SecretStr(secrets.token_urlsafe(48)))
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000)
    try:
        mongo.admin.command("ping")
        db = mongo[db_name]
        db.internal_users.insert_one({"email": "recruiter@example.com", "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode(), "roles": ["recruiter"], "active": True})
        db.job_requisitions.insert_one({"title": "Synthetic backend role", "description": "A synthetic role for integration tests.", "location": "Remote", "employment_type": "Full-time", "qualifications": {"required": ["Python"]}, "status": "draft", "created_at": datetime.now(UTC), "updated_at": datetime.now(UTC)})
        with TestClient(create_app(settings)) as client:
            assert client.get("/v1/health").json()["database"]["status"] == "connected"
            assert client.get("/v1/requisitions").status_code == 401
            response = client.post("/v1/auth/login", json={"email": "recruiter@example.com", "password": password})
            assert response.status_code == 200
            headers = {"Authorization": "Bearer " + response.json()["access_token"]}
            assert client.get("/v1/requisitions", headers=headers).json()["items"][0]["title"] == "Synthetic backend role"
            payload = {"title": "Synthetic created role", "description": "A synthetic job description for testing.", "location": "Remote", "employment_type": "Full-time", "qualifications": {"required": ["Python"], "preferred": []}}
            created = client.post("/v1/requisitions", json=payload, headers=headers)
            assert created.status_code == 201 and created.json()["status"] == "draft"
            assert client.get("/v1/jobs").json()["items"] == []
            published = client.post(f"/v1/requisitions/{created.json()['id']}/publish", headers=headers)
            assert published.status_code == 200 and published.json()["status"] == "published"
            assert datetime.fromisoformat(published.json()["updated_at"]).tzinfo is not None
            assert [item["title"] for item in client.get("/v1/jobs").json()["items"]] == ["Synthetic created role"]
        with TestClient(create_app(settings)) as client:
            titles = {item["title"] for item in client.get("/v1/requisitions", headers=headers).json()["items"]}
            assert "Synthetic backend role" in titles and "Synthetic created role" in titles
            stored = db.job_requisitions.find_one({"title": "Synthetic created role"})
            assert stored["_audit"][0]["action"] == "requisition.created"
            assert stored["_audit"][1]["action"] == "requisition.published"
    finally:
        mongo.close()
