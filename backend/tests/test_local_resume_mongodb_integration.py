"""Opt-in real MongoDB persistence; storage remains an explicit memory double."""

import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient

from app.main import create_app
from app.runtime_indexes import prepare_application_indexes
from tests.ai.synthetic_pdf import make_pdf
from tests.application_support import (
    MemoryResumeStore,
    complete,
    initiate,
    staff_headers,
    submit,
    synthetic_settings,
)


def test_local_mongo_resume_rejection_and_atomic_completion_survive_restart():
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

    database_name = "hiretrack_synthetic_resume_" + secrets.token_hex(8)
    settings = synthetic_settings(
        mongodb_uri=SecretStr(uri), mongodb_database=database_name,
    )
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    store = MemoryResumeStore()
    try:
        mongo.admin.command("ping")
        db = mongo[database_name]
        prepare_application_indexes(db.applications)
        job_id = str(db.job_requisitions.insert_one({
            "status": "published", "title": "Synthetic resume integration role",
        }).inserted_id)
        headers, _ = staff_headers(db)
        interviewer_headers, _ = staff_headers(db, "interviewer")
        pdf = make_pdf(["Synthetic Candidate. Python and MongoDB experience."])

        with TestClient(create_app(settings, resume_store=store)) as client:
            rejected = submit(client, job_id).json()
            bad_target = initiate(client, rejected, data=b"not a PDF").json()
            bad_version = store.put(bad_target["object_key"], b"not a PDF")
            assert complete(client, rejected, bad_target).status_code == 422

            accepted = submit(client, job_id).json()
            good_target = initiate(client, accepted, data=pdf).json()
            good_version = store.put(good_target["object_key"], pdf)
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(
                    lambda _: complete(client, accepted, good_target), range(8),
                ))
            assert all(response.status_code == 202 for response in results)
            path = "/v1/applications/" + accepted["application"]["id"]
            assert client.get(path).status_code == 401
            assert client.get(path, headers=interviewer_headers).status_code == 404
            response = client.get(path, headers=headers)
            assert response.status_code == 200
            assert response.json()["processing_status"] == "pending"
            assert "_upload" not in response.text and "object_key" not in response.text

        with TestClient(create_app(settings, resume_store=store)) as restarted:
            assert complete(restarted, rejected, bad_target).status_code == 422
            assert complete(restarted, accepted, good_target).status_code == 202
            assert restarted.get(path, headers=headers).status_code == 200

        rejected_doc = db.applications.find_one({
            "_id": ObjectId(rejected["application"]["id"]),
        })
        assert rejected_doc["_upload"]["state"] == "rejected"
        assert rejected_doc["_upload"]["rejected_version"] == bad_version
        assert rejected_doc["_upload"]["put_expires_at"]
        assert "resume" not in rejected_doc
        assert (bad_target["object_key"], bad_version) in store.objects
        accepted_doc = db.applications.find_one({
            "_id": ObjectId(accepted["application"]["id"]),
        })
        assert accepted_doc["resume"]["object_version"] == good_version
        assert accepted_doc["resume"]["run_id"] == accepted_doc["_upload"]["id"]
        assert accepted_doc["resume"]["processing_status"] == "pending"
        assert accepted_doc["_upload_attempts"] == 1
        assert db.applications.count_documents({}) == 2
        assert store.deleted == []
    finally:
        # Only the randomly named synthetic database is touched. Retain it for
        # inspection; data deletion requires the owner's separate authorization.
        mongo.close()
