"""Atomic owning-document mutations and actor-bound operation replay."""

import hashlib
import json
from typing import Annotated
from uuid import UUID

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field
from pymongo import ReturnDocument


class OperationInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    operation_id: UUID
    expected_revision: int = Field(ge=0, le=2**63 - 2, strict=True)


MemberId = Annotated[str, Field(pattern=r"^[a-fA-F0-9]{24}$")]


def revision(doc):
    return doc.get("workflow_revision", 0)


def fingerprint(body, action):
    payload = json.dumps(
        {"action": action, "body": body.model_dump(mode="json")},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode()).hexdigest()


def replay(doc, body, user, action):
    """Call only after authenticating and checking current resource authority."""
    for operation in doc.get("_workflow_operations", []):
        if operation["operation_id"] == str(body.operation_id):
            if operation["actor_id"] != str(user["_id"]) or operation[
                "fingerprint"
            ] != fingerprint(body, action):
                raise HTTPException(409, "Operation identifier already used")
            return operation["result"]
    return None


def require_revision(doc, body):
    if revision(doc) != body.expected_revision:
        raise HTTPException(409, "Resource changed; reload before retrying")


def commit(
    collection,
    doc,
    body,
    user,
    action,
    result,
    *,
    changes=None,
    pushes=None,
    scope=None,
    replay_scope=None,
):
    """Persist state, minimal replay result and intents in one conditional write."""
    result = jsonable_encoder(
        {**result, "workflow_revision": body.expected_revision + 1}
    )
    query = {
        "_id": doc["_id"],
        "_workflow_operations.operation_id": {"$ne": str(body.operation_id)},
        **(scope or {}),
    }
    if body.expected_revision == 0:
        query["$or"] = [
            {"workflow_revision": 0},
            {"workflow_revision": {"$exists": False}},
        ]
    else:
        query["workflow_revision"] = body.expected_revision
    update = {
        "$inc": {"workflow_revision": 1},
        "$push": {
            **(pushes or {}),
            "_workflow_operations": {
                "operation_id": str(body.operation_id),
                "actor_id": str(user["_id"]),
                "fingerprint": fingerprint(body, action),
                "result": result,
            },
        },
    }
    if changes:
        update["$set"] = changes
    saved = collection.find_one_and_update(
        query, update, return_document=ReturnDocument.AFTER
    )
    if saved is not None:
        return result
    current = collection.find_one(
        {
            "_id": doc["_id"],
            **(replay_scope if replay_scope is not None else scope or {}),
        }
    )
    if current is not None:
        repeated = replay(current, body, user, action)
        if repeated is not None:
            return repeated
    raise HTTPException(409, "Resource changed; reload before retrying")
