"""Email-verified, application-scoped read access; no staff authorization.

Challenges and live sessions share one owning document. Conditional revisions
serialize consumption with resends across processes. Rate counters live in a
separate collection; TTL cleanup is never an authorization boundary.
"""

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal

from bson import ObjectId
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    Response,
)
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.applications import aware
from app.recruitment import database

router = APIRouter()
bearer = HTTPBearer(auto_error=False)
NO_STORE = {"Cache-Control": "no-store"}
CODE_TTL, MAX_ATTEMPTS, SESSION_TTL = 600, 5, 900
WINDOW, REQUEST_LIMIT, COOLDOWN, IP_LIMIT = 900, 3, 60, 20


class AccessRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    application_id: str = Field(pattern=r"^[a-fA-F0-9]{24}$")
    email: EmailStr = Field(max_length=254)


class AccessExchange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_id: str = Field(pattern=r"^[a-fA-F0-9]{24}$")
    code: str = Field(min_length=1, max_length=128, repr=False)


class CandidateView(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    job_id: str
    state: Literal["Applied", "Screened", "Technical Interview", "Offer", "Rejected"]
    created_at: datetime
    updated_at: datetime | None = None


def utcnow():
    return datetime.now(UTC)


def invalid_access():
    return HTTPException(
        401,
        "Invalid candidate credentials",
        headers={**NO_STORE, "WWW-Authenticate": "Bearer"},
    )


def code_hmac(key: bytes, purpose: str, *values: str):
    # Length-prefixed components keep application/code/counter purposes distinct.
    message = "".join(f"{len(value)}:{value}" for value in (purpose, *values))
    return hmac.new(key, message.encode(), hashlib.sha256).hexdigest()


def candidate_access_configured(settings) -> bool:
    """Share the existing opt-in/security policy between startup and requests."""
    actual = (
        settings.candidate_access_code_ttl_seconds,
        settings.candidate_access_max_attempts,
        settings.candidate_access_session_ttl_seconds,
        settings.candidate_access_request_window_seconds,
        settings.candidate_access_request_limit,
        settings.candidate_access_request_cooldown_seconds,
        settings.candidate_access_ip_request_limit,
    )
    secret = settings.candidate_access_hmac_secret
    return (
        settings.candidate_access_enabled
        and secret is not None
        and actual
        == (
            CODE_TTL,
            MAX_ATTEMPTS,
            SESSION_TTL,
            WINDOW,
            REQUEST_LIMIT,
            COOLDOWN,
            IP_LIMIT,
        )
        and len(secret.get_secret_value().encode()) >= 32
    )


def policy(request: Request):
    settings = request.app.state.settings
    sender = getattr(request.app.state, "candidate_code_sender", None)
    if not candidate_access_configured(settings) or sender is None:
        raise HTTPException(503, "Candidate access unavailable", headers=NO_STORE)
    db = database(request)
    if not getattr(request.app.state, "candidate_access_indexes_ready", False):
        db.candidate_access.create_index(
            "sessions.token_hash", sparse=True, name="ix_candidate_read_hash"
        )
        db.candidate_access_limits.create_index(
            "expires_at", expireAfterSeconds=0, name="ttl_candidate_limits"
        )
        request.app.state.candidate_access_indexes_ready = True
    return db, settings.candidate_access_hmac_secret.get_secret_value().encode(), sender


def reserve_limit(collection, key, now, maximum, cooldown=0):
    try:
        collection.update_one(
            {"_id": key},
            {
                "$setOnInsert": {
                    "generation": secrets.token_hex(16),
                    "revision": 0,
                    "events": [],
                }
            },
            upsert=True,
        )
    except DuplicateKeyError:
        pass  # Another process initialized this same counter.
    cutoff = now - timedelta(seconds=WINDOW)
    for _ in range(16):
        doc = collection.find_one({"_id": key})
        if doc is None:
            return False  # Concurrent TTL removal is a conservative denial.
        events = [aware(event) for event in doc["events"] if aware(event) > cutoff]
        if len(events) >= maximum or (
            events and now < max(events) + timedelta(seconds=cooldown)
        ):
            return False
        result = collection.update_one(
            # TTL recreation can reuse a revision, but never this incarnation.
            {
                "_id": key,
                "generation": doc.get("generation"),
                "revision": doc["revision"],
            },
            {
                "$set": {
                    "events": [*events, now],
                    "expires_at": now + timedelta(seconds=WINDOW),
                },
                "$inc": {"revision": 1},
            },
        )
        if result.modified_count:
            return True
    return False


def deliver_code(db, sender, application_id, challenge_id, recipient, code):
    query = {
        "_id": application_id,
        "challenge.id": challenge_id,
        "challenge.delivery_state": "pending",
        "challenge.expires_at": {"$gt": utcnow()},
    }
    try:
        result = db.candidate_access.update_one(
            query,
            {
                "$set": {
                    "challenge.delivery_state": "started",
                    "challenge.send_started_at": utcnow(),
                }
            },
        )
        if not result.modified_count:
            return
        try:
            outcome = sender.send_code(
                recipient=recipient, code=code, expires_in=CODE_TTL
            )
        except (
            Exception
        ):  # No raw SDK error or email payload may escape a background task.
            outcome = "unknown"
        if outcome not in {"accepted", "rejected", "unknown"}:
            outcome = "unknown"
        db.candidate_access.update_one(
            {"_id": application_id, "challenge.id": challenge_id},
            {
                "$set": {
                    "challenge.delivery_state": outcome,
                    "challenge.send_finished_at": utcnow(),
                }
            },
        )
    except PyMongoError:
        # A persisted unfinished attempt is uncertain; it is never auto-replayed.
        return


@router.post("/candidate-access-requests", status_code=202)
def request_candidate_access(
    body: AccessRequest, request: Request, background_tasks: BackgroundTasks
):
    db, key, sender = policy(request)
    accepted = Response(status_code=202, headers=NO_STORE)
    if request.client is None:
        raise HTTPException(503, "Candidate access unavailable", headers=NO_STORE)
    now = utcnow()
    application_id = ObjectId(body.application_id)
    email = str(body.email).strip().lower()
    try:
        # Reserve before matching; different IDs/emails and spoofed forwarding
        # headers cannot bypass the trusted ASGI peer's shared source budget.
        for purpose, value, maximum, cooldown in (
            ("source", request.client.host, IP_LIMIT, 0),
            ("application", str(application_id), REQUEST_LIMIT, COOLDOWN),
            ("email", email, REQUEST_LIMIT, COOLDOWN),
        ):
            if not reserve_limit(
                db.candidate_access_limits,
                code_hmac(key, purpose, value),
                now,
                maximum,
                cooldown,
            ):
                return accepted
        application = db.applications.find_one(
            {"_id": application_id}, {"candidate.email": 1}
        )
        if (
            application is None
            or str(application.get("candidate", {}).get("email", "")).strip().lower()
            != email
        ):
            return accepted
        db.candidate_access.update_one(
            {"_id": application_id},
            {"$setOnInsert": {"revision": 0, "sessions": []}},
            upsert=True,
        )
        code = f"{secrets.randbelow(100_000_000):08d}"
        challenge_id = secrets.token_hex(16)
        for _ in range(16):
            doc = db.candidate_access.find_one({"_id": application_id})
            if doc is None:
                return accepted
            challenge = {
                "id": challenge_id,
                "code_hmac": code_hmac(
                    key, "code", str(application_id), challenge_id, code
                ),
                "expires_at": now + timedelta(seconds=CODE_TTL),
                "failed_attempts": 0,
                "consumed": False,
                "delivery_state": "pending",
            }
            sessions = [
                session
                for session in doc["sessions"]
                if aware(session["expires_at"]) > now
            ]
            result = db.candidate_access.update_one(
                {"_id": application_id, "revision": doc["revision"]},
                {
                    "$set": {"challenge": challenge, "sessions": sessions},
                    "$inc": {"revision": 1},
                },
            )
            if result.modified_count:
                background_tasks.add_task(
                    deliver_code,
                    db,
                    sender,
                    application_id,
                    challenge_id,
                    application["candidate"]["email"],
                    code,
                )
                break
    except PyMongoError:
        # Match-dependent persistence failures must not become existence signals.
        return accepted
    return accepted


@router.post("/candidate-access-sessions")
def create_candidate_session(
    body: AccessExchange, request: Request, response: Response
):
    db, key, _ = policy(request)
    application_id = ObjectId(body.application_id)
    for _ in range(16):
        doc = db.candidate_access.find_one({"_id": application_id})
        now = utcnow()
        challenge = doc.get("challenge") if doc else None
        if (
            not challenge
            or challenge["consumed"]
            or aware(challenge["expires_at"]) <= now
            or challenge["failed_attempts"] >= MAX_ATTEMPTS
        ):
            raise invalid_access()
        supplied = code_hmac(
            key, "code", str(application_id), challenge["id"], body.code
        )
        query = {
            "_id": application_id,
            "revision": doc["revision"],
            "challenge.expires_at": {"$gt": now},
            "challenge.failed_attempts": {"$lt": MAX_ATTEMPTS},
            "challenge.consumed": False,
        }
        if not hmac.compare_digest(challenge["code_hmac"], supplied):
            if db.candidate_access.update_one(
                query, {"$inc": {"challenge.failed_attempts": 1, "revision": 1}}
            ).modified_count:
                raise invalid_access()
            continue
        token = secrets.token_urlsafe(32)
        sessions = [
            session for session in doc["sessions"] if aware(session["expires_at"]) > now
        ]
        sessions.append(
            {
                "token_hash": hashlib.sha256(token.encode()).hexdigest(),
                "expires_at": now + timedelta(seconds=SESSION_TTL),
            }
        )
        result = db.candidate_access.update_one(
            query,
            {
                "$set": {"challenge.consumed": True, "sessions": sessions},
                "$inc": {"revision": 1},
            },
        )
        if result.modified_count:
            response.headers.update(NO_STORE)
            return {
                "access_token": token,
                "token_type": "bearer",
                "expires_in": SESSION_TTL,
            }
    raise invalid_access()


@router.get(
    "/applications/{application_id}/candidate-view",
    response_model=CandidateView,
    response_model_exclude_none=True,
)
def get_candidate_view(
    application_id: str,
    request: Request,
    response: Response,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    db, _, _ = policy(request)
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not 20 <= len(credentials.credentials) <= 128
    ):
        raise invalid_access()
    token_hash = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    grant = db.candidate_access.find_one(
        {
            "sessions": {
                "$elemMatch": {
                    "token_hash": token_hash,
                    "expires_at": {"$gt": utcnow()},
                }
            }
        },
        {"_id": 1},
    )
    if grant is None:
        raise invalid_access()
    if str(grant["_id"]) != application_id.lower():
        raise HTTPException(404, "Application not found", headers=NO_STORE)
    application = db.applications.find_one(
        {"_id": grant["_id"]},
        {"job_id": 1, "state": 1, "created_at": 1, "updated_at": 1},
    )
    if application is None:
        raise HTTPException(404, "Application not found", headers=NO_STORE)
    response.headers.update(NO_STORE)
    return CandidateView(
        id=str(application["_id"]),
        job_id=str(application["job_id"]),
        state=application["state"],
        created_at=aware(application["created_at"]),
        updated_at=aware(application["updated_at"])
        if application.get("updated_at")
        else None,
    )
