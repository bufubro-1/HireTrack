"""Recruiter assignments and assignment-scoped, versioned interview scorecards."""

from copy import deepcopy
from typing import Annotated, Literal

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.application_workflow import human_audit, human_reader, scoped_application
from app.applications import audit_admin_read, aware, object_id, utcnow
from app.recruitment import current_user, database
from app.workflow_operations import (
    MemberId,
    OperationInput,
    commit,
    replay,
    require_revision,
    revision,
)

router = APIRouter()
CriterionName = Literal[
    "technical_knowledge",
    "problem_solving",
    "solution_reasoning",
    "technical_communication",
]
CRITERIA = {
    "technical_knowledge",
    "problem_solving",
    "solution_reasoning",
    "technical_communication",
}


class InterviewerAssignment(OperationInput):
    interviewer_ids: list[MemberId] = Field(max_length=100)

    @field_validator("interviewer_ids")
    @classmethod
    def distinct(cls, values):
        if len({value.lower() for value in values}) != len(values):
            raise ValueError("Duplicate member")
        return values


class ManagerAssignment(OperationInput):
    manager_ids: list[MemberId] = Field(max_length=100)

    @field_validator("manager_ids")
    @classmethod
    def distinct(cls, values):
        return InterviewerAssignment.distinct(values)


class CriterionDraft(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)
    justification: str | None = Field(default=None, max_length=2000)


class DraftInput(OperationInput):
    criteria: dict[CriterionName, CriterionDraft] = Field(default_factory=dict)


def recruiter_user(user: Annotated[dict, Depends(current_user)]):
    if user.get(
        "actor_type", "human_user"
    ) != "human_user" or "recruiter" not in user.get("roles", []):
        raise HTTPException(
            403, "Only recruiters may manage assignments or reopen scorecards"
        )
    return user


def require_interview(doc):
    if doc["state"] != "Technical Interview":
        raise HTTPException(422, "Application is not in Technical Interview")


def members(db, ids, role):
    values = [ObjectId(value) for value in ids]
    for value in values:
        member = db.internal_users.find_one(
            {"_id": value, "active": True, "roles": role}
        )
        if member is None or member.get("actor_type", "human_user") != "human_user":
            raise HTTPException(
                422, "Assignment requires active users with the required role"
            )
    return values


@router.get("/requisitions/{requisition_id}/responsible-managers")
def read_responsible_managers(
    requisition_id: str,
    request: Request,
    user: Annotated[dict, Depends(recruiter_user)],
):
    doc = database(request).job_requisitions.find_one(
        {"_id": object_id(requisition_id)}
    )
    if doc is None:
        raise HTTPException(404, "Requisition not found")
    return {
        "job_id": str(doc["_id"]),
        "manager_ids": [str(value) for value in doc.get("responsible_manager_ids", [])],
        "workflow_revision": revision(doc),
    }


@router.put("/requisitions/{requisition_id}/responsible-managers")
def assign_responsible_managers(
    requisition_id: str,
    body: ManagerAssignment,
    request: Request,
    user: Annotated[dict, Depends(recruiter_user)],
):
    db = database(request)
    doc = db.job_requisitions.find_one({"_id": object_id(requisition_id)})
    if doc is None:
        raise HTTPException(404, "Requisition not found")
    action = "requisition.responsible_managers.updated"
    repeated = replay(doc, body, user, action)
    if repeated is not None:
        return repeated
    require_revision(doc, body)
    values = members(db, body.manager_ids, "hiring_manager")
    now = utcnow()
    audit = human_audit(user, action, application_id=doc["_id"])
    audit["entity_type"] = "job_requisition"
    return commit(
        db.job_requisitions,
        doc,
        body,
        user,
        action,
        {"job_id": str(doc["_id"]), "manager_ids": [str(value) for value in values]},
        changes={"responsible_manager_ids": values, "updated_at": now},
        pushes={"_audit": audit},
    )


@router.put("/applications/{application_id}/interviewers")
def assign_interviewers(
    application_id: str,
    body: InterviewerAssignment,
    request: Request,
    user: Annotated[dict, Depends(recruiter_user)],
):
    db = database(request)
    doc = scoped_application(db, application_id, user)
    action = "application.interviewers.updated"
    repeated = replay(doc, body, user, action)
    if repeated is not None:
        return repeated
    require_revision(doc, body)
    require_interview(doc)
    values = members(db, body.interviewer_ids, "interviewer")
    return commit(
        db.applications,
        doc,
        body,
        user,
        action,
        {
            "application_id": str(doc["_id"]),
            "interviewer_ids": [str(value) for value in values],
        },
        changes={"interviewer_ids": values, "updated_at": utcnow()},
        scope={"state": "Technical Interview"},
        replay_scope={},
        pushes={"_audit": human_audit(user, action, application_id=doc["_id"])},
    )


@router.get("/applications/{application_id}/interviewers")
def read_interviewers(
    application_id: str,
    request: Request,
    user: Annotated[dict, Depends(recruiter_user)],
):
    doc = scoped_application(database(request), application_id, user)
    return {
        "application_id": str(doc["_id"]),
        "interviewer_ids": [str(value) for value in doc.get("interviewer_ids", [])],
        "workflow_revision": revision(doc),
    }


def author_application(db, application_id, user):
    if user.get(
        "actor_type", "human_user"
    ) != "human_user" or "interviewer" not in user.get("roles", []):
        raise HTTPException(403, "Only assigned interviewers may edit scorecards")
    doc = db.applications.find_one(
        {"_id": object_id(application_id), "interviewer_ids": user["_id"]}
    )
    if doc is None:
        raise HTTPException(403, "Only assigned interviewers may edit scorecards")
    return doc


def card_result(card, application_id):
    return {
        "id": str(card["id"]),
        "application_id": str(application_id),
        "interviewer_id": str(card["interviewer_id"]),
        "version": card["version"],
        "status": card["status"],
        "previous_version_id": str(card["previous_version_id"])
        if card.get("previous_version_id")
        else None,
    }


def public_scorecard(card, application_id, *, superseded=False, can_reopen=False):
    if "version" not in card:
        return {
            "id": str(card["id"]),
            "application_id": str(application_id),
            "interviewer_id": str(card["interviewer_id"]),
            "format": "legacy",
            "read_only": True,
            "superseded": superseded,
            "can_reopen": can_reopen,
            "technical_score": card["technical_score"],
            "communication_score": card["communication_score"],
            "feedback": card["feedback"],
            "created_at": aware(card["created_at"]),
        }
    result = {
        **card_result(card, application_id),
        "format": "versioned",
        "read_only": card["status"] == "submitted",
        "superseded": superseded,
        "can_reopen": can_reopen,
        "criteria": card["criteria"],
        "created_at": aware(card["created_at"]),
        "updated_at": aware(card["updated_at"]),
    }
    if card.get("submitted_at") is not None:
        result["submitted_at"] = aware(card["submitted_at"])
    return result


def find_card(doc, card_id, user=None):
    ident = object_id(card_id)
    for card in doc.get("_scorecards", []):
        if card["id"] == ident:
            if user is not None and card["interviewer_id"] != user["_id"]:
                raise HTTPException(403, "Scorecard belongs to another interviewer")
            return card
    raise HTTPException(404, "Scorecard not found")


def latest_card(doc, card, *, allow_legacy=False):
    if ("version" not in card and not allow_legacy) or any(
        other["interviewer_id"] == card["interviewer_id"]
        and other.get("version", 0) > card.get("version", 0)
        for other in doc.get("_scorecards", [])
    ):
        raise HTTPException(409, "Scorecard version is not editable")


def save_cards(db, doc, body, user, action, card, cards, *, author=False):
    scope = {"state": "Technical Interview"}
    authority = {"interviewer_ids": user["_id"]} if author else {}
    scope.update(authority)
    return commit(
        db.applications,
        doc,
        body,
        user,
        action,
        card_result(card, doc["_id"]),
        changes={"_scorecards": cards, "updated_at": utcnow()},
        scope=scope,
        replay_scope=authority,
        pushes={
            "_audit": human_audit(
                user,
                action.split(":")[0],
                application_id=doc["_id"],
                reference=card["id"],
            )
        },
    )


@router.post("/applications/{application_id}/scorecards", status_code=201)
def create_scorecard_draft(
    application_id: str,
    body: DraftInput,
    request: Request,
    user: Annotated[dict, Depends(current_user)],
):
    db = database(request)
    doc = author_application(db, application_id, user)
    action = "scorecard.draft.created"
    repeated = replay(doc, body, user, action)
    if repeated is not None:
        return repeated
    require_revision(doc, body)
    require_interview(doc)
    if any(
        card["interviewer_id"] == user["_id"] for card in doc.get("_scorecards", [])
    ):
        raise HTTPException(409, "Scorecard exists; recruiter reopening is required")
    now = utcnow()
    card = {
        "id": ObjectId(),
        "interviewer_id": user["_id"],
        "version": 1,
        "status": "draft",
        "previous_version_id": None,
        "criteria": body.model_dump(exclude_none=True)["criteria"],
        "created_at": now,
        "updated_at": now,
    }
    return save_cards(
        db,
        doc,
        body,
        user,
        action,
        card,
        [*doc.get("_scorecards", []), card],
        author=True,
    )


@router.patch("/applications/{application_id}/scorecards/{card_id}")
def edit_scorecard_draft(
    application_id: str,
    card_id: str,
    body: DraftInput,
    request: Request,
    user: Annotated[dict, Depends(current_user)],
):
    db = database(request)
    doc = author_application(db, application_id, user)
    original = find_card(doc, card_id, user)
    action = "scorecard.draft.saved:" + str(original["id"])
    repeated = replay(doc, body, user, action)
    if repeated is not None:
        return repeated
    require_revision(doc, body)
    require_interview(doc)
    latest_card(doc, original)
    if original["status"] != "draft":
        raise HTTPException(409, "Submitted scorecard is immutable")
    cards = deepcopy(doc["_scorecards"])
    card = next(value for value in cards if value["id"] == original["id"])
    card.update(
        criteria=body.model_dump(exclude_none=True)["criteria"], updated_at=utcnow()
    )
    return save_cards(db, doc, body, user, action, card, cards, author=True)


@router.post("/applications/{application_id}/scorecards/{card_id}/submit")
def submit_scorecard(
    application_id: str,
    card_id: str,
    body: OperationInput,
    request: Request,
    user: Annotated[dict, Depends(current_user)],
):
    db = database(request)
    doc = author_application(db, application_id, user)
    original = find_card(doc, card_id, user)
    action = "scorecard.submitted:" + str(original["id"])
    repeated = replay(doc, body, user, action)
    if repeated is not None:
        return repeated
    require_revision(doc, body)
    require_interview(doc)
    latest_card(doc, original)
    if original["status"] != "draft":
        raise HTTPException(409, "Submitted scorecard is immutable")
    criteria = original["criteria"]
    if set(criteria) != CRITERIA or any(
        not isinstance(value.get("justification"), str)
        or not value["justification"].strip()
        or type(value.get("rating")) is not int
        or not 1 <= value["rating"] <= 5
        for value in criteria.values()
    ):
        raise HTTPException(
            422, "All four criteria require ratings and written justification"
        )
    cards = deepcopy(doc["_scorecards"])
    card = next(value for value in cards if value["id"] == original["id"])
    now = utcnow()
    card.update(status="submitted", submitted_at=now, updated_at=now)
    return save_cards(db, doc, body, user, action, card, cards, author=True)


@router.post(
    "/applications/{application_id}/scorecards/{card_id}/reopen", status_code=201
)
def reopen_scorecard(
    application_id: str,
    card_id: str,
    body: OperationInput,
    request: Request,
    user: Annotated[dict, Depends(recruiter_user)],
):
    db = database(request)
    doc = scoped_application(db, application_id, user)
    original = find_card(doc, card_id)
    action = "scorecard.reopened:" + str(original["id"])
    repeated = replay(doc, body, user, action)
    if repeated is not None:
        return repeated
    require_revision(doc, body)
    require_interview(doc)
    latest_card(doc, original, allow_legacy=True)
    if original.get("status", "submitted") != "submitted":
        raise HTTPException(409, "Only submitted scorecards may be reopened")
    if original["interviewer_id"] not in doc.get("interviewer_ids", []):
        raise HTTPException(403, "Interviewer assignment is no longer active")
    members(db, [str(original["interviewer_id"])], "interviewer")
    now = utcnow()
    card = {
        "id": ObjectId(),
        "interviewer_id": original["interviewer_id"],
        "version": original.get("version", 0) + 1,
        "status": "draft",
        "previous_version_id": original["id"],
        "criteria": deepcopy(original.get("criteria", {})),
        "created_at": now,
        "updated_at": now,
    }
    return save_cards(db, doc, body, user, action, card, [*doc["_scorecards"], card])


@router.get("/applications/{application_id}/scorecards")
def list_scorecards(
    application_id: str,
    request: Request,
    user: Annotated[dict, Depends(human_reader)],
    scope: Literal["assigned"] | None = Query(default=None),
):
    db = database(request)
    doc = scoped_application(db, application_id, user, assigned=scope == "assigned")
    reviewer = scope is None and bool(
        set(user["roles"]) & {"recruiter", "hiring_manager", "administrator"}
    )
    all_cards = doc.get("_scorecards", [])
    cards = [
        card
        for card in all_cards
        if (reviewer and card.get("status", "submitted") == "submitted")
        or (
            "interviewer" in user["roles"]
            and user["_id"] in doc.get("interviewer_ids", [])
            and card["interviewer_id"] == user["_id"]
        )
    ]
    audit_admin_read(db, user, [doc])
    return {
        "items": [
            public_scorecard(
                card,
                doc["_id"],
                can_reopen=(
                    scope is None
                    and "recruiter" in user["roles"]
                    and doc["state"] == "Technical Interview"
                    and card["interviewer_id"] in doc.get("interviewer_ids", [])
                    and card.get("status", "submitted") == "submitted"
                    and not any(
                        other["interviewer_id"] == card["interviewer_id"]
                        and other.get("version", 0) > card.get("version", 0)
                        for other in all_cards
                    )
                ),
                superseded=any(
                    other["interviewer_id"] == card["interviewer_id"]
                    and other.get("version", 0) > card.get("version", 0)
                    for other in all_cards
                ),
            )
            for card in cards
        ],
        "workflow_revision": revision(doc),
    }
