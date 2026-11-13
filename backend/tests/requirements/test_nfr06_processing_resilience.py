"""FR-05/NFR-06: durable version-bound extraction without sensitive audit text."""

from datetime import UTC, datetime, timedelta

from app.ai.anomalies import StageStatus
from app.ai.pdf_extraction import ExtractionResult
from app.resume_processing import process_one_resume
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import (
    accepted_resume,
    application_environment,
    staff_headers,
)


def test_failed_pdf_preserves_application_and_sanitized_anomaly(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _, _ = accepted_resume(client, store, job_id)
        result = process_one_resume(db, store, lease_seconds=60, max_attempts=3)
        assert result["processing_status"] == "failed" and result["committed"]
        doc = db.applications.find_one({"_id": app_id})
        assert doc["state"] == "Applied"
        assert doc["resume"]["object_version"]
        assert doc["resume"]["anomaly_code"] == "PDF_CORRUPT"
        assert doc["_audit"][0]["anomaly_code"] == "PDF_CORRUPT"
        headers, _ = staff_headers(db)
        visible = client.get(f"/v1/applications/{app_id}", headers=headers).json()
        assert visible["processing_status"] == "failed"
        assert visible["processing_anomaly_code"] == "PDF_CORRUPT"
        assert "object_key" not in visible
        assert process_one_resume(db, store, lease_seconds=60, max_attempts=3) is None


def test_worker_reads_verified_version_despite_later_overwrite(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _, target = accepted_resume(client, store, job_id, make_pdf([LONG_EN]))
        original = db.applications.find_one()["resume"]["object_version"]
        store.put(target["object_key"], b"not the verified object")
        result = process_one_resume(db, store, lease_seconds=60, max_attempts=3)
        assert result["processing_status"] == "completed"
        assert store.reads[-1] == (target["object_key"], original)
        doc = db.applications.find_one({"_id": app_id})
        assert LONG_EN not in repr(doc)
        assert "text" not in doc["resume"]


def test_interrupted_storage_retries_same_run(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))
        store.available = False
        first = process_one_resume(db, store, lease_seconds=60, max_attempts=3)
        assert first["processing_status"] == "failed"
        store.available = True
        second = process_one_resume(db, store, lease_seconds=60, max_attempts=3)
        assert second["processing_status"] == "completed"
        assert first["run_id"] == second["run_id"]
        assert db.applications.find_one()["resume"]["attempt"] == 2


def test_stale_lease_reclaimed_and_obsolete_worker_cannot_commit(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))
        now = datetime.now(UTC)
        recovered = []

        def interrupted_extractor(data):
            recovered.append(
                process_one_resume(
                    db,
                    store,
                    lease_seconds=60,
                    max_attempts=3,
                    clock=lambda: now + timedelta(seconds=61),
                )
            )
            return ExtractionResult(StageStatus.FAILED, "", 0)

        original = process_one_resume(
            db,
            store,
            lease_seconds=60,
            max_attempts=3,
            clock=lambda: now,
            extractor=interrupted_extractor,
        )
        assert not original["committed"]
        assert recovered[0]["committed"]
        assert recovered[0]["run_id"] == original["run_id"]
        assert db.applications.find_one()["resume"]["processing_status"] == "completed"
        doc = db.applications.find_one()
        assert len(doc["_audit"]) == 2
        assert [attempt["status"] for attempt in doc["resume"]["attempts"]] == [
            "failed",
            "completed",
        ]
        assert doc["resume"]["attempts"][0]["anomaly_code"] == "PROCESSING_INTERRUPTED"


def test_parser_exception_content_never_persisted(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id)

        def sensitive_parser(data):
            raise RuntimeError("synthetic-private-provider-content")

        process_one_resume(
            db, store, lease_seconds=60, max_attempts=3, extractor=sensitive_parser
        )
        assert "synthetic-private-provider-content" not in repr(
            db.applications.find_one()
        )


def test_crash_on_last_attempt_becomes_visible_failure(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _, _ = accepted_resume(client, store, job_id)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume.processing_status": "processing",
                    "resume.lease_id": "synthetic-expired",
                    "resume.lease_expires_at": datetime.now(UTC) - timedelta(seconds=1),
                    "resume.attempt": 3,
                }
            },
        )
        assert process_one_resume(db, store, lease_seconds=60, max_attempts=3) is None
        doc = db.applications.find_one()
        assert doc["resume"]["processing_status"] == "failed"
        assert doc["resume"]["anomaly_code"] == "PROCESSING_INTERRUPTED"
        assert "lease_id" not in doc["resume"]
        assert len(doc["_audit"]) == 1
