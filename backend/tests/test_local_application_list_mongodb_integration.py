"""Opt-in real MongoDB check for the scoped, filtered application list (#86)."""

import os
import secrets
from datetime import UTC, datetime
from urllib.parse import urlsplit

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.main import create_app
from tests.application_support import MemoryResumeStore, staff_headers, synthetic_settings


def test_local_mongo_application_list_scope_filters_and_pages():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    parsed = urlsplit(uri)
    if (
        parsed.scheme != "mongodb"
        or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parsed.username or parsed.password or parsed.query or parsed.fragment
        or parsed.path not in {"", "/"}
    ):
        pytest.fail("Integration test requires an unauthenticated localhost-only MongoDB URI")

    database_name = "hiretrack_synthetic_app_list_" + secrets.token_hex(8)
    settings = synthetic_settings(mongodb_uri=SecretStr(uri), mongodb_database=database_name)
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    try:
        mongo.admin.command("ping")
        db = mongo[database_name]
        jobs = [ObjectId(), ObjectId()]
        recruiter, _ = staff_headers(db)
        interviewer, interviewer_id = staff_headers(db, "interviewer")
        admin, _ = staff_headers(db, "administrator")
        now = datetime.now(UTC)
        docs = [
            {
                "_id": ObjectId(),
                "job_id": jobs[index % 2],
                "candidate": {"full_name": f"Synthetic {index}", "email": f"s{index}@example.com"},
                "state": "Screened" if index % 3 == 0 else "Applied",
                "interviewer_ids": [interviewer_id] if index % 5 == 0 else [],
                "created_at": now,
                "updated_at": now,
            }
            for index in range(45)
        ]
        db.applications.insert_many(docs)

        def read_all(client, headers, query):
            seen, cursor = [], None
            while True:
                suffix = f"&cursor={cursor}" if cursor else ""
                response = client.get(f"/v1/applications?{query}{suffix}", headers=headers)
                assert response.status_code == 200, response.text
                body = response.json()
                seen += [item["id"] for item in body["items"]]
                cursor = body["next_cursor"]
                if cursor is None:
                    return seen

        def expected(predicate):
            return sorted(str(doc["_id"]) for doc in docs if predicate(doc))

        with TestClient(create_app(settings, resume_store=MemoryResumeStore())) as client:
            assert read_all(client, recruiter, "limit=20") == expected(lambda doc: True)
            assert read_all(client, recruiter, f"limit=4&job_id={jobs[0]}&state=Screened") == expected(
                lambda doc: doc["job_id"] == jobs[0] and doc["state"] == "Screened"
            )
            assert read_all(client, interviewer, "limit=2") == expected(
                lambda doc: interviewer_id in doc["interviewer_ids"]
            )
            assert read_all(client, interviewer, "limit=2&state=Screened") == expected(
                lambda doc: interviewer_id in doc["interviewer_ids"] and doc["state"] == "Screened"
            )
            assert client.get("/v1/applications?state=Offer", headers=recruiter).json() == {
                "items": [], "filters": {"state": "Offer"}, "next_cursor": None,
            }
            page = client.get("/v1/applications?limit=3", headers=admin).json()
            audited = sorted(str(doc["_id"]) for doc in db.applications.find({"_audit": {"$exists": True}}))
            assert audited == sorted(item["id"] for item in page["items"])
            assert client.get("/v1/applications?limit=1&limit=2", headers=recruiter).status_code == 422
    finally:
        mongo.drop_database(database_name)
        mongo.close()
