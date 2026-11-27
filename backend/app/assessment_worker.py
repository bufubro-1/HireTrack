"""Durable worker step that runs the AI pipeline and publishes its result by pointer.

DEL-03-02 and DEL-03-02-D01 (option C). One claim covers the whole pipeline for the
verified resume object. Every finished attempt stores its own minimized ai_assessments
document, but only the fenced application update publishes it: that update names the
document in ``resume.assessment_id`` and succeeds only for the current lease, the same
logical run, the ``processing`` status and an unexpired lease. Expiry is strict and judged
at publication time, after the document has been stored: a write at the exact expiry
instant, or after time lost in storage, is refused. A stale or crashed attempt therefore
leaves, at worst, an identifiable orphan document that nothing points to.

The result also records its input (``app.ai.provenance``): the verified resume object version and the
version of the criteria the attempt asked about, on the assessment document and, in the same fenced update,
on ``resume.assessment_input`` (#100 phase A).

This module never changes the human-controlled application state, its transition history
or notifications, and never initiates Offer or Rejected. The caller chooses the provider
and states whether the data is real; the real-data guard runs before anything is claimed.
No worker is launched by the web process and the reader still has to honor the pointer
before this step is enabled (DEL-03-02-D01 conditions 2 and 3).
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Iterator

from bson import ObjectId
from pymongo.errors import PyMongoError

from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.audit import ai_source_fields, build_ai_audit_event, resume_audit_reference
from app.ai.embeddings import (
    EmbeddingMetadata,
    prepare_embedding_document,
    prepare_job_embedding_document,
)
from app.ai.pdf_extraction import PdfRejected
from app.ai.pipeline import Embedder, LeaseLost, run_assessment_pipeline
from app.ai.provenance import assessment_input, job_criteria_version
from app.ai.provider import AiProvider, ensure_provider_allowed
from app.ai.runner import ProviderError, ProviderTimeout, SchemaMismatch
from app.applications import utcnow
from app.attempt_watchdog import AttemptWatchdog
from app.recruitment import QualificationSet
from app.resume_processing import (
    claim_resume_job,
    read_verified_object,
    renew_lease_until,
)
from app.resume_storage import StorageUnavailable
from app.worker_policy import WorkerPolicy

_PUBLISHED = {StageStatus.COMPLETED.value, StageStatus.UNCERTAIN.value}


def _qualifications(db, application) -> tuple[list[str], list[str]]:
    job = db.job_requisitions.find_one({"_id": application["job_id"]}) or {}
    qualifications = job.get("qualifications") or {}
    return list(qualifications.get("required", [])), list(qualifications.get("preferred", []))


def _declared_timeouts(provider, embedder) -> list[float]:
    """Call timeouts the provider and the optional embedder declare, if they declare any.

    The embedder may be a bound method of a different provider (for example another
    GeminiProvider), so its own attribute and the object it belongs to are both inspected.
    A declared value must be a positive finite number; anything else is refused. An object
    that declares nothing is not checked.
    """

    declared: list[float] = []
    for candidate in (provider, embedder, getattr(embedder, "__self__", None)):
        value = getattr(candidate, "timeout_seconds", None)
        if value is None:
            continue
        if (
            isinstance(value, bool)
            or not isinstance(value, int | float)
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError("declared provider timeout must be a positive finite number")
        declared.append(float(value))
    return declared


def process_one_assessment(
    db,
    store,
    provider: AiProvider,
    *,
    policy: WorkerPolicy,
    real_data: bool,
    application_id=None,
    embedder: Embedder | None = None,
    embedding_metadata: EmbeddingMetadata | None = None,
    clock: Callable = utcnow,
    sleep: Callable[[float], None] = time.sleep,
    should_stop: Callable[[], bool] | None = None,
    watchdog: AttemptWatchdog | None = None,
):
    """Claim one job, run the pipeline on the verified object and publish by pointer.

    Returns None when nothing is claimable; otherwise a dict with ``application_id``,
    ``run_id``, ``processing_status``, ``assessment_id`` (the published document, if any),
    ``anomaly_code`` (only when the finished attempt has one) and ``committed`` (False when this
    attempt lost its lease or its window and published nothing). The policy is an explicit, validated WorkerPolicy (no defaults). It is
    checked, together with the declared call timeouts of the provider and of the optional
    embedder and the real-data guard, before any state changes: a timeout above the policy is
    refused.

    An optional ``watchdog`` (``app.attempt_watchdog``) is checked before anything is claimed
    (a rejected prerequisite consumes no claim), armed from the persisted lease once the claim
    succeeds, postponed to the expiry every successful renewal holds and disarmed when the
    attempt ends, however it ends. Without one nothing changes.
    """
    if not isinstance(policy, WorkerPolicy):
        raise TypeError("policy must be a WorkerPolicy")
    if embedding_metadata is not None and (
        not isinstance(embedding_metadata, EmbeddingMetadata) or not embedding_metadata.is_supported()
    ):
        raise ValueError("embedding_metadata must be a supported EmbeddingMetadata")
    if any(value > policy.provider_timeout_seconds for value in _declared_timeouts(provider, embedder)):
        raise ValueError("provider timeout exceeds the worker policy")
    if watchdog is not None:
        if not isinstance(watchdog, AttemptWatchdog):
            raise ValueError("watchdog must be an AttemptWatchdog")
        watchdog.ensure_ready()
    ensure_provider_allowed(provider, real_data=real_data)
    claimed = claim_resume_job(
        db,
        lease_seconds=policy.lease_seconds,
        max_attempts=policy.max_attempts,
        application_id=application_id,
        clock=clock,
        should_stop=should_stop,
    )
    if claimed is None:
        return None
    doc, lease_id = claimed
    resume = doc["resume"]
    if watchdog is not None:
        watchdog.arm(lease_expires_at=resume["lease_expires_at"], now=clock())
    try:
        return _run_claimed(
            db,
            store,
            provider,
            policy,
            real_data,
            embedder,
            embedding_metadata,
            clock,
            sleep,
            watchdog,
            doc,
            lease_id,
        )
    finally:
        if watchdog is not None:
            watchdog.disarm()


def _run_claimed(
    db,
    store,
    provider,
    policy,
    real_data,
    embedder,
    embedding_metadata,
    clock,
    sleep,
    watchdog,
    doc,
    lease_id,
):
    resume = doc["resume"]
    identity = {"application_id": str(doc["_id"]), "run_id": resume["run_id"]}

    def heartbeat() -> bool:
        expiry = renew_lease_until(
            db,
            doc["_id"],
            lease_id,
            lease_seconds=policy.lease_seconds,
            max_lease_seconds=policy.max_lease_seconds,
            clock=clock,
        )
        if expiry is not None and watchdog is not None:
            watchdog.extend(lease_expires_at=expiry, now=clock())  # now: after the response arrived
        return expiry is not None

    result = None
    provenance = None
    try:
        pdf_bytes = read_verified_object(store, resume)
        required, preferred = _qualifications(db, doc)
        # What this attempt actually used: the verified object version and the criteria it asks about.
        provenance = assessment_input(resume["object_version"], required, preferred)
        result = run_assessment_pipeline(
            application_id=identity["application_id"],
            run_id=resume["run_id"],
            pdf_bytes=pdf_bytes,
            required=required,
            preferred=preferred,
            provider=provider,
            embedder=embedder,
            real_data=real_data,
            input_reference=resume_audit_reference(resume),
            sleep=sleep,
            clock=clock,
            heartbeat=heartbeat,
        )
    except LeaseLost:
        # Another worker owns the run now; write nothing.
        return {**identity, "processing_status": "processing", "assessment_id": None, "committed": False}
    except StorageUnavailable:
        anomaly = AnomalyCode.PROCESSING_INTERRUPTED
    except PdfRejected:
        anomaly = AnomalyCode.PDF_CORRUPT
    except Exception:  # noqa: BLE001 - never persist exception text or input content
        anomaly = AnomalyCode.PROCESSING_INTERRUPTED

    finished = clock()  # when the pipeline result existed; only dates the failure event below
    if result is not None:
        status, anomaly = result.processing_status, result.anomaly_code
        events, stages = result.audit_events, result.stages()
        for event, stage_attempt in zip(events, result.attempts, strict=True):
            event.update(ai_source_fields(
                identity["application_id"], resume["run_id"], resume["attempt"],
                stage_attempt.stage, stage_attempt.attempt, stage_attempt.status,
            ))
    else:
        status, stages = StageStatus.FAILED.value, None
        events = [
            build_ai_audit_event(
                action="ai.text_extraction.failed",
                entity_id=identity["application_id"],
                input_reference=resume_audit_reference(resume),
                anomaly_code=anomaly,
                occurred_at=finished,
            )
        ]
        events[0].update(ai_source_fields(
            identity["application_id"], resume["run_id"], resume["attempt"],
            "text_extraction", 1, status,
        ))

    assessment_id = None
    if result is not None and status in _PUBLISHED:
        # Stored first, visible only once the fenced update below names it.
        document = result.to_persistence(attempt=resume["attempt"], input=provenance)
        db.ai_assessments.insert_one(document)
        assessment_id = document["_id"]
        if (
            embedding_metadata is not None
            and result.embedding is not None
            and result.versions.get("embedding_model_version") == embedding_metadata.model
        ):
            # Best-effort private vector persistence before the fenced pointer update;
            # failures never block assessment publication or leak vector/driver details.
            try:
                embedding_doc = prepare_embedding_document(
                    application_id=doc["_id"],
                    run_id=resume["run_id"],
                    assessment_id=assessment_id,
                    job_id=doc["job_id"],
                    vector=result.embedding,
                    metadata=embedding_metadata,
                    created_at=result.created_at,
                )
                db.ai_embeddings.insert_one(embedding_doc)
            except (PyMongoError, ValueError):
                pass
        for event in reversed(events):
            if event["action"] == "ai.assessment.generated":
                event["output_reference"] = str(assessment_id)
                break

    # Write-time clock: read after the document is stored and immediately before the fenced
    # update, so time spent in storage counts against the lease. Everything the commit records
    # and the expiry predicate use this instant, never the pipeline's finish time.
    committed_at = clock()
    fields = {
        "resume.processing_status": status,
        "resume.finished_at": committed_at,
        "updated_at": committed_at,
    }
    if anomaly is not None:
        fields["resume.anomaly_code"] = str(anomaly)
    if assessment_id is not None:
        fields["resume.assessment_id"] = assessment_id
        fields["resume.assessment_input"] = provenance  # the application-owned record of the expected input
    attempt = {
        "attempt": resume["attempt"],
        "status": status,
        "started_at": resume["started_at"],
        "finished_at": committed_at,
    }
    if anomaly is not None:
        attempt["anomaly_code"] = str(anomaly)
    if stages is not None:
        attempt["stages"] = stages
    update = {
        "$set": fields,
        "$push": {"_audit": {"$each": events}, "resume.attempts": attempt},
        "$unset": {"resume.lease_id": "", "resume.lease_expires_at": ""},
    }
    if anomaly is None:
        update["$unset"]["resume.anomaly_code"] = ""
    committed = db.applications.update_one(
        {
            "_id": doc["_id"],
            "resume.run_id": resume["run_id"],
            "resume.lease_id": lease_id,
            "resume.processing_status": "processing",
            "resume.lease_expires_at": {"$gt": committed_at},
        },
        update,
    )
    outcome = {
        **identity,
        "processing_status": status,
        "assessment_id": str(assessment_id) if assessment_id is not None and committed.modified_count else None,
        "committed": bool(committed.modified_count),
    }
    if anomaly is not None:
        outcome["anomaly_code"] = str(anomaly)
    return outcome


def _published_jobs_for_embedding(db, retry_after: dict[ObjectId, float]) -> Iterator[dict]:
    now = time.monotonic()
    retryable = []
    unseen = set(retry_after)
    for job in db.job_requisitions.find({"status": "published"}, {"qualifications": 1}):
        job_id = job.get("_id")
        if not isinstance(job_id, ObjectId):
            continue
        unseen.discard(job_id)
        if job_id not in retry_after:
            yield job
        elif retry_after[job_id] <= now:
            retryable.append(job)

    for job_id in unseen:
        del retry_after[job_id]
    # Give untried requisitions priority, then retry the oldest failures first.
    yield from sorted(retryable, key=lambda job: retry_after[job["_id"]])


def sync_one_job_embedding(
    db,
    provider,
    *,
    embedding_metadata: EmbeddingMetadata,
    real_data: bool,
    clock: Callable = utcnow,
    retry_after: dict[ObjectId, float] | None = None,
) -> dict | None:
    """Persist one missing published-requisition embedding for the active matching space.

    Processes at most one published requisition per call so application assessment claims stay
    responsive. A worker keeps retry deadlines across calls so a job-specific failure cannot
    starve other requisitions. Never leaks raw vectors or provider/driver exception details.
    """

    if not isinstance(embedding_metadata, EmbeddingMetadata) or not embedding_metadata.is_supported():
        raise ValueError("embedding_metadata must be a supported EmbeddingMetadata")
    ensure_provider_allowed(provider, real_data=real_data)
    embed_job = getattr(provider, "embed_job", None)
    if not callable(embed_job):
        return None

    if retry_after is None:
        retry_after = {}
    for job in _published_jobs_for_embedding(db, retry_after):
        job_id = job["_id"]
        retry_after.pop(job_id, None)
        qualifications = job.get("qualifications") or {}
        if not isinstance(qualifications, dict):
            continue
        required = list(qualifications.get("required") or [])
        preferred = list(qualifications.get("preferred") or [])
        if not any(isinstance(item, str) and item.strip() for item in required + preferred):
            continue
        try:
            criteria_version = job_criteria_version(required, preferred)
            key = {
                "job_id": job_id,
                "job_criteria_version": criteria_version,
                **embedding_metadata.document_fields(),
            }
            if db.ai_job_embeddings.find_one(key, {"_id": 1}) is not None:
                continue
            vector = embed_job(QualificationSet(required=required, preferred=preferred))
            doc = prepare_job_embedding_document(
                job_id=job_id,
                job_criteria_version=criteria_version,
                vector=vector,
                metadata=embedding_metadata,
                created_at=clock(),
            )
            db.ai_job_embeddings.update_one(key, {"$setOnInsert": doc}, upsert=True)
        except ProviderTimeout:
            return {
                "job_id": str(job_id),
                "status": "failed",
                "anomaly_code": AnomalyCode.PROVIDER_TIMEOUT.value,
            }
        except ProviderError:
            return {
                "job_id": str(job_id),
                "status": "failed",
                "anomaly_code": AnomalyCode.PROVIDER_ERROR.value,
            }
        except (SchemaMismatch, ValueError, PyMongoError):
            retry_after[job_id] = time.monotonic() + 60.0
            return {
                "job_id": str(job_id),
                "status": "failed",
                "anomaly_code": AnomalyCode.EMBEDDING_FAILED.value,
            }
        return {
            "job_id": str(job_id),
            "job_criteria_version": criteria_version,
            "status": "completed",
        }
    return None
