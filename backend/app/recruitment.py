"""Authenticated requisition access for the first API slice."""

from datetime import UTC, datetime, timedelta
from functools import lru_cache
from hashlib import sha256
import re
import secrets
from typing import Annotated

import bcrypt
import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.runtime_indexes import RuntimeIndexError, verify_staff_session_indexes
from app.user_identity import LoginRequest, RoleAssignment, UserCreate, UserIndexError, normalize_email, verify_user_indexes

router = APIRouter()
bearer = HTTPBearer(auto_error=False)
STAFF_SESSION_COOKIE = "hiretrack_staff_restore"
STAFF_SESSION_SECONDS = 15 * 60


@lru_cache(maxsize=1)
def _dummy_hash() -> bytes:
    """Return a per-process random bcrypt digest for constant-work invalid-login checks."""
    return bcrypt.hashpw(secrets.token_bytes(32), bcrypt.gensalt())


class QualificationSet(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    required: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(default_factory=list, max_length=30)
    preferred: list[Annotated[str, Field(min_length=1, max_length=200)]] = Field(default_factory=list, max_length=30)


class RequisitionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=20, max_length=20000)
    location: str = Field(min_length=2, max_length=160)
    employment_type: str = Field(min_length=2, max_length=80)
    qualifications: QualificationSet


class RequisitionPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, min_length=20, max_length=20000)
    location: str | None = Field(default=None, min_length=2, max_length=160)
    employment_type: str | None = Field(default=None, min_length=2, max_length=80)
    qualifications: QualificationSet | None = None


def database(request: Request):
    db = request.app.state.mongo_database
    if db is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return db


def signing_key(request: Request) -> str:
    secret = request.app.state.settings.jwt_secret
    if secret is None or len(secret.get_secret_value().encode()) < 32:
        raise HTTPException(status_code=503, detail="Authentication unavailable")
    return secret.get_secret_value()


def invalid_credentials():
    return HTTPException(status_code=401, detail="Invalid credentials", headers={"WWW-Authenticate": "Bearer"})


def public_user(user: dict) -> dict:
    result = {"id": str(user["_id"]), "email": user["email"], "roles": user["roles"], "active": user["active"]}
    if user.get("display_name"):
        result["display_name"] = user["display_name"]
    return result


def current_user(request: Request, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required", headers={"WWW-Authenticate": "Bearer"})
    key = signing_key(request)
    try:
        claims = jwt.decode(credentials.credentials, key, algorithms=["HS256"], options={"require": ["exp", "iat", "sub"]})
        user_id = ObjectId(claims["sub"])
    except (jwt.InvalidTokenError, InvalidId, ValueError, TypeError):
        raise invalid_credentials() from None
    try:
        user = database(request).internal_users.find_one({"_id": user_id, "active": True})
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if not user:
        raise invalid_credentials()
    return user


def staff_cookie_options(request: Request) -> dict:
    return {
        "path": f"{request.app.state.settings.api_prefix}/auth",
        "secure": True,
        "httponly": True,
        "samesite": "strict",
    }


def staff_cookie_origin(request: Request) -> bool:
    origin = request.headers.get("origin", "")
    return (
        origin.startswith("https://")
        and origin in request.app.state.settings.cors_origin_list
        and request.headers.get("sec-fetch-site") == "same-origin"
    )


def staff_cookie_digest(request: Request) -> str | None:
    value = request.cookies.get(STAFF_SESSION_COOKIE, "")
    if re.fullmatch(r"[A-Za-z0-9_-]{43}", value):
        return sha256(value.encode()).hexdigest()
    return None


def issue_staff_token(user_id: ObjectId, now: datetime, expires_at: datetime, key: str) -> dict:
    token = jwt.encode({"sub": str(user_id), "iat": now, "exp": expires_at}, key, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "expires_in": int((expires_at - now).total_seconds())}


@router.post("/auth/login")
def login(body: LoginRequest, request: Request, response: Response):
    origin = request.headers.get("origin")
    if origin is not None and origin not in request.app.state.settings.cors_origin_list:
        raise HTTPException(status_code=403, detail="Forbidden origin")
    key = signing_key(request)
    db = database(request)
    try:
        user = db.internal_users.find_one({"email": normalize_email(body.email), "active": True})
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    password = body.password.encode()
    try:
        stored_hash = user["password_hash"].encode() if user else _dummy_hash()
        valid = bcrypt.checkpw(password[:72], stored_hash) and len(password) <= 72 and bool(user)
    except (ValueError, TypeError, KeyError, AttributeError):
        bcrypt.checkpw(password[:72], _dummy_hash())
        valid = False
    if not valid:
        raise invalid_credentials()
    now = datetime.now(UTC).replace(microsecond=0)
    expires_at = now + timedelta(seconds=STAFF_SESSION_SECONDS)
    if staff_cookie_origin(request):
        try:
            verify_staff_session_indexes(db)
        except RuntimeIndexError:
            raise HTTPException(status_code=503, detail="Authentication unavailable") from None
        previous = staff_cookie_digest(request)
        if previous:
            db.staff_sessions.delete_one({"_id": previous})
        credential = secrets.token_urlsafe(32)
        db.staff_sessions.insert_one({"_id": sha256(credential.encode()).hexdigest(), "user_id": user["_id"], "expires_at": expires_at})
        response.set_cookie(STAFF_SESSION_COOKIE, credential, max_age=STAFF_SESSION_SECONDS, **staff_cookie_options(request))
        response.headers["X-Staff-Session-Restorable"] = "true"
    return issue_staff_token(user["_id"], now, expires_at, key)


@router.post("/auth/restore")
def restore_staff_session(request: Request):
    if not staff_cookie_origin(request):
        raise HTTPException(status_code=403, detail="Forbidden origin")
    digest = staff_cookie_digest(request)
    if digest is None:
        raise invalid_credentials()
    now = datetime.now(UTC).replace(microsecond=0)
    db = database(request)
    session = db.staff_sessions.find_one({"_id": digest, "expires_at": {"$gt": now}})
    if session is None:
        raise invalid_credentials()
    user = db.internal_users.find_one({"_id": session["user_id"], "active": True})
    if user is None:
        raise invalid_credentials()
    try:
        RoleAssignment(roles=user.get("roles"))
    except ValidationError:
        raise invalid_credentials() from None
    expires_at = session["expires_at"].replace(tzinfo=UTC)
    return issue_staff_token(user["_id"], now, expires_at, signing_key(request))


@router.post("/auth/logout", status_code=204)
def logout_staff_session(request: Request):
    if not staff_cookie_origin(request):
        raise HTTPException(status_code=403, detail="Forbidden origin")
    digest = staff_cookie_digest(request)
    if digest is not None:
        database(request).staff_sessions.delete_one({"_id": digest})
    response = Response(status_code=204)
    response.delete_cookie(STAFF_SESSION_COOKIE, **staff_cookie_options(request))
    return response


@router.get("/auth/me")
def me(user: Annotated[dict, Depends(current_user)]):
    return public_user(user)


def require_manager(user: Annotated[dict, Depends(current_user)]):
    if not set(user.get("roles", [])) & {"recruiter", "administrator"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user


def require_requisition_reader(user: Annotated[dict, Depends(current_user)]):
    if not set(user.get("roles", [])) & {"recruiter", "administrator", "hiring_manager"}:
        raise HTTPException(status_code=403, detail="Forbidden")
    return user


def require_admin(user: Annotated[dict, Depends(current_user)]):
    if "administrator" not in user.get("roles", []):
        raise HTTPException(status_code=403, detail="Forbidden")
    return user


@router.get("/roles")
def list_roles(user: Annotated[dict, Depends(require_admin)]):
    return [{"name": name} for name in ("recruiter", "hiring_manager", "interviewer", "administrator")]


@router.get("/users")
def list_users(request: Request, user: Annotated[dict, Depends(require_admin)]):
    try:
        return {"items": [public_user(item) for item in database(request).internal_users.find({})]}
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


@router.post("/users", status_code=201)
def create_user(body: UserCreate, request: Request, user: Annotated[dict, Depends(require_admin)]):
    now = datetime.now(UTC)
    doc = {"email": normalize_email(body.email), "display_name": body.display_name,
           "password_hash": bcrypt.hashpw(body.password.encode(), bcrypt.gensalt()).decode(),
           "roles": body.roles, "active": True, "created_at": now, "updated_at": now,
           "_audit": [{"id": ObjectId(), "actor_type": "human_user", "actor_id": str(user["_id"]), "action": "user.created", "occurred_at": now}]}
    collection = database(request).internal_users
    try:
        verify_user_indexes(collection)
    except (PyMongoError, UserIndexError):
        raise HTTPException(status_code=503, detail="User creation unavailable") from None
    try:
        doc["_id"] = collection.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(status_code=409, detail="User cannot be created") from None
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return public_user(doc)


@router.put("/users/{user_id}/roles")
def replace_user_roles(user_id: str, body: RoleAssignment, request: Request, user: Annotated[dict, Depends(require_admin)]):
    try:
        object_id = ObjectId(user_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="User not found") from None
    now = datetime.now(UTC)
    try:
        doc = database(request).internal_users.find_one_and_update(
            {"_id": object_id},
            {"$set": {"roles": body.roles, "updated_at": now}, "$push": {"_audit": {"id": ObjectId(), "actor_type": "human_user", "actor_id": str(user["_id"]), "action": "user.roles_updated", "occurred_at": now}}},
            return_document=ReturnDocument.AFTER,
        )
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if doc is None:
        raise HTTPException(status_code=404, detail="User not found")
    return public_user(doc)


@router.post("/users/{user_id}/deactivate")
def deactivate_user(user_id: str, request: Request, user: Annotated[dict, Depends(require_admin)]):
    try:
        object_id = ObjectId(user_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="User not found") from None
    if object_id == user["_id"]:
        raise HTTPException(status_code=409, detail="Administrators cannot deactivate their own account")
    collection = database(request).internal_users
    now = datetime.now(UTC)
    audit_entry = {
        "id": ObjectId(),
        "actor_type": "human_user",
        "actor_id": str(user["_id"]),
        "action": "user.deactivated",
        "occurred_at": now,
    }
    try:
        updated = collection.find_one_and_update(
            {"_id": object_id, "active": True, "roles": {"$ne": "administrator"}},
            {"$set": {"active": False, "updated_at": now}, "$push": {"_audit": audit_entry}},
            return_document=ReturnDocument.AFTER,
        )
        if updated is not None:
            return public_user(updated)

        target = collection.find_one({"_id": object_id})
        if target is None:
            raise HTTPException(status_code=404, detail="User not found")
        if not target.get("active", False):
            return public_user(target)
        if "administrator" in target.get("roles", []):
            raise HTTPException(status_code=409, detail="Administrator accounts cannot be deactivated directly")
        raise HTTPException(status_code=409, detail="Account deactivation conflicted with a concurrent role update")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None


def serialize_requisition(doc: dict) -> dict:
    fields = {"title", "description", "location", "employment_type", "qualifications", "status", "created_at", "updated_at"}
    result = {k: v for k, v in doc.items() if k in fields}
    for field in ("created_at", "updated_at"):
        value = result.get(field)
        if isinstance(value, datetime) and value.tzinfo is None:
            result[field] = value.replace(tzinfo=UTC)
    return {**result, "id": str(doc["_id"])}


def parse_cursor(cursor: str | None):
    try:
        return {"_id": {"$gt": ObjectId(cursor)}} if cursor else {}
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Invalid cursor") from None


def requisition_page(request: Request, query: dict, limit: int):
    try:
        docs = list(database(request).job_requisitions.find(query).sort("_id", 1).limit(limit + 1))
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    has_more = len(docs) > limit
    docs = docs[:limit]
    return {"items": [serialize_requisition(doc) for doc in docs], "next_cursor": str(docs[-1]["_id"]) if has_more else None}


@router.post("/requisitions", status_code=status.HTTP_201_CREATED)
def create_requisition(body: RequisitionInput, request: Request, user: Annotated[dict, Depends(require_manager)]):
    now = datetime.now(UTC)
    doc = {
        **body.model_dump(), "status": "draft", "created_at": now, "updated_at": now,
        "_audit": [{"id": ObjectId(), "actor_type": "human_user", "actor_id": str(user["_id"]), "action": "requisition.created", "occurred_at": now}],
    }
    try:
        doc["_id"] = database(request).job_requisitions.insert_one(doc).inserted_id
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return serialize_requisition(doc)


@router.post("/requisitions/{requisition_id}/publish")
def publish_requisition(requisition_id: str, request: Request, user: Annotated[dict, Depends(require_manager)]):
    try:
        object_id = ObjectId(requisition_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Requisition not found") from None
    now = datetime.now(UTC)
    try:
        collection = database(request).job_requisitions
        existing = collection.find_one({"_id": object_id})
        if existing is None:
            raise HTTPException(status_code=404, detail="Requisition not found")
        if existing.get("status") != "draft" or not isinstance(existing.get("created_at"), datetime) or not isinstance(existing.get("updated_at"), datetime):
            raise HTTPException(status_code=422, detail="Requisition cannot be published")
        try:
            RequisitionInput.model_validate({key: existing[key] for key in RequisitionInput.model_fields if key in existing})
        except ValidationError:
            raise HTTPException(status_code=422, detail="Requisition cannot be published") from None
        doc = collection.find_one_and_update(
            {"_id": object_id, "status": "draft", "updated_at": existing["updated_at"]},
            {"$set": {"status": "published", "updated_at": now}, "$push": {"_audit": {"id": ObjectId(), "actor_type": "human_user", "actor_id": str(user["_id"]), "action": "requisition.published", "occurred_at": now}}},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            raise HTTPException(status_code=422, detail="Requisition cannot be published")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return serialize_requisition(doc)


@router.patch("/requisitions/{requisition_id}")
def update_requisition(requisition_id: str, body: RequisitionPatch, request: Request, user: Annotated[dict, Depends(require_manager)]):
    changes = body.model_dump(exclude_unset=True)
    if not changes or any(value is None for value in changes.values()):
        raise HTTPException(status_code=422, detail="Invalid requisition update")
    try:
        object_id = ObjectId(requisition_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Requisition not found") from None
    now = datetime.now(UTC)
    try:
        collection = database(request).job_requisitions
        doc = collection.find_one_and_update(
            {"_id": object_id, "status": "draft"},
            {"$set": {**changes, "updated_at": now}, "$push": {"_audit": {"id": ObjectId(), "actor_type": "human_user", "actor_id": str(user["_id"]), "action": "requisition.updated", "occurred_at": now}}},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            if collection.find_one({"_id": object_id}) is None:
                raise HTTPException(status_code=404, detail="Requisition not found")
            raise HTTPException(status_code=422, detail="Requisition cannot be updated")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return serialize_requisition(doc)


@router.get("/jobs")
def list_published_jobs(request: Request, limit: Annotated[int, Query(ge=1, le=100)] = 20, cursor: Annotated[str | None, Query(max_length=24)] = None):
    return requisition_page(request, {**parse_cursor(cursor), "status": "published"}, limit)


@router.post("/requisitions/{requisition_id}/close")
def close_requisition(requisition_id: str, request: Request, user: Annotated[dict, Depends(require_manager)]):
    try:
        object_id = ObjectId(requisition_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Requisition not found") from None
    now = datetime.now(UTC)
    try:
        collection = database(request).job_requisitions
        doc = collection.find_one_and_update(
            {"_id": object_id, "status": "published"},
            {"$set": {"status": "closed", "updated_at": now}, "$push": {"_audit": {"id": ObjectId(), "actor_type": "human_user", "actor_id": str(user["_id"]), "action": "requisition.closed", "occurred_at": now}}},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            if collection.find_one({"_id": object_id}) is None:
                raise HTTPException(status_code=404, detail="Requisition not found")
            raise HTTPException(status_code=422, detail="Requisition cannot be closed")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return serialize_requisition(doc)


@router.get("/jobs/{job_id}")
def get_published_job(job_id: str, request: Request):
    try:
        object_id = ObjectId(job_id)
    except (InvalidId, ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Job not found") from None
    try:
        doc = database(request).job_requisitions.find_one({"_id": object_id, "status": "published"})
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    if doc is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return serialize_requisition(doc)


@router.get("/requisitions")
def list_requisitions(request: Request, user: Annotated[dict, Depends(require_requisition_reader)], limit: Annotated[int, Query(ge=1, le=100)] = 20, cursor: Annotated[str | None, Query(max_length=24)] = None):
    return requisition_page(request, parse_cursor(cursor), limit)
