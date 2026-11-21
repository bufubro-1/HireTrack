"""Application submission, scoped staff reads and verified resume intake.

Upload grants and the accepted resume/job are embedded in the application so
verification, linking and durable job creation are one compare-and-set write.
There is one accepted resume and one logical extraction run per application.
No raw PDF bytes, extracted text, signed URLs or plaintext grants are stored.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pymongo import ReturnDocument

from app.ai.pdf_extraction import MAX_PDF_BYTES, PdfRejected, validate_pdf_bytes
from app.recruitment import current_user, database, parse_cursor
from app.resume_storage import ResumeStore, StorageUnavailable
from app.runtime_indexes import RuntimeIndexError, verify_application_indexes

router = APIRouter()

PipelineState = Literal["Applied", "Screened", "Technical Interview", "Offer", "Rejected"]


class CandidateContact(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    full_name: str = Field(min_length=1, max_length=160)
    email: EmailStr = Field(max_length=254)
    phone: str | None = Field(default=None, min_length=7, max_length=32)


class ApplicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str = Field(pattern=r"^[a-fA-F0-9]{24}$")
    candidate: CandidateContact


class ResumeUploadInitiation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    filename: str = Field(min_length=5, max_length=255, pattern=r"^.+[.][pP][dD][fF]$")
    content_type: str = Field(pattern=r"^application/pdf$")
    size_bytes: int = Field(ge=1, le=MAX_PDF_BYTES, strict=True)
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")

    @field_validator("sha256")
    @classmethod
    def normalized_digest(cls, value):
        return value.lower()


def utcnow():
    return datetime.now(UTC)


def aware(value: datetime):
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value


def utc_text(value: datetime) -> str:
    """UTC RFC 3339 with a trailing Z and whole seconds, the format of every new #100 date field."""

    return aware(value).astimezone(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def object_id(value: str):
    try:
        return ObjectId(value)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(404, "Application not found") from None


def public_application(doc):
    result = {
        "id": str(doc["_id"]),
        "workflow_revision": doc.get("workflow_revision", 0),
        "job_id": str(doc["job_id"]),
        "candidate": doc["candidate"],
        "state": doc["state"],
        "created_at": aware(doc["created_at"]),
        "updated_at": aware(doc["updated_at"]),
    }
    if "resume" in doc:
        result["processing_status"] = doc["resume"]["processing_status"]
        if doc["resume"].get("anomaly_code"):
            result["processing_anomaly_code"] = doc["resume"]["anomaly_code"]
    return result


def upload_policy(request: Request):
    settings = request.app.state.settings
    values = (
        settings.application_upload_secret_ttl_seconds,
        settings.resume_upload_url_ttl_seconds,
        settings.resume_completion_ttl_seconds,
        settings.resume_upload_max_attempts,
    )
    if any(value is None for value in values):
        raise HTTPException(503, "Application upload policy unavailable")
    return values


def resume_store(request: Request) -> ResumeStore:
    store = request.app.state.resume_store
    if store is None:
        raise HTTPException(503, "Resume storage unavailable")
    return store


def verify_grant(db, application_id, token, *, completion=False):
    if not token or len(token) > 512:
        raise HTTPException(401, "Invalid upload credentials")
    # Resolve by hash before comparing application scope: valid cross-application
    # credentials are 404, whereas unknown credentials are consistently 401.
    prefix = "_upload.completion" if completion else "_upload_secret"
    doc = db.applications.find_one({prefix + "_hash": digest(token)})
    if (
        doc is None
        or aware(
            doc[prefix + "_expires_at"]
            if not completion
            else doc["_upload"]["completion_expires_at"]
        )
        <= utcnow()
    ):
        raise HTTPException(401, "Invalid upload credentials")
    if doc["_id"] != object_id(application_id):
        raise HTTPException(404, "Application not found")
    return doc


@router.post("/applications", status_code=201)
def create_application(body: ApplicationCreate, request: Request):
    secret_ttl, _, _, _ = upload_policy(request)
    resume_store(request)
    db = database(request)
    if (
        db.job_requisitions.find_one(
            {"_id": ObjectId(body.job_id), "status": "published"}
        )
        is None
    ):
        raise HTTPException(404, "Published job not found")
    now = utcnow()
    secret = secrets.token_urlsafe(32)
    # No TTL index on applications: grant expiry must never delete a candidate's
    # application. Missing legacy grants are excluded from uniqueness checks.
    try:
        verify_application_indexes(db.applications)
    except RuntimeIndexError:
        raise HTTPException(503, "Application intake unavailable") from None
    doc = {
        "_id": ObjectId(),
        "job_id": ObjectId(body.job_id),
        "candidate": body.candidate.model_dump(exclude_none=True),
        "state": "Applied",
        "created_at": now,
        "updated_at": now,
        "_upload_attempts": 0,
        "_upload_secret_hash": digest(secret),
        "_upload_secret_expires_at": now + timedelta(seconds=secret_ttl),
    }
    db.applications.insert_one(doc)
    return {"application": public_application(doc), "upload_secret": secret}


def application_reader(user: Annotated[dict, Depends(current_user)]):
    if not set(user.get("roles", [])) & {
        "recruiter",
        "hiring_manager",
        "interviewer",
        "administrator",
    }:
        raise HTTPException(403, "Forbidden")
    return user


def staff_scope(user, *, assigned=False):
    if assigned:
        if "interviewer" not in user["roles"]:
            raise HTTPException(403, "Forbidden")
        return {"interviewer_ids": user["_id"]}
    if set(user["roles"]) & {"recruiter", "hiring_manager", "administrator"}:
        return {}
    # Read-only membership representation; no assignment mutation API is added.
    return {"interviewer_ids": user["_id"]}


def is_transition_actor(user):
    roles = set(user.get("roles", []))
    return (
        user.get("actor_type", "human_user") == "human_user"
        and "administrator" not in roles
        and bool(roles & {"recruiter", "hiring_manager"})
    )


def can_transition_application(db, doc, user):
    if not is_transition_actor(user):
        return False
    if "recruiter" in user["roles"]:
        return True
    return db.job_requisitions.find_one(
        {"_id": doc["job_id"], "responsible_manager_ids": user["_id"]}, {"_id": 1}
    ) is not None


def audit_admin_read(db, user, documents):
    if "administrator" in user["roles"]:
        ids = [doc["_id"] for doc in documents]
        if ids:
            db.applications.update_many(
                {"_id": {"$in": ids}},
                {
                    "$push": {
                        "_audit": {
                            "source_operation_id": ObjectId(),
                            "actor_type": "human_user",
                            "actor_id": str(user["_id"]),
                            "action": "application.viewed",
                            "occurred_at": utcnow(),
                        }
                    }
                },
            )


LIST_QUERY_PARAMETERS = frozenset({"limit", "cursor", "job_id", "state", "scope"})


@router.get("/applications")
def list_applications(
    request: Request,
    user: Annotated[dict, Depends(application_reader)],
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = Query(default=None, min_length=1, max_length=24),
    job_id: str | None = Query(default=None, pattern=r"^[a-fA-F0-9]{24}$"),
    state: PipelineState | None = Query(default=None),
    scope: Literal["assigned"] | None = None,
):
    # Unknown or repeated parameters must not be silently ignored.
    params = request.query_params
    if set(params) - LIST_QUERY_PARAMETERS or any(
        len(params.getlist(name)) > 1 for name in params
    ):
        raise HTTPException(422, "Unsupported application query")
    if scope == "assigned":
        if "interviewer" not in user["roles"]:
            raise HTTPException(403, "Forbidden")
        read_scope = {"interviewer_ids": user["_id"]}
    else:
        read_scope = staff_scope(user)
    filters = {}
    clauses = [read_scope, parse_cursor(cursor)]
    if job_id is not None:
        filters["job_id"] = job_id.lower()
        clauses.append({"job_id": ObjectId(job_id)})
    if state is not None:
        filters["state"] = state
        clauses.append({"state": state})
    # Role scope, keyset cursor and filters must all hold; $and keeps them
    # from overwriting each other when they constrain the same field.
    clauses = [clause for clause in clauses if clause]
    query = {"$and": clauses} if clauses else {}
    db = database(request)
    docs = list(db.applications.find(query).sort("_id", 1).limit(limit + 1))
    has_more = len(docs) > limit
    docs = docs[:limit]
    audit_admin_read(db, user, docs)
    return {
        "items": [public_application(doc) for doc in docs],
        "filters": filters,
        "next_cursor": str(docs[-1]["_id"]) if has_more else None,
    }


@router.get("/applications/{application_id}")
def get_application(
    application_id: str,
    request: Request,
    user: Annotated[dict, Depends(application_reader)],
    scope: Literal["assigned"] | None = Query(default=None),
):
    db = database(request)
    doc = db.applications.find_one(
        {"_id": object_id(application_id), **staff_scope(user, assigned=scope == "assigned")}
    )
    if doc is None:
        raise HTTPException(404, "Application not found")
    audit_admin_read(db, user, [doc])
    return {
        **public_application(doc),
        "can_transition": scope is None and can_transition_application(db, doc, user),
    }


@router.post("/applications/{application_id}/resume-upload-initiation", status_code=201)
def initiate_resume(
    body: ResumeUploadInitiation,
    application_id: str,
    request: Request,
    secret: Annotated[str | None, Header(alias="X-Application-Upload-Secret")] = None,
):
    db = database(request)
    doc = verify_grant(db, application_id, secret)
    _, url_ttl, completion_ttl, max_attempts = upload_policy(request)
    store = resume_store(request)
    if "resume" in doc:
        raise HTTPException(409, "Resume already accepted")
    if doc["_upload_attempts"] >= max_attempts:
        raise HTTPException(429, "Upload attempt limit reached")
    now = utcnow()
    if aware(doc["_upload_secret_expires_at"]) <= now:
        raise HTTPException(401, "Invalid upload credentials")
    intent_id = secrets.token_hex(16)
    key = f"resumes/{doc['_id']}/{intent_id}.pdf"
    token = secrets.token_urlsafe(32)
    try:
        target = store.create_target(key, body.sha256, url_ttl)
    except StorageUnavailable:
        raise HTTPException(503, "Resume storage unavailable") from None
    # Signing can outlast the caller's start grant; do not issue a new intent
    # after that grant has expired or retire a concurrently rejected intent.
    if aware(doc["_upload_secret_expires_at"]) <= utcnow():
        raise HTTPException(401, "Invalid upload credentials")
    intent = {
        "id": intent_id,
        "object_key": key,
        "size_bytes": body.size_bytes,
        "sha256": body.sha256,
        "put_expires_at": target.expires_at,
        "completion_hash": digest(token),
        "completion_expires_at": now + timedelta(seconds=completion_ttl),
        "state": "awaiting_upload",
    }
    result = db.applications.update_one(
        {
            "_id": doc["_id"],
            "resume": {"$exists": False},
            "_upload_attempts": doc["_upload_attempts"],
            **({
                "_upload.id": doc["_upload"]["id"],
                "_upload.state": doc["_upload"]["state"],
            } if "_upload" in doc else {"_upload": {"$exists": False}}),
        },
        {
            "$set": {"_upload": intent},
            "$inc": {"_upload_attempts": 1},
            **(
                {
                    "$push": {
                        "_retired_uploads": {
                            **{field: doc["_upload"][field] for field in (
                                "id", "object_key", "state", "completion_expires_at",
                                "rejected_version", "rejected_at",
                            ) if field in doc["_upload"]},
                            # Legacy expiry is unknown, never derived from a token.
                            "put_expires_at": doc["_upload"].get("put_expires_at"),
                        }
                    }
                }
                if "_upload" in doc
                else {}
            ),
        },
    )
    if not result.modified_count:
        raise HTTPException(409, "Upload changed; retry initiation")
    return {
        "object_key": key,
        "upload_url": target.url,
        "upload_headers": target.headers,
        "expires_at": target.expires_at,
        "completion_token": token,
        "completion_expires_at": intent["completion_expires_at"],
    }


@router.post("/applications/{application_id}/resume-upload-completion", status_code=202)
def complete_resume(
    application_id: str,
    request: Request,
    token: Annotated[str | None, Header(alias="X-Upload-Completion-Token")] = None,
):
    db = database(request)
    doc = verify_grant(db, application_id, token, completion=True)
    upload_policy(request)
    intent = doc["_upload"]
    if "resume" in doc:
        return {
            "application_id": application_id,
            "processing_status": doc["resume"]["processing_status"],
        }
    if intent["state"] != "awaiting_upload":
        raise HTTPException(422, "Upload rejected; initiate a new upload")
    store = resume_store(request)
    try:
        stored = store.read(intent["object_key"])
        if not stored.version:
            raise StorageUnavailable()
        valid = (
            stored.content_type == "application/pdf"
            and len(stored.data) == intent["size_bytes"]
            and hmac.compare_digest(
                hashlib.sha256(stored.data).hexdigest(), intent["sha256"]
            )
        )
        try:
            validate_pdf_bytes(stored.data)
        except PdfRejected:
            valid = False
        if not valid:
            # Retain the private current version: deleting it can make a still
            # valid create-only PUT reusable. Cleanup is a separate reviewed gate.
            rejected = db.applications.update_one(
                {
                    "_id": doc["_id"],
                    "_upload.id": intent["id"],
                    "_upload.state": "awaiting_upload",
                    "resume": {"$exists": False},
                },
                {"$set": {
                    "_upload.state": "rejected",
                    "_upload.rejected_version": stored.version,
                    "_upload.rejected_at": utcnow(),
                }},
            )
            if not rejected.modified_count:
                current = db.applications.find_one({
                    "_id": doc["_id"],
                    "_upload.id": intent["id"],
                    "_upload.state": "rejected",
                    "resume": {"$exists": False},
                })
                if current is None:
                    raise HTTPException(409, "Upload changed; retry initiation")
            raise HTTPException(422, "Invalid PDF upload")
    except StorageUnavailable:
        raise HTTPException(503, "Resume storage unavailable") from None
    now = utcnow()
    resume = {
        "object_key": intent["object_key"],
        "object_version": stored.version,
        "content_type": stored.content_type,
        "size_bytes": len(stored.data),
        "sha256": intent["sha256"],
        "verified_at": now,
        "run_id": intent["id"],
        "processing_status": "pending",
        "attempt": 0,
    }
    accepted = db.applications.find_one_and_update(
        {
            "_id": doc["_id"],
            "_upload.id": intent["id"],
            "_upload.state": "awaiting_upload",
            "resume": {"$exists": False},
        },
        {"$set": {"resume": resume, "_upload.state": "accepted", "updated_at": now}},
        return_document=ReturnDocument.AFTER,
    )
    if accepted is None:
        accepted = db.applications.find_one(
            {"_id": doc["_id"], "resume.run_id": intent["id"]}
        )
        if accepted is None:
            raise HTTPException(409, "Upload changed; retry initiation")
    return {
        "application_id": application_id,
        "processing_status": accepted["resume"]["processing_status"],
    }
