"""Isolated synthetic application fixtures; never contacts cloud services."""

import hashlib
import threading
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta

import jwt
import mongomock
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import Settings
from app.main import create_app
from app.resume_storage import StorageUnavailable, StoredResume, UploadTarget
from app.runtime_indexes import prepare_application_indexes, prepare_candidate_indexes

SIGNING_KEY = "synthetic-application-tests-signing-key-000000"
SYNTHETIC_PDF = b"%PDF-1.7\nsynthetic corrupt PDF for failure-path tests"


class MemoryResumeStore:
    def __init__(self):
        self.objects = {}
        self.current = {}
        self.deleted = []
        self.reads = []
        self.available = True
        self.lock = threading.Lock()

    def create_target(self, key, sha256, expires_in):
        if not self.available:
            raise StorageUnavailable()
        return UploadTarget(
            "https://synthetic-upload.example.test/" + key,
            {"Content-Type": "application/pdf", "If-None-Match": "*"},
            datetime.now(UTC) + timedelta(seconds=expires_in),
        )

    def put(self, key, data=SYNTHETIC_PDF, content_type="application/pdf"):
        with self.lock:
            version = str(len(self.objects) + 1)
            self.objects[key, version] = StoredResume(version, content_type, data)
            self.current[key] = version
            return version

    def read(self, key, version=None):
        with self.lock:
            if not self.available:
                raise StorageUnavailable()
            version = version or self.current.get(key)
            self.reads.append((key, version))
            if (key, version) not in self.objects:
                raise StorageUnavailable()
            return self.objects[key, version]

    def delete(self, key, version):
        if not self.available:
            raise StorageUnavailable()
        self.deleted.append((key, version))
        self.objects.pop((key, version), None)


def synthetic_settings(*, settings_class=Settings, **overrides):
    values = {
        "_env_file": None,
        "mongodb_uri": SecretStr("mongodb://localhost"),
        "mongodb_database": "hiretrack_applications_test",
        "jwt_secret": SecretStr(SIGNING_KEY),
        "application_upload_secret_ttl_seconds": 1800,
        "resume_upload_url_ttl_seconds": 600,
        "resume_completion_ttl_seconds": 900,
        "resume_upload_max_attempts": 3,
    }
    values.update(overrides)
    return settings_class(**values)


@contextmanager
def application_environment(monkeypatch, *, settings=None, store=None, candidate_code_sender=None):
    mongo = mongomock.MongoClient(tz_aware=True)
    settings = settings or synthetic_settings()
    db = mongo[settings.mongodb_database]
    prepare_application_indexes(db.applications)
    prepare_candidate_indexes(db)
    store = store or MemoryResumeStore()
    monkeypatch.setattr("app.main.MongoClient", lambda *args, **kwargs: mongo)
    job_id = db.job_requisitions.insert_one(
        {"status": "published", "title": "Synthetic opening"}
    ).inserted_id
    app = create_app(settings, resume_store=store, candidate_code_sender=candidate_code_sender)
    with TestClient(app) as client:
        yield client, db, store, str(job_id), app


def staff_headers(db, role="recruiter"):
    user_id = db.internal_users.insert_one(
        {"roles": [role], "active": True}
    ).inserted_id
    now = datetime.now(UTC)
    token = jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=5)},
        SIGNING_KEY,
        algorithm="HS256",
    )
    return {"Authorization": "Bearer " + token}, user_id


def submit(client, job_id, **candidate):
    return client.post(
        "/v1/applications",
        json={
            "job_id": job_id,
            "candidate": {
                "full_name": "Synthetic Candidate",
                "email": "synthetic@example.com",
                **candidate,
            },
        },
    )


def initiate(client, grant, data=SYNTHETIC_PDF, **overrides):
    body = {
        "filename": "resume.pdf",
        "content_type": "application/pdf",
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        **overrides,
    }
    return client.post(
        f"/v1/applications/{grant['application']['id']}/resume-upload-initiation",
        json=body,
        headers={"X-Application-Upload-Secret": grant["upload_secret"]},
    )


def complete(client, grant, target):
    return client.post(
        f"/v1/applications/{grant['application']['id']}/resume-upload-completion",
        headers={"X-Upload-Completion-Token": target["completion_token"]},
    )


def accepted_resume(client, store, job_id, data=SYNTHETIC_PDF):
    grant = submit(client, job_id).json()
    target = initiate(client, grant, data).json()
    store.put(target["object_key"], data)
    response = complete(client, grant, target)
    assert response.status_code == 202
    return ObjectId(grant["application"]["id"]), grant, target
