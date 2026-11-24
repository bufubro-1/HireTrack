"""``latest_run`` and ``last_successful`` of the assessment response (#100 phase A, contract section 4).

The existing top-level fields keep describing the latest run. This adds the run's own metadata and the result
that was last *published*, with its date and provenance, so a pending, processing or failed newer run never
replaces an older published result. The result is selected only through an explicit published pointer: the
active run's ``resume.assessment_id`` when it is ``completed`` or ``uncertain``, otherwise ``ai_last_result``.
Its identity (document id, application, run) and its recorded input are checked against the reference, and
there is no fallback to any other document.

Every status in the response is the effective status of the one existing serializer, so the top-level status,
``latest_run.processing_status`` and ``last_successful.processing_status`` agree.
"""

from __future__ import annotations

from datetime import datetime

from bson import ObjectId
from pydantic import ValidationError

from app.ai.provenance import job_criteria_version, validate_assessment_input
from app.applications import utc_text

_PUBLISHED = ("completed", "uncertain")
_MISSING = object()
NONE = {"state": "none", "unavailable_reason": None}


def _unavailable(reason: str) -> dict:
    return {"state": "unavailable", "unavailable_reason": reason}


def _has_run(resume) -> bool:
    run_id = resume.get("run_id") if isinstance(resume, dict) else None
    return isinstance(run_id, str) and 0 < len(run_id) <= 128


def latest_run(doc, top: dict):
    """The active run's metadata, or None before any run exists."""

    resume = doc.get("resume")
    if not _has_run(resume):
        return None
    requested = resume.get("requested_at")
    if not isinstance(requested, datetime):
        requested = resume.get("verified_at")
    if not isinstance(requested, datetime):
        requested = doc["created_at"]
    finished = resume.get("finished_at")
    return {
        "run_id": resume["run_id"],
        "run_kind": "reanalysis" if resume.get("run_kind") == "reanalysis" else "initial",
        "processing_status": top["processing_status"],
        "anomaly_code": top.get("anomaly_code"),
        "requested_at": utc_text(requested),
        "finished_at": utc_text(finished) if isinstance(finished, datetime) else None,
    }


def _active_candidate(doc):
    """The active run's published reference, ``None`` when the run is not published, or ``"invalid"``."""

    resume = doc.get("resume")
    if not (_has_run(resume) and resume.get("processing_status") in _PUBLISHED and "assessment_id" in resume):
        return None
    if not isinstance(resume["assessment_id"], ObjectId):
        return "invalid"
    return {
        "assessment_id": resume["assessment_id"],
        "run_id": resume["run_id"],
        "expected": resume.get("assessment_input", _MISSING),
        "published_at": resume.get("finished_at"),
    }


def _candidate(doc):
    """The published reference to read, ``None`` when there is none, or the string ``"invalid"``."""

    active = _active_candidate(doc)
    if active is not None:
        return active
    if "ai_last_result" not in doc:
        return None
    last = doc["ai_last_result"]
    if not isinstance(last, dict) or not isinstance(last.get("assessment_id"), ObjectId) or not isinstance(last.get("run_id"), str):
        return "invalid"
    return {
        "assessment_id": last["assessment_id"],
        "run_id": last["run_id"],
        "expected": last.get("input", _MISSING),
        "published_at": last.get("finished_at"),
    }


def _verified_input(expected, actual):
    """``(ok, input)``: ``input`` is None for a legacy result with no recorded input on either side."""

    if expected is _MISSING and actual is _MISSING:
        return True, None
    if expected is _MISSING or actual is _MISSING:
        return False, None
    try:
        expected, actual = validate_assessment_input(expected), validate_assessment_input(actual)
    except ValueError:
        return False, None
    return (expected == actual), actual


def _current_criteria_version(db, doc):
    job = db.job_requisitions.find_one({"_id": doc.get("job_id")})
    if not isinstance(job, dict):
        return None
    qualifications = job.get("qualifications") or {}
    if not isinstance(qualifications, dict):
        return None
    try:
        return job_criteria_version(list(qualifications.get("required", [])), list(qualifications.get("preferred", [])))
    except (TypeError, ValueError):
        return None


def _flags(db, doc, recorded):
    if recorded is None:
        return None, None
    current_object = (doc.get("resume") or {}).get("object_version")
    resume_flag = recorded["object_version"] == current_object if isinstance(current_object, str) and current_object else None
    current_criteria = _current_criteria_version(db, doc)
    criteria_flag = recorded["job_criteria_version"] == current_criteria if current_criteria is not None else None
    return resume_flag, criteria_flag


def _verify(doc, candidate, record, stored_model):
    """``(reason, recorded_input)``: the reason is None when every read check passes."""

    if record is None:
        return "reference_missing", None
    if record.get("application_id") != doc["_id"] or record.get("run_id") != candidate["run_id"]:
        return "reference_mismatch", None
    ok, recorded = _verified_input(candidate["expected"], record.get("input", _MISSING))
    if not ok:
        return "reference_mismatch", None
    try:
        stored = stored_model.model_validate(record)
    except ValidationError:
        return "schema_mismatch", None
    if stored.processing_status.value not in _PUBLISHED:
        return "reference_mismatch", None
    if not isinstance(candidate["published_at"], datetime):
        return "reference_mismatch", None
    return None, recorded


def active_input_unverified(db, doc) -> bool:
    """True when the active run's published document is found and identified, but its recorded input does not
    match the input recorded on the reference (missing on one side, malformed or different).

    The top level of the response then shows no content: it must not expose a result that ``last_successful``
    reports as unavailable. A missing document, another run's document or an invalid one keep their existing
    top-level behavior (the pointer-only rule of DEL-03-02-D01).
    """

    candidate = _active_candidate(doc)
    if candidate is None or candidate == "invalid":
        return False
    record = db.ai_assessments.find_one({"_id": candidate["assessment_id"]})
    if record is None or record.get("application_id") != doc["_id"] or record.get("run_id") != candidate["run_id"]:
        return False
    return not _verified_input(candidate["expected"], record.get("input", _MISSING))[0]


def last_successful(db, doc, *, view, stored_model) -> dict:
    """The last published result and its read state: ``available``, ``none`` or ``unavailable``."""

    candidate = _candidate(doc)
    if candidate is None:
        return dict(NONE)
    if candidate == "invalid":
        return _unavailable("reference_mismatch")
    record = db.ai_assessments.find_one({"_id": candidate["assessment_id"]})
    reason, recorded = _verify(doc, candidate, record, stored_model)
    if reason is not None:
        return _unavailable(reason)
    published_at = candidate["published_at"]
    # The same serializer and allowlist as the existing response, applied to this run's own document.
    body = view({**doc, "resume": {"run_id": candidate["run_id"]}}, record)
    resume_flag, criteria_flag = _flags(db, doc, recorded)
    provenance = {"resume_version_is_current": resume_flag, "job_criteria_is_current": criteria_flag}
    for name in ("model_version", "prompt_version", "schema_version"):
        if isinstance(body.get(name), str):
            provenance[name] = body[name]
    resume = doc.get("resume")
    return {
        "state": "available",
        "unavailable_reason": None,
        "run_id": candidate["run_id"],
        "result_date": utc_text(published_at),
        "processing_status": body["processing_status"],
        "is_latest": _has_run(resume) and resume["run_id"] == candidate["run_id"],
        "provenance": provenance,
        "assessment": body,
    }


def history_fields(db, doc, top: dict, *, view, stored_model) -> dict:
    return {
        "latest_run": latest_run(doc, top),
        "last_successful": last_successful(db, doc, view=view, stored_model=stored_model),
    }
