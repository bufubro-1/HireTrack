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


def test_list_limit_and_unsupported_filters(monkeypatch):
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
        assert (
            client.get("/v1/applications?state=Applied", headers=headers).status_code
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
