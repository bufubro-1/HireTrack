"""The reanalysis operation (#100 phase A, docs/architecture/AI_REANALYSIS_CONTRACT.md section 3).

``POST /applications/{application_id}/assessment/reanalysis``: an authenticated human recruiter asks for a new
logical run on the *current* verified resume object. Admission is one conditional ``update_one`` whose filter
fixes everything the decision used, so two requests cannot both admit, a late worker of the replaced run cannot
publish, and a concurrent move to ``Offer`` or ``Rejected`` makes the admission miss. The same write resets the
active-run fields, archives the closing run, records the request for replay and appends one durable audit
intent. Nothing here changes the human pipeline state, its transition history or its notifications, and a
result stays advisory.
"""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from pymongo.errors import PyMongoError

from app.application_workflow import human_audit
from app.applications import aware, object_id, staff_scope, utcnow
from app.recruitment import current_user, database
from app.worker_policy import INITIAL_MVP_POLICY

router = APIRouter()

ACTION = "ai.reanalysis.requested"
ACTIVE_STATES = ("Applied", "Screened", "Technical Interview")
KEY_PATTERN = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
REPLAY_WINDOW = timedelta(hours=24)
ADMISSION_LIMIT = 20
HISTORY_LIMIT = 20
_PUBLISHED = ("completed", "uncertain")
_MISSING = object()


def key_hash(actor_id: str, application_id: str, key: str) -> str:
    """Scope a key to the actor and the application; only this hash is ever stored."""

    return hashlib.sha256(f"hiretrack:reanalysis:v1:{actor_id}:{application_id}:{key}".encode()).hexdigest()


def _require_recruiter(user) -> None:
    roles = set(user.get("roles", []))
    # Same separation as the human transitions: an administrator role never acts as the requester.
    if user.get("actor_type", "human_user") != "human_user" or "recruiter" not in roles or "administrator" in roles:
        raise HTTPException(403, "Forbidden")


def recruiter_only(user: Annotated[dict, Depends(current_user)]):
    _require_recruiter(user)
    return user


def _utc_text(value: datetime) -> str:
    return aware(value).astimezone(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _verified(resume) -> bool:
    return (
        isinstance(resume, dict)
        and isinstance(resume.get("run_id"), str)
        and 0 < len(resume["run_id"]) <= 128
        and isinstance(resume.get("object_version"), str)
        and bool(resume["object_version"])
    )


def _closed(resume) -> bool:
    """A run that no worker will claim again: published, or failed with no retry left."""

    status = resume.get("processing_status")
    if status in _PUBLISHED:
        return True
    if status == "failed":
        attempt = resume.get("attempt")
        retryable = (
            resume.get("anomaly_code") == "PROCESSING_INTERRUPTED"
            and type(attempt) is int
            and attempt < INITIAL_MVP_POLICY.max_attempts
        )
        return not retryable
    return False


def _published(resume) -> bool:
    return isinstance(resume.get("assessment_id"), ObjectId) and resume.get("processing_status") in _PUBLISHED


def _requests(doc) -> list[dict]:
    entries = doc.get("ai_requests")
    if not isinstance(entries, list):
        return []
    return [
        entry for entry in entries
        if isinstance(entry, dict)
        and isinstance(entry.get("key_hash"), str)
        and isinstance(entry.get("run_id"), str)
        and isinstance(entry.get("requested_at"), datetime)
    ]


def find_replay(doc, hashed: str, now: datetime):
    """The original run for a key that is still valid, or None.

    Valid while the run is current and open, and until 24 hours after its terminal time, even after newer runs
    were admitted. A replaced run is read from the terminal metadata archived in its request record, never from
    the display history.
    """

    matching = [entry for entry in _requests(doc) if entry["key_hash"] == hashed]
    if not matching:
        return None
    entry = matching[-1]  # the newest
    resume = doc.get("resume") if isinstance(doc.get("resume"), dict) else {}
    if resume.get("run_id") == entry["run_id"]:
        status = resume.get("processing_status")
        if _closed(resume):
            terminal = resume.get("finished_at")
            if not isinstance(terminal, datetime) or not aware(terminal) + REPLAY_WINDOW > now:
                return None
    else:
        status, terminal = entry.get("terminal_status"), entry.get("terminal_at")
        if not isinstance(status, str) or not isinstance(terminal, datetime) or not aware(terminal) + REPLAY_WINDOW > now:
            return None
    return {
        "run_id": entry["run_id"],
        "run_kind": "reanalysis",
        "processing_status": status,
        "requested_at": _utc_text(entry["requested_at"]),
    }


def check_eligible(doc, now: datetime) -> None:
    """Raise the conflict or limit error for a new admission, in the contract's order."""

    resume = doc.get("resume")
    if not _verified(resume):
        raise HTTPException(409, "No verified resume")
    if doc.get("state") not in ACTIVE_STATES:
        raise HTTPException(409, "The application is no longer in an active pipeline state")
    if not _closed(resume):
        raise HTTPException(409, "A run is active or may still be retried")
    since = now - REPLAY_WINDOW
    if sum(1 for entry in _requests(doc) if aware(entry["requested_at"]) > since) >= ADMISSION_LIMIT:
        raise HTTPException(429, "Too many reanalysis requests")


def _pin(field: str, value) -> dict:
    return {field: {"$exists": False}} if value is _MISSING else {field: value}


def _request_records(doc, resume, hashed: str, user, new_run: str, now: datetime) -> list[dict]:
    records = []
    for entry in _requests(doc):
        entry = dict(entry)
        if entry["run_id"] == resume["run_id"] and "terminal_at" not in entry:
            entry["terminal_status"] = resume.get("processing_status")
            finished = resume.get("finished_at")
            entry["terminal_at"] = finished if isinstance(finished, datetime) else now
        since = now - REPLAY_WINDOW
        terminal = entry.get("terminal_at")
        if aware(entry["requested_at"]) > since or (isinstance(terminal, datetime) and aware(terminal) > since):
            records.append(entry)
    records.append({"key_hash": hashed, "actor_id": str(user["_id"]), "run_id": new_run, "requested_at": now})
    return records


def admit(db, doc, user, hashed: str, now: datetime):
    """One conditional update; returns the response body, or None when the snapshot was no longer current."""

    resume = doc["resume"]
    new_run = secrets.token_hex(16)
    published = _published(resume)
    recorded_input = resume.get("assessment_input")
    finished = resume.get("finished_at")
    closing = {
        "run_id": resume["run_id"],
        "run_kind": resume.get("run_kind", "initial"),
        "processing_status": resume.get("processing_status"),
        "anomaly_code": resume.get("anomaly_code"),
        "assessment_id": resume["assessment_id"] if published else None,
        "requested_at": resume.get("requested_at") or resume.get("verified_at") or now,
        "finished_at": finished if isinstance(finished, datetime) else now,
    }
    fields = {
        "resume.run_id": new_run,
        "resume.processing_status": "pending",
        "resume.attempt": 0,
        "resume.run_kind": "reanalysis",
        "resume.requested_by": str(user["_id"]),
        "resume.requested_at": now,
        "updated_at": now,
        "ai_requests": _request_records(doc, resume, hashed, user, new_run, now),
    }
    if published:
        last = {
            "run_id": resume["run_id"],
            "assessment_id": resume["assessment_id"],
            "processing_status": resume["processing_status"],
            "finished_at": closing["finished_at"],
        }
        if isinstance(recorded_input, dict):
            closing["input"] = last["input"] = recorded_input
        fields["ai_last_result"] = last
    event = human_audit(user, ACTION, application_id=doc["_id"])
    event.update(run_id=new_run, occurred_at=now)
    update = {
        "$set": fields,
        "$unset": {
            f"resume.{name}": ""
            for name in (
                "assessment_id", "assessment_input", "attempts", "started_at", "finished_at",
                "lease_id", "lease_expires_at", "anomaly_code",
            )
        },
        "$push": {"ai_history": {"$each": [closing], "$slice": -HISTORY_LIMIT}, "_audit": event},
    }
    guard = {
        "_id": doc["_id"],
        "state": {"$in": list(ACTIVE_STATES)},
        "resume.run_id": resume["run_id"],
        "resume.processing_status": resume.get("processing_status"),
        "resume.attempt": resume.get("attempt"),
        "resume.object_version": resume["object_version"],
        "resume.lease_id": {"$exists": False},
        **_pin("resume.anomaly_code", resume.get("anomaly_code", _MISSING)),
        **_pin("resume.finished_at", finished if "finished_at" in resume else _MISSING),
        **_pin("resume.assessment_id", resume.get("assessment_id", _MISSING)),
        **_pin("resume.assessment_input", recorded_input if "assessment_input" in resume else _MISSING),
    }
    if not db.applications.update_one(guard, update).modified_count:
        return None
    return {
        "run_id": new_run,
        "run_kind": "reanalysis",
        "processing_status": "pending",
        "requested_at": _utc_text(now),
    }


def _reauthorize(db, user):
    """Check the requester again after a lost race: still active, still a recruiter."""

    current = db.internal_users.find_one({"_id": user["_id"], "active": True})
    if current is None:
        raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    _require_recruiter(current)
    return current


def _application(db, application_id, user):
    doc = db.applications.find_one({"_id": object_id(application_id), **staff_scope(user)})
    if doc is None:
        raise HTTPException(404, "Application not found")
    return doc


@router.post("/applications/{application_id}/assessment/reanalysis")
def request_reanalysis(
    application_id: str,
    request: Request,
    response: Response,
    user: Annotated[dict, Depends(recruiter_only)],
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
):
    db = database(request)
    try:
        doc = _application(db, application_id, user)
        if idempotency_key is None or KEY_PATTERN.fullmatch(idempotency_key) is None:
            raise HTTPException(422, "Idempotency-Key must be 1 to 64 characters from A-Za-z0-9_.:-")
        hashed = key_hash(str(user["_id"]), str(doc["_id"]), idempotency_key)
        now = utcnow()
        replay = find_replay(doc, hashed, now)
        if replay is None:
            check_eligible(doc, now)
            admitted = admit(db, doc, user, hashed, now)
            if admitted is not None:
                response.status_code = 202
                return admitted
            # The write matched nothing: authorize again, read once more and decide with a fresh clock.
            user = _reauthorize(db, user)
            doc = _application(db, application_id, user)
            now = utcnow()
            replay = find_replay(doc, hashed, now)
            if replay is None:
                check_eligible(doc, now)
                raise HTTPException(409, "Application changed; retry")
    except PyMongoError:
        raise HTTPException(503, "Database unavailable") from None
    response.status_code = 200
    return replay
