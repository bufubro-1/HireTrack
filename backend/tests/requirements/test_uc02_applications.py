"""FR-03/04/16: synthetic HTTP, authorization and verified upload acceptance."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import ValidationError
from pymongo.errors import OperationFailure

from app.applications import digest
from app.config import Settings
from app.main import create_app
from tests.application_support import (
    SYNTHETIC_PDF,
    accepted_resume,
    application_environment,
    complete,
    initiate,
    staff_headers,
    submit,
    synthetic_settings,
)
from tests.test_schema_validation import validate_payload


def test_candidate_applies_and_upload_is_verified_only_at_completion(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        response = submit(client, job_id)
        assert response.status_code == 201
        grant = response.json()
        validate_payload(grant, "ApplicationSubmission")
        assert grant["application"]["state"] == "Applied"
        doc = db.applications.find_one()
        assert doc["_upload_secret_hash"] == digest(grant["upload_secret"])
        target_response = initiate(client, grant)
        assert target_response.status_code == 201
        target = target_response.json()
        validate_payload(target, "ResumeUploadTarget")
        assert "resume" not in db.applications.find_one()
        store.put(target["object_key"])
        completion = complete(client, grant, target)
        assert completion.status_code == 202
        validate_payload(completion.json(), "ResumeUploadCompletionResult")
        doc = db.applications.find_one()
        assert doc["resume"]["processing_status"] == "pending"
        assert doc["resume"]["size_bytes"] == len(SYNTHETIC_PDF)
        assert doc["resume"]["object_version"]
        assert doc["state"] == "Applied"
        assert grant["upload_secret"] not in repr(doc)
        assert target["completion_token"] not in repr(doc)
        assert target["upload_url"] not in repr(doc)
        headers, _ = staff_headers(db)
        for path in ("/v1/applications", "/v1/applications/" + str(doc["_id"])):
            text = client.get(path, headers=headers).text
            assert (
                "_upload" not in text
                and "object_key" not in text
                and "resume" not in text
            )


@pytest.mark.parametrize("job_state", ["draft", "closed", None])
def test_unpublished_or_missing_job_is_404(monkeypatch, job_state):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        if job_state is None:
            db.job_requisitions.delete_many({})
        else:
            db.job_requisitions.update_many({}, {"$set": {"status": job_state}})
        assert submit(client, job_id).status_code == 404
        assert db.applications.count_documents({}) == 0


def test_invalid_input_is_redacted_and_policy_or_store_missing_fails_closed(
    monkeypatch,
):
    with application_environment(monkeypatch) as (client, db, _, job_id, app):
        marker = "synthetic-private-invalid-email"
        response = submit(client, job_id, email=marker)
        assert response.status_code == 422 and marker not in response.text
        app.state.settings.resume_upload_max_attempts = None
        assert submit(client, job_id).status_code == 503
        assert db.applications.count_documents({}) == 0
        app.state.settings.resume_upload_max_attempts = 3
        app.state.resume_store = None
        assert submit(client, job_id).status_code == 503


def test_database_exception_is_sanitized(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):

        def unavailable(*args, **kwargs):
            raise OperationFailure("synthetic-secret-provider-detail")

        monkeypatch.setattr(db.job_requisitions, "find_one", unavailable)
        response = submit(client, job_id)
        assert response.status_code == 503
        assert "synthetic-secret-provider-detail" not in response.text


@pytest.mark.parametrize(
    "role", ["recruiter", "hiring_manager", "administrator", "interviewer"]
)
def test_staff_role_and_assignment_scoping(monkeypatch, role):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        grant = submit(client, job_id).json()
        app_id = ObjectId(grant["application"]["id"])
        path = f"/v1/applications/{app_id}"
        assert client.get(path).status_code == 401
        headers, user_id = staff_headers(db, role)
        if role == "interviewer":
            assert client.get(path, headers=headers).status_code == 404
            assert client.get("/v1/applications", headers=headers).json()["items"] == []
            db.applications.update_one(
                {"_id": app_id}, {"$set": {"interviewer_ids": [user_id]}}
            )
        assert client.get(path, headers=headers).status_code == 200
        assert len(client.get("/v1/applications", headers=headers).json()["items"]) == 1
        if role == "administrator":
            assert len(db.applications.find_one()["_audit"]) == 2
            assert all(
                event["actor_id"] == str(user_id)
                for event in db.applications.find_one()["_audit"]
            )
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["service"]}})
        assert client.get(path, headers=headers).status_code == 403


def test_list_limit_supported_filters_and_unknown_parameters(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        submit(client, job_id)
        submit(client, job_id)
        headers, _ = staff_headers(db)
        assert (
            len(client.get("/v1/applications?limit=1", headers=headers).json()["items"])
            == 1
        )
        assert (
            client.get("/v1/applications?limit=101", headers=headers).status_code == 422
        )
        filtered = client.get("/v1/applications?state=Applied", headers=headers)
        assert filtered.status_code == 200
        assert filtered.json()["filters"] == {"state": "Applied"}
        assert len(filtered.json()["items"]) == 2
        assert (
            client.get("/v1/applications?status=Applied", headers=headers).status_code
            == 422
        )


def test_upload_grants_are_scoped_expiring_and_not_interchangeable(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        a, b = submit(client, job_id).json(), submit(client, job_id).json()
        target = initiate(client, a).json()
        path = f"/v1/applications/{b['application']['id']}/resume-upload-initiation"
        body = {
            "filename": "resume.pdf",
            "content_type": "application/pdf",
            "size_bytes": 25,
            "sha256": "0" * 64,
        }
        assert client.post(path, json=body).status_code == 401
        assert (
            client.post(
                path,
                json=body,
                headers={"X-Application-Upload-Secret": a["upload_secret"]},
            ).status_code
            == 404
        )
        assert complete(client, b, target).status_code == 404
        assert (
            complete(client, a, {"completion_token": a["upload_secret"]}).status_code
            == 401
        )
        doc_id = ObjectId(a["application"]["id"])
        db.applications.update_one(
            {"_id": doc_id},
            {
                "$set": {
                    "_upload.completion_expires_at": datetime.now(UTC)
                    - timedelta(seconds=1)
                }
            },
        )
        assert complete(client, a, target).status_code == 401
        db.applications.update_one(
            {"_id": doc_id},
            {
                "$set": {
                    "_upload_secret_expires_at": datetime.now(UTC)
                    - timedelta(seconds=1)
                }
            },
        )
        assert initiate(client, a).status_code == 401


@pytest.mark.parametrize(
    "field,value",
    [
        ("size_bytes", 0),
        ("size_bytes", 5_000_001),
        ("content_type", "text/plain"),
        ("sha256", "invalid"),
        ("filename", "resume.txt"),
    ],
)
def test_initiation_rejects_invalid_pdf_metadata(monkeypatch, field, value):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        grant = submit(client, job_id).json()
        assert initiate(client, grant, **{field: value}).status_code == 422
        assert db.applications.find_one()["_upload_attempts"] == 0


@pytest.mark.parametrize(
    "data,mime",
    [
        (b"not-a-pdf", "application/pdf"),
        (SYNTHETIC_PDF, "text/plain"),
        (SYNTHETIC_PDF[:-1] + b"X", "application/pdf"),
        (b"%PDF-" + b"x" * 5_000_000, "application/pdf"),
    ],
    ids=["signature", "mime", "checksum", "oversized"],
)
def test_completion_checks_real_bytes_and_retains_rejected_version(
    monkeypatch, data, mime
):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        target = initiate(client, grant).json()
        version = store.put(target["object_key"], data, mime)
        assert complete(client, grant, target).status_code == 422
        assert store.deleted == []
        assert (target["object_key"], version) in store.objects
        assert "resume" not in db.applications.find_one()
        assert db.applications.find_one()["state"] == "Applied"


def test_retry_storage_failure_and_completion_after_restart(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, app):
        grant = submit(client, job_id).json()
        target = initiate(client, grant).json()
        store.put(target["object_key"])
        store.available = False
        assert complete(client, grant, target).status_code == 503
        assert "resume" not in db.applications.find_one()
        store.available = True
        with TestClient(
            create_app(app.state.settings, resume_store=store)
        ) as restarted:
            assert complete(restarted, grant, target).status_code == 202
            assert complete(restarted, grant, target).status_code == 202
        assert db.applications.count_documents({}) == 1
        assert db.applications.find_one()["resume"]["attempt"] == 0
        assert initiate(client, grant).status_code == 409


def test_concurrent_completions_create_one_durable_run(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        target = initiate(client, grant).json()
        store.put(target["object_key"])
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(lambda _: complete(client, grant, target), range(8))
            )
        assert all(response.status_code == 202 for response in results)
        assert (
            db.applications.count_documents({"resume.processing_status": "pending"})
            == 1
        )
        assert db.applications.find_one()["resume"]["attempt"] == 0


def test_reinit_invalidates_old_token_and_enforces_attempt_cap(monkeypatch):
    with application_environment(
        monkeypatch, settings=synthetic_settings()
    ) as (client, _, _, job_id, _):
        grant = submit(client, job_id).json()
        old = initiate(client, grant).json()
        assert initiate(client, grant).status_code == 201
        assert complete(client, grant, old).status_code == 401
        assert initiate(client, grant).status_code == 201
        assert initiate(client, grant).status_code == 429


def test_cors_preflight_accepts_both_upload_credentials(monkeypatch):
    with application_environment(monkeypatch) as (client, _, _, _, _):
        response = client.options(
            "/v1/applications/any/resume-upload-completion",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "x-application-upload-secret,x-upload-completion-token",
            },
        )
        assert response.status_code == 200
        assert (
            client.options(
                "/v1/applications",
                headers={
                    "Origin": "https://untrusted.example.test",
                    "Access-Control-Request-Method": "POST",
                },
            ).status_code
            == 400
        )


def test_completion_returns_terminal_processing_status(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, grant, target = accepted_resume(client, store, job_id)
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"resume.processing_status": "completed"}}
        )
        assert (
            complete(client, grant, target).json()["processing_status"] == "completed"
        )


def test_verification_database_failure_can_retry_without_lost_link(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        target = initiate(client, grant).json()
        store.put(target["object_key"])
        original = db.applications.find_one_and_update

        def interrupted(*args, **kwargs):
            raise OperationFailure("synthetic-private-database-detail")

        monkeypatch.setattr(db.applications, "find_one_and_update", interrupted)
        assert complete(client, grant, target).status_code == 503
        assert "resume" not in db.applications.find_one()
        monkeypatch.setattr(db.applications, "find_one_and_update", original)
        assert complete(client, grant, target).status_code == 202
        assert db.applications.find_one()["resume"]["attempt"] == 0


def test_superseding_intent_during_verification_cannot_link_old_object(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        old = initiate(client, grant).json()
        store.put(old["object_key"])
        read = store.read

        def superseded(key, version=None):
            assert initiate(client, grant).status_code == 201
            return read(key, version)

        monkeypatch.setattr(store, "read", superseded)
        assert complete(client, grant, old).status_code == 409
        doc = db.applications.find_one()
        assert "resume" not in doc
        assert doc["_retired_uploads"][0]["object_key"] == old["object_key"]


def test_uppercase_filename_matches_http_and_openapi(monkeypatch):
    with application_environment(monkeypatch) as (client, _, _, job_id, _):
        grant = submit(client, job_id).json()
        response = initiate(client, grant, filename="resume.PDF")
        assert response.status_code == 201
        import hashlib

        validate_payload(
            {
                "filename": "resume.PDF",
                "content_type": "application/pdf",
                "size_bytes": len(SYNTHETIC_PDF),
                "sha256": hashlib.sha256(SYNTHETIC_PDF).hexdigest(),
            },
            "ResumeUploadInitiation",
        )


def test_rejection_keeps_private_version_and_never_creates_work(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        target = initiate(client, grant, data=b"not a PDF").json()
        version = store.put(target["object_key"], b"not a PDF")

        assert complete(client, grant, target).status_code == 422
        doc = db.applications.find_one()
        assert doc["_upload"]["state"] == "rejected"
        assert doc["_upload"]["rejected_version"] == version
        assert doc["_upload"]["rejected_at"]
        assert (target["object_key"], version) in store.objects
        assert store.deleted == []
        assert "resume" not in doc
        assert doc["state"] == "Applied"


@pytest.mark.parametrize("field,value", [
    ("application_upload_secret_ttl_seconds", 3600),
    ("resume_upload_url_ttl_seconds", 601),
    ("resume_completion_ttl_seconds", 901),
    ("resume_upload_max_attempts", 4),
])
def test_unapproved_grant_policy_is_rejected(field, value):
    with pytest.raises(ValidationError):
        synthetic_settings(**{field: value})


def test_approved_policy_loads_from_environment(monkeypatch):
    for key, value in {
        "APPLICATION_UPLOAD_SECRET_TTL_SECONDS": "1800",
        "RESUME_UPLOAD_URL_TTL_SECONDS": "600",
        "RESUME_COMPLETION_TTL_SECONDS": "900",
        "RESUME_UPLOAD_MAX_ATTEMPTS": "3",
    }.items():
        monkeypatch.setenv(key, value)
    settings = Settings(_env_file=None)
    assert settings.application_upload_secret_ttl_seconds == 1800
    assert settings.resume_upload_url_ttl_seconds == 600
    assert settings.resume_completion_ttl_seconds == 900
    assert settings.resume_upload_max_attempts == 3


def frozen_target(store, clock, monkeypatch, *, signing_delay=0):
    """Model the external signer with a deterministic signing timestamp."""
    def sign(key, sha256, expires_in):
        return SimpleNamespace(
            url="https://synthetic-upload.example.test/" + key,
            headers={"Content-Type": "application/pdf", "If-None-Match": "*"},
            expires_at=clock[0] + timedelta(seconds=expires_in + signing_delay),
        )
    monkeypatch.setattr(store, "create_target", sign)


def test_signer_expiry_is_returned_persisted_and_preserved_on_reinit(monkeypatch):
    clock = [datetime(2026, 11, 12, 12, tzinfo=UTC)]
    monkeypatch.setattr("app.applications.utcnow", lambda: clock[0])
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        frozen_target(store, clock, monkeypatch, signing_delay=7)
        grant = submit(client, job_id).json()
        target = initiate(client, grant, data=b"not a PDF").json()
        expected = datetime(2026, 11, 12, 12, 10, 7, tzinfo=UTC)
        assert datetime.fromisoformat(target["expires_at"]) == expected
        doc = db.applications.find_one()
        assert doc["_upload"]["put_expires_at"] == expected
        version = store.put(target["object_key"], b"not a PDF")
        assert complete(client, grant, target).status_code == 422
        assert initiate(client, grant).status_code == 201
        retired = db.applications.find_one()["_retired_uploads"][0]
        assert retired["id"] == doc["_upload"]["id"]
        assert retired["put_expires_at"] == expected
        assert retired["state"] == "rejected"
        assert retired["rejected_version"] == version
        assert retired["rejected_at"] == clock[0]
        assert "completion_hash" not in retired


def test_late_initiation_has_independent_url_and_completion_lifetimes(monkeypatch):
    clock = [datetime(2026, 11, 12, 12, tzinfo=UTC)]
    monkeypatch.setattr("app.applications.utcnow", lambda: clock[0])
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        frozen_target(store, clock, monkeypatch)
        grant = submit(client, job_id).json()
        assert db.applications.find_one()["_upload_secret_expires_at"] == datetime(
            2026, 11, 12, 12, 30, tzinfo=UTC
        )
        clock[0] = datetime(2026, 11, 12, 12, 29, 59, tzinfo=UTC)
        target = initiate(client, grant).json()
        assert datetime.fromisoformat(target["expires_at"]) == datetime(
            2026, 11, 12, 12, 39, 59, tzinfo=UTC
        )
        assert datetime.fromisoformat(target["completion_expires_at"]) == datetime(
            2026, 11, 12, 12, 44, 59, tzinfo=UTC
        )
        store.put(target["object_key"])
        clock[0] = datetime(2026, 11, 12, 12, 30, tzinfo=UTC)
        assert initiate(client, grant).status_code == 401
        assert complete(client, grant, target).status_code == 202
        clock[0] = datetime(2026, 11, 12, 12, 44, 58, tzinfo=UTC)
        assert complete(client, grant, target).status_code == 202
        clock[0] = datetime(2026, 11, 12, 12, 44, 59, tzinfo=UTC)
        assert complete(client, grant, target).status_code == 401
        clock[0] += timedelta(seconds=1)
        assert complete(client, grant, target).status_code == 401


def test_three_committed_issuances_survive_restart_and_completion_is_free(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, app):
        grant = submit(client, job_id).json()
        old = initiate(client, grant).json()
        assert initiate(client, grant).status_code == 201
        with TestClient(create_app(app.state.settings, resume_store=store)) as restarted:
            third = initiate(restarted, grant).json()
            assert complete(restarted, grant, old).status_code == 401
            assert initiate(restarted, grant).status_code == 429
            store.put(third["object_key"])
            assert complete(restarted, grant, third).status_code == 202
            assert complete(restarted, grant, third).status_code == 202
        assert db.applications.find_one()["_upload_attempts"] == 3
        assert db.applications.count_documents({}) == 1


def test_legacy_retired_expiry_remains_unknown(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        old = initiate(client, grant).json()
        db.applications.update_one({}, {"$unset": {"_upload.put_expires_at": ""}})
        assert initiate(client, grant).status_code == 201
        retired = db.applications.find_one()["_retired_uploads"][0]
        assert retired["object_key"] == old["object_key"]
        assert retired["put_expires_at"] is None
        assert store.deleted == []


def test_rejection_during_reinit_cannot_lose_cleanup_metadata(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        old = initiate(client, grant, data=b"not a PDF").json()
        version = store.put(old["object_key"], b"not a PDF")
        original = store.create_target

        def reject_while_signing(*args):
            assert complete(client, grant, old).status_code == 422
            return original(*args)

        monkeypatch.setattr(store, "create_target", reject_while_signing)
        assert initiate(client, grant).status_code == 409
        doc = db.applications.find_one()
        assert doc["_upload"]["rejected_version"] == version
        assert doc["_upload_attempts"] == 1
        monkeypatch.setattr(store, "create_target", original)
        assert initiate(client, grant).status_code == 201
        assert db.applications.find_one()["_retired_uploads"][0]["rejected_version"] == version


def test_secret_expiry_during_signing_does_not_issue_or_consume_attempt(monkeypatch):
    clock = [datetime(2026, 11, 12, 12, tzinfo=UTC)]
    monkeypatch.setattr("app.applications.utcnow", lambda: clock[0])
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        clock[0] = datetime(2026, 11, 12, 12, 29, 59, tzinfo=UTC)
        original = store.create_target

        def slow_signer(*args):
            clock[0] += timedelta(seconds=1)
            return original(*args)

        monkeypatch.setattr(store, "create_target", slow_signer)
        assert initiate(client, grant).status_code == 401
        assert db.applications.find_one()["_upload_attempts"] == 0
        assert "_upload" not in db.applications.find_one()


def test_concurrent_issuances_never_exceed_three_committed_targets(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: initiate(client, grant), range(12)))
        assert all(response.status_code in {201, 409, 429} for response in results)
        successful = sum(response.status_code == 201 for response in results)
        assert 1 <= successful <= 3
        assert db.applications.find_one()["_upload_attempts"] == successful
        while db.applications.find_one()["_upload_attempts"] < 3:
            assert initiate(client, grant).status_code == 201
        assert initiate(client, grant).status_code == 429
        assert db.applications.count_documents({}) == 1


@pytest.mark.parametrize("boundary", ["storage", "database"])
def test_failed_issuance_does_not_consume_an_attempt(monkeypatch, boundary):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        if boundary == "storage":
            store.available = False
        else:
            def unavailable(*args, **kwargs):
                raise OperationFailure("synthetic-private-db-detail")
            monkeypatch.setattr(db.applications, "update_one", unavailable)
        assert initiate(client, grant).status_code == 503
        assert db.applications.find_one()["_upload_attempts"] == 0
        assert "_upload" not in db.applications.find_one()


def test_failed_rejection_write_keeps_object_for_retry(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        target = initiate(client, grant, data=b"not a PDF").json()
        version = store.put(target["object_key"], b"not a PDF")
        original = db.applications.update_one

        def unavailable(*args, **kwargs):
            raise OperationFailure("synthetic-private-db-detail")

        monkeypatch.setattr(db.applications, "update_one", unavailable)
        response = complete(client, grant, target)
        assert response.status_code == 503
        assert "synthetic-private-db-detail" not in response.text
        assert (target["object_key"], version) in store.objects
        assert db.applications.find_one()["_upload"]["state"] == "awaiting_upload"
        monkeypatch.setattr(db.applications, "update_one", original)
        assert complete(client, grant, target).status_code == 422


def test_superseded_invalid_upload_cannot_reject_replacement(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        grant = submit(client, job_id).json()
        old = initiate(client, grant, data=b"not a PDF").json()
        version = store.put(old["object_key"], b"not a PDF")
        original = store.read
        replacements = []

        def superseded(key, version=None):
            replacement = initiate(client, grant)
            assert replacement.status_code == 201
            replacements.append(replacement.json())
            return original(key, version)

        monkeypatch.setattr(store, "read", superseded)
        assert complete(client, grant, old).status_code == 409
        doc = db.applications.find_one()
        assert doc["_upload"]["object_key"] == replacements[0]["object_key"]
        assert doc["_upload"]["state"] == "awaiting_upload"
        assert "resume" not in doc
        assert (old["object_key"], version) in store.objects


def test_rejected_upload_stays_terminal_across_restart_and_concurrency(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, app):
        grant = submit(client, job_id).json()
        target = initiate(client, grant, data=b"not a PDF").json()
        version = store.put(target["object_key"], b"not a PDF")
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: complete(client, grant, target), range(8)))
        assert all(response.status_code == 422 for response in results)
        store.available = False
        with TestClient(create_app(app.state.settings, resume_store=store)) as restarted:
            assert complete(restarted, grant, target).status_code == 422
        assert db.applications.count_documents({}) == 1
        assert "resume" not in db.applications.find_one()
        assert (target["object_key"], version) in store.objects


# DEL-05: actual candidate-access HTTP behavior belongs in the CI-selected UC-02 suite.
def test_candidate_access_request_does_not_disclose_application_match(monkeypatch):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, _, _, application_id, _):
        matching = request_code(client, application_id)
        mismatch = request_code(client, application_id, "different@example.com")
        unknown = request_code(client, "0" * 24)
        assert [matching.status_code, mismatch.status_code, unknown.status_code] == [202, 202, 202]
        assert matching.content == mismatch.content == unknown.content == b""


def test_verified_candidate_reads_only_contracted_status_fields(monkeypatch):
    from tests.candidate_access_support import (
        candidate_environment, candidate_view, exchange_code, request_code,
    )

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        before = db.applications.find_one()
        assert request_code(client, application_id).status_code == 202
        recipient, code, lifetime = sender.messages[-1]
        assert recipient == "synthetic@example.com" and lifetime == 600
        assert len(code) == 8 and code.isascii() and code.isdigit()
        response = exchange_code(client, application_id, code)
        assert response.status_code == 200
        grant = response.json()
        validate_payload(grant, "CandidateAccessToken")
        assert grant["token_type"] == "bearer" and grant["expires_in"] == 900
        view = candidate_view(client, application_id, grant["access_token"])
        assert view.status_code == 200
        validate_payload(view.json(), "CandidateApplicationView")
        assert set(view.json()) == {"id", "job_id", "state", "created_at", "updated_at"}
        assert view.json()["id"] == application_id and view.json()["state"] == "Applied"
        assert view.headers["cache-control"] == "no-store"
        assert response.headers["cache-control"] == "no-store"
        assert db.applications.find_one() == before
        stored = repr(list(db.candidate_access.find()))
        assert bool(code not in stored and grant["access_token"] not in stored)


def test_candidate_code_is_single_use_and_cannot_read_another_application(monkeypatch):
    from tests.candidate_access_support import candidate_environment, candidate_view, exchange_code, request_code

    with candidate_environment(monkeypatch) as (client, _, sender, application_id, _):
        assert request_code(client, application_id).status_code == 202
        code = sender.messages[-1][1]
        response = exchange_code(client, application_id, code)
        assert response.status_code == 200
        token = response.json()["access_token"]
        assert exchange_code(client, application_id, code).status_code == 401
        assert candidate_view(client, "0" * 24, token).status_code == 404
        assert candidate_view(client, application_id, "unknown").status_code == 401
        assert client.get("/v1/applications", headers={"Authorization": "Bearer " + token}).status_code == 401


def test_candidate_access_disabled_configuration_preserves_staff_boundaries(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, _, _):
        response = client.post("/v1/candidate-access-requests", json={"application_id": "0" * 24, "email": "synthetic@example.com"})
        assert response.status_code == 503
        headers, _ = staff_headers(db)
        assert client.get("/v1/applications", headers=headers).status_code == 200


@pytest.mark.parametrize("elapsed,expected", [(599, 200), (600, 401)])
def test_candidate_code_expiry_boundary(monkeypatch, elapsed, expected):
    from app import candidate_access
    from tests.candidate_access_support import candidate_environment, exchange_code, request_code

    now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (client, _, sender, application_id, _):
        request_code(client, application_id)
        code = sender.messages[-1][1]
        now += timedelta(seconds=elapsed)
        assert exchange_code(client, application_id, code).status_code == expected


def test_five_incorrect_codes_exhaust_challenge(monkeypatch):
    from tests.candidate_access_support import candidate_environment, exchange_code, request_code

    with candidate_environment(monkeypatch) as (client, _, sender, application_id, _):
        request_code(client, application_id)
        code = sender.messages[-1][1]
        for _ in range(5):
            assert exchange_code(client, application_id, "incorrect").status_code == 401
        assert exchange_code(client, application_id, code).status_code == 401


def test_new_candidate_code_preserves_existing_sessions_and_expires_them(monkeypatch):
    from app import candidate_access
    from tests.candidate_access_support import candidate_environment, candidate_view, exchange_code, request_code

    now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (client, _, sender, application_id, _):
        request_code(client, application_id)
        first = exchange_code(client, application_id, sender.messages[-1][1]).json()["access_token"]
        now += timedelta(seconds=60)
        request_code(client, application_id)
        second = exchange_code(client, application_id, sender.messages[-1][1]).json()["access_token"]
        assert candidate_view(client, application_id, first).status_code == 200
        assert candidate_view(client, application_id, second).status_code == 200
        now += timedelta(seconds=840)
        assert candidate_view(client, application_id, first).status_code == 401
        assert candidate_view(client, application_id, second).status_code == 200
        now += timedelta(seconds=60)
        assert candidate_view(client, application_id, second).status_code == 401


def test_candidate_resend_cooldown_rolling_limit_and_supersession(monkeypatch):
    from app import candidate_access
    from tests.candidate_access_support import candidate_environment, exchange_code, request_code

    start = now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (client, _, sender, application_id, _):
        request_code(client, application_id)
        original = sender.messages[-1][1]
        now = start + timedelta(seconds=59)
        assert request_code(client, application_id).status_code == 202
        message_count = len(sender.messages)
        assert message_count == 1
        now = start + timedelta(seconds=60)
        request_code(client, application_id)
        message_count = len(sender.messages)
        assert message_count == 2
        assert exchange_code(client, application_id, original).status_code == 401
        now = start + timedelta(seconds=120)
        request_code(client, application_id)
        now = start + timedelta(seconds=180)
        assert request_code(client, application_id).status_code == 202
        message_count = len(sender.messages)
        assert message_count == 3
        now = start + timedelta(seconds=900)
        request_code(client, application_id)
        message_count = len(sender.messages)
        assert message_count == 4


def test_candidate_request_email_limit_spans_applications(monkeypatch):
    from app import candidate_access
    from tests.candidate_access_support import candidate_environment, request_code

    now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        original = db.applications.find_one({"_id": ObjectId(application_id)})
        for _ in range(4):
            other = dict(original, _id=ObjectId())
            db.applications.insert_one(other)
            assert request_code(client, str(other["_id"]), "SYNTHETIC@example.com").status_code == 202
            now += timedelta(seconds=60)
        message_count = len(sender.messages)
        assert message_count == 3


def test_candidate_source_limit_cannot_be_bypassed_with_forwarded_headers(monkeypatch):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        for i in range(20):
            assert request_code(client, str(ObjectId()), f"unknown{i}@example.com", headers={"X-Forwarded-For": f"192.0.2.{i}"}).status_code == 202
        assert request_code(client, application_id).status_code == 202
        assert not sender.messages
        stored = repr(list(db.candidate_access_limits.find()))
        assert "example.com" not in stored and "testclient" not in stored


def test_only_one_simultaneous_candidate_exchange_succeeds(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from tests.candidate_access_support import candidate_environment, exchange_code, request_code

    with candidate_environment(monkeypatch) as (client, _, sender, application_id, _):
        request_code(client, application_id)
        code = sender.messages[-1][1]
        with ThreadPoolExecutor(max_workers=6) as executor:
            statuses = list(executor.map(lambda _: exchange_code(client, application_id, code).status_code, range(6)))
        assert statuses.count(200) == 1 and statuses.count(401) == 5


@pytest.mark.parametrize("path,payload", [
    ("/v1/candidate-access-requests", {"application_id": "bad", "email": "private-input"}),
    ("/v1/candidate-access-sessions", {"application_id": "bad", "code": "private-input"}),
    ("/v1/candidate-access-sessions", {"application_id": "0" * 24, "code": "private-input", "unexpected": "private-input"}),
])
def test_candidate_validation_never_echoes_credentials(monkeypatch, path, payload):
    from tests.candidate_access_support import candidate_environment

    with candidate_environment(monkeypatch) as (client, _, _, _, _):
        response = client.post(path, json=payload)
        assert response.status_code == 422
        assert "private-input" not in response.text
        assert response.headers["cache-control"] == "no-store"


def test_candidate_staff_and_upload_credentials_do_not_grant_own_status(monkeypatch):
    from tests.candidate_access_support import candidate_environment

    with candidate_environment(monkeypatch) as (client, db, _, application_id, _):
        headers, _ = staff_headers(db)
        assert client.get(f"/v1/applications/{application_id}/candidate-view", headers=headers).status_code == 401
        assert client.get(f"/v1/applications/{application_id}/candidate-view", headers={"X-Application-Upload-Secret": "synthetic-upload"}).status_code == 401


def test_candidate_sender_failure_does_not_disclose_match_or_credentials(monkeypatch, caplog):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        sender.failure = TimeoutError("sensitive-provider-text")
        response = request_code(client, application_id)
        assert response.status_code == 202 and response.content == b""
        assert db.candidate_access.find_one()["challenge"]["delivery_state"] == "unknown"
        assert "sensitive-provider-text" not in repr(list(db.candidate_access.find())) + caplog.text + response.text


def test_candidate_request_persistence_failure_is_uniform_and_sends_nothing(monkeypatch):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        def fail(*args, **kwargs):
            raise OperationFailure("sensitive-database-text")
        monkeypatch.setattr(db.candidate_access, "update_one", fail)
        matched = request_code(client, application_id)
        unknown = request_code(client, str(ObjectId()), "unknown@example.com")
        assert matched.status_code == unknown.status_code == 202
        assert matched.content == unknown.content == b"" and not sender.messages


def test_candidate_sender_is_injected_through_application_factory(monkeypatch):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, app):
        with TestClient(create_app(app.state.settings, candidate_code_sender=sender)) as second:
            second.app.state.mongo_database = db
            assert request_code(second, application_id).status_code == 202
        message_count = len(sender.messages)
        assert message_count == 1


def test_ses_candidate_sender_builds_only_the_ephemeral_code_message():
    from app.candidate_access_delivery import SesCandidateCodeSender
    from tests.candidate_access_support import SyntheticSesClient

    client = SyntheticSesClient()
    sender = SesCandidateCodeSender(client, "sender@example.com")
    assert sender.send_code(recipient="synthetic@example.com", code="01234567", expires_in=600) == "accepted"
    payload = client.payloads[0]
    assert payload["Source"] == "sender@example.com"
    assert payload["Destination"] == {"ToAddresses": ["synthetic@example.com"]}
    assert set(payload) == {"Source", "Destination", "Message"}
    assert payload["Message"]["Body"]["Text"]["Data"] == "Your HireTrack access code is 01234567. It expires in 10 minutes. If you did not request this code, ignore this email."


@pytest.mark.parametrize("outcome,expected", [("MessageRejected", "rejected"), ("timeout", "unknown"), ("malformed", "unknown")])
def test_ses_candidate_sender_normalizes_outcomes_without_retries(outcome, expected):
    from app.candidate_access_delivery import SesCandidateCodeSender
    from tests.candidate_access_support import SyntheticSesClient

    client = SyntheticSesClient(outcome=outcome)
    sender = SesCandidateCodeSender(client, "sender@example.com")
    assert sender.send_code(recipient="synthetic@example.com", code="01234567", expires_in=600) == expected
    attempt_count = len(client.payloads)
    assert attempt_count == 1


@pytest.mark.parametrize("overrides", [{"connect_timeout": 60}, {"read_timeout": 60}, {"retries": {"total_max_attempts": 3}}, {"retries": {}}])
def test_ses_candidate_sender_requires_bounded_no_retry_client(overrides):
    from app.candidate_access_delivery import SesCandidateCodeSender
    from tests.candidate_access_support import SyntheticSesClient

    client = SyntheticSesClient(**overrides)
    with pytest.raises(ValueError, match="bounded timeouts and no retries"):
        SesCandidateCodeSender(client, "sender@example.com")


def test_candidate_access_survives_api_restart_and_shares_limits(monkeypatch):
    from app import candidate_access
    from tests.candidate_access_support import candidate_environment, candidate_view, exchange_code, request_code

    now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (first, db, sender, application_id, app):
        request_code(first, application_id)
        token = exchange_code(first, application_id, sender.messages[-1][1]).json()["access_token"]
        with TestClient(create_app(app.state.settings, candidate_code_sender=sender)) as second:
            second.app.state.mongo_database = db
            assert candidate_view(second, application_id, token).status_code == 200
            request_code(second, application_id)
            message_count = len(sender.messages)
            assert message_count == 1


def test_candidate_exchange_database_failure_does_not_consume_code(monkeypatch):
    from tests.candidate_access_support import candidate_environment, exchange_code, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        request_code(client, application_id)
        code = sender.messages[-1][1]
        original = db.candidate_access.update_one
        def fail(*args, **kwargs):
            raise OperationFailure("sensitive-database-text")
        monkeypatch.setattr(db.candidate_access, "update_one", fail)
        response = exchange_code(client, application_id, code)
        assert response.status_code == 503 and "sensitive-database-text" not in response.text
        monkeypatch.setattr(db.candidate_access, "update_one", original)
        assert exchange_code(client, application_id, code).status_code == 200


def test_interrupted_candidate_delivery_is_not_automatically_retried(monkeypatch):
    from app.candidate_access import deliver_code
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        request_code(client, application_id)
        doc = db.candidate_access.find_one()
        db.candidate_access.update_one({"_id": doc["_id"]}, {"$set": {"challenge.delivery_state": "started"}})
        deliver_code(db, sender, doc["_id"], doc["challenge"]["id"], "synthetic@example.com", "ephemeral")
        message_count = len(sender.messages)
        assert message_count == 1
        assert db.candidate_access.find_one()["challenge"]["delivery_state"] == "started"


def test_expired_background_candidate_code_is_not_sent(monkeypatch):
    from app import candidate_access
    from tests.candidate_access_support import candidate_environment, request_code

    now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        request_code(client, application_id)
        doc = db.candidate_access.find_one()
        db.candidate_access.update_one({"_id": doc["_id"]}, {"$set": {"challenge.delivery_state": "pending"}})
        now += timedelta(seconds=600)
        candidate_access.deliver_code(db, sender, doc["_id"], doc["challenge"]["id"], "synthetic@example.com", "ephemeral")
        message_count = len(sender.messages)
        assert message_count == 1


@pytest.mark.parametrize("field,value", [("candidate_access_hmac_secret", None), ("candidate_access_code_ttl_seconds", 900), ("candidate_access_enabled", False)])
def test_candidate_invalid_configuration_is_uniform_and_does_not_disable_staff(monkeypatch, field, value):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, app):
        setattr(app.state.settings, field, value)
        assert request_code(client, application_id).status_code == 503
        assert request_code(client, "0" * 24).status_code == 503
        assert not sender.messages
        headers, _ = staff_headers(db)
        assert client.get("/v1/applications", headers=headers).status_code == 200


def test_candidate_rate_counter_ttl_recreation_cannot_erase_new_reservations(monkeypatch):
    import mongomock
    from app.candidate_access import reserve_limit

    collection = mongomock.MongoClient(tz_aware=True).synthetic.counters
    now = datetime.now(UTC)
    collection.insert_one({
        "_id": "synthetic-counter", "generation": "expired-incarnation", "revision": 20,
        "events": [now - timedelta(seconds=901)], "expires_at": now - timedelta(seconds=1),
    })
    original_update = collection.update_one
    interleaved = False

    def update_with_ttl_recreation(query, update, **kwargs):
        nonlocal interleaved
        if not interleaved and query.get("revision") == 20:
            interleaved = True
            collection.delete_one({"_id": "synthetic-counter"})  # Simulated TTL cleanup in this isolated fixture.
            for _ in range(20):
                assert reserve_limit(collection, "synthetic-counter", now, 20)
        return original_update(query, update, **kwargs)

    monkeypatch.setattr(collection, "update_one", update_with_ttl_recreation)
    # This stale request must not overwrite the twenty reservations made while paused.
    permitted = reserve_limit(collection, "synthetic-counter", now, 20)
    assert not permitted
    assert not reserve_limit(collection, "synthetic-counter", now, 20)


def test_del0902_candidate_session_scope_fixed_expiry_and_persisted_privacy(
    monkeypatch, caplog
):
    """Independent acceptance probe: existing resource denial and fixed expiry."""
    from app import candidate_access
    from tests.candidate_access_support import (
        candidate_environment, candidate_view, exchange_code, request_code,
    )

    now = datetime(2026, 11, 13, tzinfo=UTC)
    monkeypatch.setattr(candidate_access, "utcnow", lambda: now)
    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        before = db.applications.find_one({"_id": ObjectId(application_id)})
        other = {**before, "_id": ObjectId()}
        db.applications.insert_one(other)
        assert request_code(client, application_id).status_code == 202
        code = sender.messages[-1][1]
        exchanged = exchange_code(client, application_id, code)
        assert exchanged.status_code == 200
        assert exchanged.json()["expires_in"] == 900
        token = exchanged.json()["access_token"]
        assert candidate_view(client, str(other["_id"]), token).status_code == 404
        assert exchange_code(client, application_id, code).status_code == 401

        now += timedelta(seconds=899)
        view = candidate_view(client, application_id, token)
        assert view.status_code == 200
        assert set(view.json()) == {"id", "job_id", "state", "created_at", "updated_at"}
        assert view.headers["cache-control"] == "no-store"
        now += timedelta(seconds=1)
        # Reading at 899 seconds must not refresh the fixed session lifetime.
        assert candidate_view(client, application_id, token).status_code == 401
        assert db.applications.find_one({"_id": ObjectId(application_id)}) == before
        assert db.applications.find_one({"_id": other["_id"]}) == other

        persisted = repr(
            {name: list(db[name].find()) for name in db.list_collection_names()}
        )
        assert bool(code not in persisted and token not in persisted)
        assert bool(code not in caplog.text and token not in caplog.text)


def test_prepared_submission_needs_no_runtime_index_creation(monkeypatch):
    from pymongo.errors import OperationFailure

    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        db.applications.create_index("_upload_secret_hash", name="uq_application_upload_secret", unique=True, sparse=True)
        db.applications.create_index("_upload.completion_hash", name="uq_application_completion", unique=True, sparse=True)

        def denied(*args, **kwargs):
            raise OperationFailure("synthetic forbidden index creation", code=13)

        monkeypatch.setattr(db.applications, "create_index", denied)
        response = submit(client, job_id)
        assert response.status_code == 201
        assert db.applications.count_documents({}) == 1
        assert db.applications.find_one()["state"] == "Applied"


def test_submission_missing_indexes_refuses_without_schema_or_data_writes(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        db.applications.drop_indexes()  # Only this synthetic fixture.
        before = db.applications.index_information()
        response = submit(client, job_id)
        assert response.status_code == 503
        assert db.applications.count_documents({}) == 0
        assert db.applications.index_information() == before


def test_prepared_candidate_journey_needs_no_runtime_index_creation(monkeypatch):
    from pymongo.errors import OperationFailure
    from tests.candidate_access_support import candidate_environment, candidate_view, exchange_code, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        db.candidate_access.create_index("sessions.token_hash", sparse=True, name="ix_candidate_read_hash")
        db.candidate_access_limits.create_index("expires_at", expireAfterSeconds=0, name="ttl_candidate_limits")

        def denied(*args, **kwargs):
            raise OperationFailure("synthetic forbidden index creation", code=13)

        monkeypatch.setattr(db.candidate_access, "create_index", denied)
        monkeypatch.setattr(db.candidate_access_limits, "create_index", denied)
        response = request_code(client, application_id)
        assert response.status_code == 202
        code = sender.messages[0][1]
        exchanged = exchange_code(client, application_id, code)
        assert exchanged.status_code == 200
        view = candidate_view(client, application_id, exchanged.json()["access_token"])
        assert view.status_code == 200
        assert db.applications.find_one()["state"] == "Applied"


def test_candidate_missing_indexes_refuses_before_rate_write_or_email(monkeypatch):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, _):
        db.candidate_access_limits.drop_indexes()  # Only this synthetic fixture.
        before = db.applications.find_one()
        response = request_code(client, application_id)
        assert response.status_code == 503
        assert response.headers["cache-control"] == "no-store"
        assert sender.messages == []
        assert db.candidate_access.count_documents({}) == 0
        assert db.candidate_access_limits.count_documents({}) == 0
        assert db.applications.find_one() == before


@pytest.mark.parametrize("hidden, expected_status", [(False, 202), (True, 503)])
def test_candidate_readiness_rejects_hidden_token_index(
    monkeypatch, hidden, expected_status
):
    from tests.candidate_access_support import candidate_environment, request_code

    with candidate_environment(monkeypatch) as (client, db, sender, application_id, app):
        metadata = db.candidate_access.index_information()
        metadata["ix_candidate_read_hash"]["hidden"] = hidden
        monkeypatch.setattr(db.candidate_access, "index_information", lambda: metadata)
        before = db.applications.find_one()

        response = request_code(client, application_id)

        assert response.status_code == expected_status
        assert response.headers["cache-control"] == "no-store"
        assert db.applications.find_one() == before
        if hidden:
            assert app.state.candidate_access_indexes_ready is False
            assert sender.messages == []
            assert db.candidate_access.count_documents({}) == 0
            assert db.candidate_access_limits.count_documents({}) == 0
        else:
            assert app.state.candidate_access_indexes_ready is True
            assert len(sender.messages) == 1


def test_operator_prepares_exact_runtime_indexes_without_creating_accounts():
    import mongomock
    from app.runtime_indexes import prepare_runtime_indexes, verify_runtime_indexes

    db = mongomock.MongoClient().synthetic_setup
    prepare_runtime_indexes(db)
    before = {name: db[name].index_information() for name in db.list_collection_names()}
    prepare_runtime_indexes(db)
    verify_runtime_indexes(db)
    assert {name: db[name].index_information() for name in db.list_collection_names()} == before
    assert db.internal_users.count_documents({}) == 0
    assert db.applications.count_documents({}) == 0
    assert db.applications.index_information()["uq_application_upload_secret"]["unique"] is True
    assert db.applications.index_information()["uq_application_completion"]["sparse"] is True
    assert db.candidate_access.index_information()["ix_candidate_read_hash"]["sparse"] is True
    assert db.candidate_access_limits.index_information()["ttl_candidate_limits"]["expireAfterSeconds"] == 0
    assert all("expireAfterSeconds" not in info for info in db.applications.index_information().values())


@pytest.mark.parametrize("change", [
    {"unique": False}, {"sparse": False}, {"expireAfterSeconds": 0},
    {"partialFilterExpression": {"synthetic": True}}, {"collation": {"locale": "en"}},
])
def test_submission_refuses_incompatible_index_metadata(monkeypatch, change):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        db.applications.create_index("_upload_secret_hash", name="uq_application_upload_secret", unique=True, sparse=True)
        db.applications.create_index("_upload.completion_hash", name="uq_application_completion", unique=True, sparse=True)
        metadata = db.applications.index_information()
        metadata["uq_application_upload_secret"].update(change)
        monkeypatch.setattr(db.applications, "index_information", lambda: metadata)
        response = submit(client, job_id)
        assert response.status_code == 503
        assert db.applications.count_documents({}) == 0


def test_operator_conflicting_index_preserves_all_existing_data_and_indexes():
    import mongomock
    from app.runtime_indexes import RuntimeIndexError, prepare_runtime_indexes

    db = mongomock.MongoClient().synthetic_setup
    db.applications.insert_one({"_id": "synthetic", "state": "Applied"})
    db.applications.create_index("_upload_secret_hash", name="uq_application_upload_secret", unique=False, sparse=True)
    before = db.applications.index_information()
    with pytest.raises(RuntimeIndexError):
        prepare_runtime_indexes(db)
    assert db.applications.index_information() == before
    assert db.applications.find_one() == {"_id": "synthetic", "state": "Applied"}
    assert "uq_internal_users_email" not in db.internal_users.index_information()


def test_operator_refuses_legacy_wrong_name_without_removing_it():
    import mongomock
    from app.runtime_indexes import RuntimeIndexError, prepare_runtime_indexes

    db = mongomock.MongoClient().synthetic_setup
    db.internal_users.create_index("email", unique=True, name=" uq_internal_users_email")
    before = db.internal_users.index_information()
    with pytest.raises(RuntimeIndexError):
        prepare_runtime_indexes(db)
    assert db.internal_users.index_information() == before


def test_runtime_index_cli_requires_explicit_mode_before_connecting(monkeypatch, capsys):
    from app import prepare_runtime_indexes as cli

    def forbidden(*args, **kwargs):
        raise AssertionError("Unexpected database client")

    monkeypatch.setattr(cli, "MongoClient", forbidden)
    assert cli.main([]) == 2
    assert cli.main(["--check", "--prepare"]) == 2
    assert cli.main(["--synthetic-private-input"]) == 2
    assert "synthetic-private-input" not in capsys.readouterr().err


def test_runtime_index_cli_check_is_read_only_and_prepare_is_explicit(monkeypatch, capsys):
    import mongomock
    from app import prepare_runtime_indexes as cli
    from tests.application_support import synthetic_settings

    mongo = mongomock.MongoClient()
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    monkeypatch.setattr(cli, "MongoClient", lambda *args, **kwargs: mongo)
    db = mongo["hiretrack_applications_test"]
    assert cli.main(["--check"]) == 4
    assert "uq_internal_users_email" not in db.internal_users.index_information()
    assert cli.main(["--prepare"]) == 0
    before = {name: db[name].index_information() for name in db.list_collection_names()}
    assert cli.main(["--check"]) == 0
    assert {name: db[name].index_information() for name in db.list_collection_names()} == before
    assert db.internal_users.count_documents({}) == 0
    assert "mongodb://" not in capsys.readouterr().out


def test_runtime_index_cli_sanitizes_connection_failure(monkeypatch, capsys):
    from pymongo.errors import ConnectionFailure
    from app import prepare_runtime_indexes as cli
    from tests.application_support import synthetic_settings

    monkeypatch.setattr(cli, "Settings", synthetic_settings)

    def unavailable(*args, **kwargs):
        raise ConnectionFailure("synthetic-private-connection-value")

    monkeypatch.setattr(cli, "MongoClient", unavailable)
    assert cli.main(["--prepare"]) == 4
    assert "synthetic-private-connection-value" not in capsys.readouterr().err


@pytest.mark.parametrize("mode", ["--check", "--prepare"])
def test_runtime_index_cli_refuses_user_ttl_without_repair(monkeypatch, mode):
    import mongomock
    from app import prepare_runtime_indexes as cli
    from app.runtime_indexes import prepare_runtime_indexes
    from tests.application_support import synthetic_settings

    mongo = mongomock.MongoClient()
    db = mongo.hiretrack_applications_test
    prepare_runtime_indexes(db)
    db.internal_users.drop_index("uq_internal_users_email")
    db.internal_users.create_index("email", name="uq_internal_users_email", unique=True, expireAfterSeconds=0)
    before = {name: db[name].index_information() for name in db.list_collection_names()}
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    monkeypatch.setattr(cli, "MongoClient", lambda *args, **kwargs: mongo)
    assert cli.main([mode]) == 4
    assert {name: db[name].index_information() for name in db.list_collection_names()} == before


def _isolated_index_mongo_uri():
    import os
    import re

    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    if not re.fullmatch(r"mongodb://(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?/?", uri):
        pytest.fail("Index integration requires one credential-free loopback MongoDB seed")
    return uri


@pytest.mark.parametrize("uri", [
    "mongodb://remote.example.test", "mongodb://127.0.0.1:27017,remote.example.test:27017",
    "mongodb://synthetic:synthetic@localhost", "mongodb://localhost/existing",
    "mongodb://localhost/?replicaSet=synthetic", "mongodb://localhost/#synthetic",
])
def test_index_integration_rejects_unsafe_database_before_connection(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    with pytest.raises(pytest.fail.Exception, match="one credential-free loopback"):
        _isolated_index_mongo_uri()


def test_local_mongo_runtime_setup_and_journey_without_index_creation(monkeypatch):
    import secrets
    from pymongo import MongoClient
    from pymongo.collection import Collection
    from pymongo.errors import OperationFailure
    from pydantic import SecretStr
    from app.runtime_indexes import prepare_runtime_indexes, verify_runtime_indexes
    from tests.application_support import MemoryResumeStore
    from tests.candidate_access_support import CaptureCodeSender, candidate_settings, candidate_view, exchange_code, request_code

    uri = _isolated_index_mongo_uri()
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    db = mongo["hiretrack_synthetic_runtime_indexes_" + secrets.token_hex(8)]
    settings = candidate_settings(mongodb_uri=SecretStr(uri), mongodb_database=db.name,
                                  s3_region=None, s3_resume_bucket=None)
    sender = CaptureCodeSender()
    try:
        mongo.admin.command("ping")
        # Explicit simple comparison must survive an existing non-simple default.
        db.create_collection("internal_users", collation={"locale": "en", "strength": 2})
        db.create_collection("applications", collation={"locale": "en", "strength": 2})
        prepare_runtime_indexes(db)
        prepare_runtime_indexes(db)
        verify_runtime_indexes(db)
        assert db.internal_users.count_documents({}) == 0
        job_id = str(db.job_requisitions.insert_one({"title": "Synthetic", "status": "published"}).inserted_id)

        def denied(*args, **kwargs):
            raise OperationFailure("synthetic runtime index privilege denied", code=13)

        with monkeypatch.context() as runtime:
            runtime.setattr(Collection, "create_index", denied)
            with TestClient(create_app(settings, resume_store=MemoryResumeStore(), candidate_code_sender=sender)) as client:
                response = submit(client, job_id)
                assert response.status_code == 201
                application_id = response.json()["application"]["id"]
                assert request_code(client, application_id).status_code == 202
                exchanged = exchange_code(client, application_id, sender.messages[0][1])
                assert exchanged.status_code == 200
                assert candidate_view(client, application_id, exchanged.json()["access_token"]).status_code == 200
        assert db.applications.count_documents({}) == 1
        assert db.applications.find_one()["state"] == "Applied"
    finally:
        mongo.close()  # Own disposable synthetic database; no data cleanup here.


def test_candidate_runtime_composes_ses_and_exchanges_a_private_single_use_code(monkeypatch, caplog):
    import re
    from tests.candidate_access_support import (
        candidate_runtime_environment, candidate_view, exchange_code, request_code,
    )

    with candidate_runtime_environment(monkeypatch) as (client, db, sdk, application_id, _, constructed):
        response = request_code(client, application_id)
        assert response.status_code == 202 and response.content == b""
        assert response.headers["cache-control"] == "no-store"
        assert constructed == ["eu-north-1"]
        assert len(sdk.payloads) == 1
        payload = sdk.payloads[0]
        assert payload["Source"] == "sender@example.com"
        assert payload["Destination"] == {"ToAddresses": ["synthetic@example.com"]}
        code = re.search(r"code is (\d+)", payload["Message"]["Body"]["Text"]["Data"])[1]
        exchanged = exchange_code(client, application_id, code)
        assert exchanged.status_code == 200
        token = exchanged.json()["access_token"]
        view = candidate_view(client, application_id, token)
        assert view.status_code == 200
        assert set(view.json()) == {"id", "job_id", "state", "created_at", "updated_at"}
        assert exchange_code(client, application_id, code).status_code == 401
        persisted = repr({name: list(db[name].find()) for name in db.list_collection_names()})
        assert code not in persisted and token not in persisted
        assert code not in caplog.text and token not in caplog.text
        assert not sdk.closed
    assert sdk.closed


@pytest.mark.parametrize("outcome,expected", [("accepted", "accepted"), ("MessageRejected", "rejected"), ("timeout", "unknown"), ("empty", "unknown")])
def test_candidate_runtime_delivery_is_bounded_and_does_not_retry(monkeypatch, caplog, outcome, expected):
    from tests.candidate_access_support import SyntheticSesClient, candidate_runtime_environment, request_code

    sdk = SyntheticSesClient(outcome=outcome)
    with candidate_runtime_environment(monkeypatch, sdk=sdk) as (client, db, _, application_id, _, _):
        before = db.applications.find_one({"_id": ObjectId(application_id)})
        assert request_code(client, application_id).status_code == 202
        # An immediate repeated request retains the shared cooldown and never
        # retries a known rejection or an uncertain provider outcome.
        assert request_code(client, application_id).status_code == 202
        assert len(sdk.payloads) == 1
        assert db.candidate_access.find_one()["challenge"]["delivery_state"] == expected
        assert db.applications.find_one({"_id": ObjectId(application_id)}) == before
        assert "sensitive-provider-text" not in caplog.text


def test_candidate_runtime_closes_only_its_owned_ses_client(monkeypatch):
    from tests.candidate_access_support import CaptureCodeSender, candidate_runtime_environment, request_code

    injected = CaptureCodeSender()
    with candidate_runtime_environment(monkeypatch, sender=injected) as (client, _, sdk, application_id, app, constructed):
        assert request_code(client, application_id).status_code == 202
        assert app.state.candidate_code_sender is injected
        assert len(injected.messages) == 1
        assert constructed == [] and sdk.payloads == []
    assert not sdk.closed


@pytest.mark.parametrize("sdk_overrides", [{"read_timeout": 0}, {"retries": {"total_max_attempts": 2}}])
def test_candidate_runtime_rejects_and_closes_an_unsafe_ses_client(monkeypatch, caplog, sdk_overrides):
    from tests.candidate_access_support import SyntheticSesClient, candidate_runtime_environment, request_code

    sdk = SyntheticSesClient(**sdk_overrides)
    with candidate_runtime_environment(monkeypatch, sdk=sdk) as (client, db, _, application_id, _, constructed):
        assert request_code(client, application_id).status_code == 503
        assert constructed == ["eu-north-1"]
        assert sdk.closed and not sdk.payloads
        headers, _ = staff_headers(db)
        assert client.get("/v1/applications", headers=headers).status_code == 200
    assert "sender@example.com" not in caplog.text


@pytest.mark.parametrize("overrides", [
    {"candidate_access_enabled": False},
    {"candidate_access_hmac_secret": None},
    {"candidate_access_hmac_secret": "too-short"},
    {"candidate_access_code_ttl_seconds": 601},
    {"candidate_access_max_attempts": 6},
    {"candidate_access_session_ttl_seconds": 901},
    {"candidate_access_request_window_seconds": 901},
    {"candidate_access_request_limit": 4},
    {"candidate_access_request_cooldown_seconds": 61},
    {"candidate_access_ip_request_limit": 21},
    {"ses_region": None},
    {"ses_sender_email": None},
    {"ses_region": None, "ses_sender_email": None},
])
def test_candidate_runtime_invalid_configuration_never_constructs_ses(monkeypatch, overrides):
    from tests.candidate_access_support import candidate_runtime_environment, candidate_settings, request_code

    values = {"ses_region": "eu-north-1", "ses_sender_email": "sender@example.com", **overrides}
    with candidate_runtime_environment(monkeypatch, settings=candidate_settings(**values)) as (client, db, sdk, application_id, _, constructed):
        assert request_code(client, application_id).status_code == 503
        assert request_code(client, "0" * 24).status_code == 503
        assert constructed == [] and sdk.payloads == []
        headers, _ = staff_headers(db)
        assert client.get("/v1/applications", headers=headers).status_code == 200
    assert not sdk.closed


def test_candidate_runtime_missing_database_never_constructs_ses(monkeypatch):
    from tests.candidate_access_support import candidate_runtime_environment, candidate_settings, request_code

    settings = candidate_settings(mongodb_uri=None, ses_region="eu-north-1", ses_sender_email="sender@example.com")
    with candidate_runtime_environment(monkeypatch, settings=settings) as (client, _, sdk, application_id, _, constructed):
        assert request_code(client, application_id).status_code == 503
        assert client.get("/v1/health").json()["database"]["status"] == "not_configured"
        assert constructed == [] and sdk.payloads == []


def test_candidate_runtime_client_failure_is_private_and_preserves_staff(monkeypatch, caplog):
    from tests.candidate_access_support import candidate_runtime_environment, request_code

    failure = RuntimeError("sensitive-runtime-provider-text sender@example.com")
    with candidate_runtime_environment(monkeypatch, construction_error=failure) as (client, db, sdk, application_id, _, constructed):
        response = request_code(client, application_id)
        assert response.status_code == 503
        assert constructed == ["eu-north-1"] and sdk.payloads == []
        headers, _ = staff_headers(db)
        assert client.get("/v1/applications", headers=headers).status_code == 200
        assert "sensitive-runtime-provider-text" not in response.text + caplog.text
        assert "sender@example.com" not in response.text + caplog.text


def test_candidate_runtime_index_failure_sends_nothing(monkeypatch, caplog):
    from tests.candidate_access_support import candidate_runtime_environment, request_code

    with candidate_runtime_environment(monkeypatch) as (client, db, sdk, application_id, app, _):
        def denied(*args, **kwargs):
            raise OperationFailure("sensitive-index-provider-text")
        # Cover readiness failures before and after #158 replaces runtime setup.
        monkeypatch.setattr(db.candidate_access, "create_index", denied)
        monkeypatch.setattr(db.candidate_access, "index_information", denied)
        response = request_code(client, application_id)
        assert response.status_code == 503 and not sdk.payloads
        assert not app.state.candidate_access_indexes_ready
        assert "sensitive-index-provider-text" not in response.text + caplog.text


def test_candidate_runtime_restart_does_not_resend_an_unknown_code(monkeypatch):
    from app import ses_client
    from tests.candidate_access_support import SyntheticSesClient, candidate_runtime_environment, request_code

    with candidate_runtime_environment(monkeypatch, sdk=SyntheticSesClient(outcome="timeout")) as (client, db, first_sdk, application_id, app, _):
        assert request_code(client, application_id).status_code == 202
        before = db.candidate_access.find_one()
        assert before["challenge"]["delivery_state"] == "unknown"
        second_sdk = SyntheticSesClient()
        monkeypatch.setattr(ses_client, "build_ses_client", lambda region: second_sdk)
        with TestClient(create_app(app.state.settings)) as restarted:
            assert db.candidate_access.find_one() == before
            assert request_code(restarted, application_id).status_code == 202
            assert second_sdk.payloads == []
            assert db.candidate_access.find_one() == before
        assert second_sdk.closed
        assert len(first_sdk.payloads) == 1


def test_candidate_runtime_shutdown_failure_is_private_and_closes_database(monkeypatch, caplog):
    from tests.candidate_access_support import SyntheticSesClient, candidate_runtime_environment

    sdk = SyntheticSesClient()
    def broken_close():
        raise RuntimeError("sensitive-shutdown-provider-text")
    monkeypatch.setattr(sdk, "close", broken_close)
    closed = []
    with candidate_runtime_environment(monkeypatch, sdk=sdk) as (_, _, _, _, app, _):
        monkeypatch.setattr(app.state.mongo_client, "close", lambda: closed.append(True))
    assert closed == [True]
    assert "sensitive-shutdown-provider-text" not in caplog.text


def test_candidate_runtime_with_real_sdk_is_offline(monkeypatch, isolated_aws_environment):
    boto3 = pytest.importorskip("boto3")
    from botocore.stub import ANY, Stubber
    from app.ses_client import build_ses_client
    from tests.candidate_access_support import candidate_runtime_environment, request_code

    session = boto3.session.Session(
        aws_access_key_id="SYNTHETIC_NOT_A_REAL_ACCESS_KEY",
        aws_secret_access_key="synthetic-not-a-real-secret-key",
    )
    sdk = build_ses_client("eu-north-1", session=session)
    with Stubber(sdk) as stub:
        stub.add_response("send_email", {"MessageId": "synthetic-sdk-message"}, {
            "Source": "sender@example.com",
            "Destination": {"ToAddresses": ["synthetic@example.com"]},
            "Message": ANY,
        })
        with candidate_runtime_environment(monkeypatch, sdk=sdk) as (client, db, _, application_id, _, _):
            assert request_code(client, application_id).status_code == 202
            assert db.candidate_access.find_one()["challenge"]["delivery_state"] == "accepted"
            stub.assert_no_pending_responses()


@pytest.mark.parametrize("uri", [
    "mongodb://remote.example.test:27017",
    "mongodb://127.0.0.1:27017,remote.example.test:27017",
    "mongodb://synthetic:password@127.0.0.1:27017",
    "mongodb://127.0.0.1:27017/existing-database",
    "mongodb://127.0.0.1:27017/?replicaSet=synthetic",
])
def test_candidate_runtime_mongo_fixture_rejects_unsafe_uri(monkeypatch, uri):
    from tests.candidate_access_support import local_candidate_mongo_uri

    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    with pytest.raises(pytest.fail.Exception, match="one unauthenticated loopback"):
        local_candidate_mongo_uri()


@pytest.mark.parametrize("ambient_bucket", [None, "synthetic-unrelated-bucket"])
def test_candidate_runtime_real_mongo_exchange_and_restart(monkeypatch, caplog, ambient_bucket):
    import re
    import secrets
    from pymongo import MongoClient
    from pydantic import SecretStr
    from unittest.mock import Mock
    from app import main, ses_client
    from tests.candidate_access_support import (
        SyntheticSesClient, candidate_settings, candidate_view, exchange_code,
        local_candidate_mongo_uri, request_code,
    )

    uri = local_candidate_mongo_uri()
    monkeypatch.setenv("S3_REGION", "us-east-1")
    if ambient_bucket is None:
        monkeypatch.delenv("S3_RESUME_BUCKET", raising=False)
    else:
        monkeypatch.setenv("S3_RESUME_BUCKET", ambient_bucket)
    unrelated_s3 = Mock(side_effect=AssertionError("S3 must remain disabled in this local test"))
    monkeypatch.setattr(main, "build_s3_client", unrelated_s3)
    settings = candidate_settings(
        mongodb_uri=SecretStr(uri),
        mongodb_database="hiretrack_synthetic_127_" + secrets.token_hex(8),
        ses_region="eu-north-1", ses_sender_email="sender@example.com",
        s3_region=None, s3_resume_bucket=None,
    )
    first_sdk = SyntheticSesClient()
    monkeypatch.setattr(ses_client, "build_ses_client", lambda region: first_sdk)
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    try:
        mongo.admin.command("ping")
        db = mongo[settings.mongodb_database]
        # Fixture/operator setup precedes the verify-only runtime from #158.
        db.candidate_access.create_index("sessions.token_hash", sparse=True, name="ix_candidate_read_hash")
        db.candidate_access_limits.create_index("expires_at", expireAfterSeconds=0, name="ttl_candidate_limits")
        now = datetime.now(UTC)
        original = {"_id": ObjectId(), "job_id": ObjectId(), "state": "Applied",
                    "candidate": {"email": "synthetic@example.com", "full_name": "Synthetic Candidate"},
                    "created_at": now, "_audit": [{"reason": "Synthetic private rationale"}]}
        db.applications.insert_one(original)
        application_id = str(original["_id"])
        with TestClient(create_app(settings)) as client:
            response = request_code(client, application_id)
            assert response.status_code == 202 and response.content == b""
            assert len(first_sdk.payloads) == 1
            code = re.search(r"code is (\d+)", first_sdk.payloads[0]["Message"]["Body"]["Text"]["Data"])[1]
            with ThreadPoolExecutor(max_workers=6) as pool:
                replies = list(pool.map(lambda _: exchange_code(client, application_id, code), range(6)))
            assert [item.status_code for item in replies].count(200) == 1
            assert [item.status_code for item in replies].count(401) == 5
            token = next(item.json()["access_token"] for item in replies if item.status_code == 200)
        assert first_sdk.closed
        second_sdk = SyntheticSesClient()
        monkeypatch.setattr(ses_client, "build_ses_client", lambda region: second_sdk)
        with TestClient(create_app(settings)) as restarted:
            view = candidate_view(restarted, application_id, token)
            assert view.status_code == 200
            assert set(view.json()) == {"id", "job_id", "state", "created_at"}
            assert exchange_code(restarted, application_id, code).status_code == 401
            assert request_code(restarted, application_id).status_code == 202
            assert second_sdk.payloads == []
        assert second_sdk.closed
        unrelated_s3.assert_not_called()
        assert db.applications.find_one({"_id": original["_id"]})["state"] == "Applied"
        metadata = repr(list(db.candidate_access.find()) + list(db.candidate_access_limits.find()))
        assert code not in metadata + caplog.text and token not in metadata + caplog.text
    finally:
        mongo.close()  # Leave only this generated synthetic database for inspection.
