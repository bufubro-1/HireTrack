"""Durable extraction claims for a separately reviewed worker deployment.

No worker is launched by the web process. Call process_one_resume from the
selected worker runtime with approved lease/retry limits. Reclaimed attempts
keep the same logical run id; only the current lease may commit a result.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, timedelta

from pymongo import ReturnDocument

from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.audit import ai_source_fields, build_ai_audit_event, resume_audit_reference
from app.ai.pdf_extraction import PdfRejected, extract_text, validate_pdf_bytes
from app.applications import utcnow
from app.resume_storage import StorageUnavailable


def _aware(value):
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def renew_lease(db, application_id, lease_id, **options) -> bool:
    """``renew_lease_until`` reduced to whether the lease is still held."""

    return renew_lease_until(db, application_id, lease_id, **options) is not None


def renew_lease_until(
    db,
    application_id,
    lease_id,
    *,
    lease_seconds: int,
    max_lease_seconds: int,
    clock=utcnow,
):
    """Extend a live claim, never beyond ``started_at + max_lease_seconds``.

    Returns the lease expiry the caller now holds (the persisted value, including when the
    ceiling leaves nothing more to grant or another renewal already granted more) and None once
    the lease has been lost: it expired, another worker took the job, or the job is finished. An
    expired lease is never revived, so a worker that was reclaimed cannot resurrect its claim;
    the fenced commit in ``process_one_resume`` stays the final guard.
    """
    if lease_seconds < 1 or max_lease_seconds < lease_seconds:
        raise ValueError("Positive lease and a maximum runtime of at least one lease are required")
    now = clock()
    held = {
        "_id": application_id,
        "resume.lease_id": lease_id,
        "resume.processing_status": "processing",
        "resume.lease_expires_at": {"$gt": now},
    }
    doc = db.applications.find_one(held)
    if doc is None:
        return None
    resume = doc["resume"]
    ceiling = _aware(resume["started_at"]) + timedelta(seconds=max_lease_seconds)
    wanted = min(_aware(now) + timedelta(seconds=lease_seconds), ceiling)
    if wanted <= _aware(resume["lease_expires_at"]):
        return _aware(resume["lease_expires_at"])
    # Monotonic: write only while the stored expiry is still live and earlier than the
    # grant, so an older renewal cannot shorten a newer one.
    extend = {**held, "resume.lease_expires_at": {"$gt": now, "$lt": wanted}}
    renewed = db.applications.update_one(
        extend, {"$set": {"resume.lease_expires_at": wanted}}
    )
    if renewed.matched_count:
        return wanted
    # Not written: either another renewal already granted at least as much (still held),
    # or the lease was lost between the read and the write.
    current = db.applications.find_one(held)
    return None if current is None else _aware(current["resume"]["lease_expires_at"])


def claim_resume_job(
    db, *, lease_seconds: int, max_attempts: int, application_id=None, clock=utcnow, should_stop=None
):
    """Close expired claims, then claim one pending or interrupted job.

    Returns ``(document, lease_id)`` for the claimed job (attempt already incremented)
    or None when nothing is claimable. Shared by the extraction and assessment workers.
    ``should_stop()`` is checked after the expired-claim scan, just before the new claim, so a
    stop requested during the scan writes no lease and spends no attempt.
    """
    if lease_seconds < 1 or max_attempts < 1:
        raise ValueError("Explicit positive worker policy is required")
    now = clock()
    # A crash on the final allowed attempt must become visible, rather than
    # leaving an unclaimable job permanently marked processing.
    stale = {
        "resume.processing_status": "processing",
        "resume.lease_expires_at": {"$lte": now},
    }
    if application_id is not None:
        stale["_id"] = application_id
    for expired in db.applications.find(stale):
        event = build_ai_audit_event(
            action="ai.text_extraction.failed",
            entity_id=str(expired["_id"]),
            input_reference=resume_audit_reference(expired["resume"]),
            anomaly_code=AnomalyCode.PROCESSING_INTERRUPTED,
            occurred_at=now,
        )
        event.update(ai_source_fields(
            str(expired["_id"]), expired["resume"].get("run_id"), expired["resume"]["attempt"],
            "text_extraction", 1, "interrupted",
        ))
        db.applications.update_one(
            {
                "_id": expired["_id"],
                "resume.lease_id": expired["resume"]["lease_id"],
                "resume.processing_status": "processing",
                # Revalidate at the write: a renewal after the scan makes this a no-op.
                "resume.lease_expires_at": {"$lte": now},
            },
            {
                "$set": {
                    "resume.processing_status": "failed",
                    "resume.anomaly_code": "PROCESSING_INTERRUPTED",
                    "resume.finished_at": now,
                    "updated_at": now,
                },
                "$push": {
                    "_audit": event,
                    "resume.attempts": {
                        "attempt": expired["resume"]["attempt"],
                        "status": "failed",
                        "anomaly_code": "PROCESSING_INTERRUPTED",
                        "started_at": expired["resume"].get(
                            "started_at", expired["resume"]["verified_at"]
                        ),
                        "finished_at": now,
                    },
                },
                "$unset": {"resume.lease_id": "", "resume.lease_expires_at": ""},
            },
        )
    query = {
        "resume.attempt": {"$lt": max_attempts},
        "$or": [
            {"resume.processing_status": "pending"},
            {
                "resume.processing_status": "failed",
                "resume.anomaly_code": "PROCESSING_INTERRUPTED",
            },
        ],
    }
    if application_id is not None:
        query["_id"] = application_id
    lease_id = secrets.token_hex(16)
    # Last check before the claim write: a stop during the scan or the claim preparation spends no attempt.
    if should_stop is not None and should_stop():
        return None
    doc = db.applications.find_one_and_update(
        query,
        {
            "$set": {
                "resume.processing_status": "processing",
                "resume.started_at": now,
                "resume.lease_id": lease_id,
                "resume.lease_expires_at": now + timedelta(seconds=lease_seconds),
            },
            "$inc": {"resume.attempt": 1},
        },
        sort=[("_id", 1)],
        return_document=ReturnDocument.AFTER,
    )
    if doc is None:
        return None
    return doc, lease_id


def read_verified_object(store, resume) -> bytes:
    """Read exactly the verified object version and check it against the accepted upload.

    Raises StorageUnavailable when the store cannot serve it and PdfRejected when the
    bytes are not the verified PDF (type, version, size or digest differ), or when the record
    carries no usable version: the store is then never asked, because a missing version would
    mean "the current one" to the storage adapter.
    """
    version = resume.get("object_version")
    if not isinstance(version, str) or not version:
        raise PdfRejected()
    stored = store.read(resume["object_key"], version)
    validate_pdf_bytes(stored.data)
    if (
        stored.version != version
        or stored.content_type != "application/pdf"
        or len(stored.data) != resume["size_bytes"]
        or not hmac.compare_digest(hashlib.sha256(stored.data).hexdigest(), resume["sha256"])
    ):
        raise PdfRejected()
    return stored.data


def process_one_resume(
    db,
    store,
    *,
    lease_seconds: int,
    max_attempts: int,
    application_id=None,
    clock=utcnow,
    extractor=extract_text,
):
    """Claim one pending/stale/interrupted job and persist sanitized results.

    A process crash leaves a renewable durable lease. Duplicate workers may
    repeat computation after expiry, but cannot create another logical run or
    commit an obsolete result. No external AI provider is called here.
    """
    claimed = claim_resume_job(
        db,
        lease_seconds=lease_seconds,
        max_attempts=max_attempts,
        application_id=application_id,
        clock=clock,
    )
    if claimed is None:
        return None
    doc, lease_id = claimed
    resume = doc["resume"]
    anomaly = None
    try:
        result = extractor(read_verified_object(store, resume))
        status, anomaly = result.status, result.anomaly_code
    except StorageUnavailable:
        status, anomaly = StageStatus.FAILED, AnomalyCode.PROCESSING_INTERRUPTED
    except Exception:  # noqa: BLE001 - parser errors are mapped without retaining their content
        # Never persist parser/provider exception strings or input content.
        status, anomaly = StageStatus.FAILED, AnomalyCode.PDF_CORRUPT
    finished = clock()
    event = build_ai_audit_event(
        action="ai.text_extraction.failed"
        if status == StageStatus.FAILED
        else "ai.text_extraction.completed",
        entity_id=str(doc["_id"]),
        input_reference=resume_audit_reference(resume),
        anomaly_code=anomaly,
        occurred_at=finished,
    )
    event.update(ai_source_fields(
        str(doc["_id"]), resume.get("run_id"), resume["attempt"], "text_extraction", 1, status,
    ))
    fields = {
        "resume.processing_status": str(status),
        "resume.finished_at": finished,
        "updated_at": finished,
    }
    if anomaly is not None:
        fields["resume.anomaly_code"] = str(anomaly)
    update = {
        "$set": fields,
        "$push": {
            "_audit": event,
            "resume.attempts": {
                "attempt": resume["attempt"],
                "status": str(status),
                "started_at": resume["started_at"],
                "finished_at": finished,
                **({"anomaly_code": str(anomaly)} if anomaly is not None else {}),
            },
        },
        "$unset": {"resume.lease_id": "", "resume.lease_expires_at": ""},
    }
    if anomaly is None:
        update["$unset"]["resume.anomaly_code"] = ""
    committed = db.applications.update_one(
        {
            "_id": doc["_id"],
            "resume.lease_id": lease_id,
            "resume.processing_status": "processing",
        },
        update,
    )
    return {
        "application_id": str(doc["_id"]),
        "run_id": resume["run_id"],
        "processing_status": str(status),
        "committed": bool(committed.modified_count),
    }
