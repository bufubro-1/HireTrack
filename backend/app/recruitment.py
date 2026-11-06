"""Authenticated requisition access for the first API slice."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import bcrypt
import jwt
from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, EmailStr, Field, ValidationError
from pymongo import ReturnDocument
from pymongo.errors import PyMongoError

router = APIRouter()
bearer = HTTPBearer(auto_error=False)
_DUMMY_HASH = b"$2b$12$1m7ejk1x65QpxSDT1QU5zuZ38qzoPKGdFXEINFyIp2I5TZgy6J5r."


class LoginRequest(BaseModel):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=12, max_length=128)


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


@router.post("/auth/login")
def login(body: LoginRequest, request: Request):
    key = signing_key(request)
    try:
        user = database(request).internal_users.find_one({"email": body.email.strip().lower(), "active": True})
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    password = body.password.encode()
    try:
        stored_hash = user["password_hash"].encode() if user else _DUMMY_HASH
        valid = bcrypt.checkpw(password[:72], stored_hash) and len(password) <= 72 and bool(user)
    except (ValueError, TypeError, KeyError, AttributeError):
        bcrypt.checkpw(password[:72], _DUMMY_HASH)
        valid = False
    if not valid:
        raise invalid_credentials()
    now = datetime.now(UTC)
    token = jwt.encode({"sub": str(user["_id"]), "iat": now, "exp": now + timedelta(minutes=15)}, key, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "expires_in": 900}


@router.get("/auth/me")
def me(user: Annotated[dict, Depends(current_user)]):
    return public_user(user)


def require_manager(user: Annotated[dict, Depends(current_user)]):
    if not set(user.get("roles", [])) & {"recruiter", "administrator"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return user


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
        "_audit": [{"actor_type": "human_user", "actor_id": str(user["_id"]), "action": "requisition.created", "occurred_at": now}],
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
            {"$set": {"status": "published", "updated_at": now}, "$push": {"_audit": {"actor_type": "human_user", "actor_id": str(user["_id"]), "action": "requisition.published", "occurred_at": now}}},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            raise HTTPException(status_code=422, detail="Requisition cannot be published")
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return serialize_requisition(doc)


@router.get("/jobs")
def list_published_jobs(request: Request, limit: Annotated[int, Query(ge=1, le=100)] = 20, cursor: Annotated[str | None, Query(max_length=24)] = None):
    return requisition_page(request, {**parse_cursor(cursor), "status": "published"}, limit)


@router.get("/requisitions")
def list_requisitions(request: Request, user: Annotated[dict, Depends(require_manager)], limit: Annotated[int, Query(ge=1, le=100)] = 20, cursor: Annotated[str | None, Query(max_length=24)] = None):
    return requisition_page(request, parse_cursor(cursor), limit)
