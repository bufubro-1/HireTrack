"""Scoped assessment reads and human workflow operations.

Human transitions, their audit references and notification events are committed
in one application update. Notifications are durable pending events only; no
provider delivery or AI-triggered transition is performed by these routes.
"""

from datetime import datetime
from typing import Annotated, Literal

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from pymongo import ReturnDocument

from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.schemas import CandidateProfile, CriterionResult
from app.ai.scoring import RATING_BASIS, score_criteria
from app.applications import (
    application_reader,
    audit_admin_read,
    aware,
    object_id,
    public_application,
    staff_scope,
    utcnow,
)
from app.recruitment import current_user, database

router = APIRouter()
State = Literal["Applied", "Screened", "Technical Interview", "Offer", "Rejected"]
ALLOWED_TRANSITIONS = {
    ("Applied", "Screened"),
    ("Applied", "Rejected"),
    ("Screened", "Technical Interview"),
    ("Screened", "Rejected"),
    ("Technical Interview", "Offer"),
    ("Technical Interview", "Rejected"),
}


class TransitionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    target_state: State
    reason: str | None = Field(default=None, min_length=1, max_length=2000)


class ScorecardInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    technical_score: int = Field(ge=1, le=5, strict=True)
    communication_score: int = Field(ge=1, le=5, strict=True)
    feedback: str = Field(min_length=1, max_length=2000)


class StoredAssessment(BaseModel):
    # Fields such as raw_ai_output, prompts and provider ratings are never read.
    model_config = ConfigDict(extra="ignore")
    processing_status: StageStatus
    profile: CandidateProfile | None = None
    criteria: list[CriterionResult] = Field(default_factory=list, max_length=60)
    anomaly_code: AnomalyCode | None = None
    model_version: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_.:-]{1,200}$")
    prompt_version: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_.:-]{1,200}$"
    )
    schema_version: str | None = Field(
        default=None, pattern=r"^[A-Za-z0-9_.:-]{1,200}$"
    )
    created_at: datetime

    @model_validator(mode="after")
    def bounded_evidence(self):
        if self.profile is not None:
            for criterion in self.criteria:
                for reference in criterion.evidence_refs:
                    group, index = reference[:-1].split("[")
                    if int(index) >= len(getattr(self.profile, group)):
                        raise ValueError("Invalid structured evidence reference")
        return self


def human_reader(user: Annotated[dict, Depends(application_reader)]):
    if user.get("actor_type", "human_user") != "human_user":
        raise HTTPException(403, "Forbidden")
    return user


def scoped_application(db, application_id, user):
    doc = db.applications.find_one(
        {"_id": object_id(application_id), **staff_scope(user)}
    )
    if doc is None:
        raise HTTPException(404, "Application not found")
    return doc


def human_audit(user, action, *, application_id, reference=None):
    event = {
        "id": ObjectId(),
        "actor_type": "human_user",
        "actor_id": str(user["_id"]),
        "action": action,
        "entity_type": "application",
        "entity_id": str(application_id),
        "occurred_at": utcnow(),
    }
    if reference is not None:
        event["input_reference"] = str(reference)
    return event


def assessment_view(doc, record):
    resume = doc.get("resume", {})
    response = {
        "application_id": str(doc["_id"]),
        "job_id": str(doc["job_id"]),
        "advisory_only": True,
        "run_id": resume.get("run_id", "not-started"),
        "created_at": aware(doc["created_at"]),
        "qualification_gaps": [],
        "uncertainty": "Assessment is not yet available.",
    }
    if record is None:
        response["processing_status"] = (
            resume["processing_status"]
            if resume.get("processing_status") in {"pending", "processing", "failed"}
            else "pending"
        )
        if resume.get("anomaly_code") in set(AnomalyCode):
            response["anomaly_code"] = resume["anomaly_code"]
        return response
    try:
        stored = StoredAssessment.model_validate(record)
    except ValidationError:
        return {
            **response,
            "processing_status": "failed",
            "anomaly_code": "SCHEMA_MISMATCH",
            "uncertainty": "Stored structured assessment is invalid.",
        }
    response["created_at"] = aware(stored.created_at)
    response["processing_status"] = stored.processing_status.value
    if stored.anomaly_code is not None:
        response["anomaly_code"] = stored.anomaly_code.value
    for field in ("model_version", "prompt_version", "schema_version"):
        if getattr(stored, field) is not None:
            response[field] = getattr(stored, field)
    # Partial or failed results must not expose a completed-looking score.
    if stored.processing_status not in {StageStatus.COMPLETED, StageStatus.UNCERTAIN}:
        response["uncertainty"] = "Assessment processing is incomplete."
        return response
    if stored.profile is None or not stored.criteria:
        return {
            **response,
            "processing_status": "uncertain",
            "anomaly_code": "LOW_CONFIDENCE",
            "uncertainty": "Insufficient structured evidence; no rating is available.",
        }
    profile = stored.profile.model_dump(mode="json", exclude_none=True)
    for experience in profile["experience"]:
        experience.pop("summary", None)
    criteria = [
        criterion.model_dump(mode="json", exclude_none=True, exclude={"note"})
        for criterion in stored.criteria
    ]
    score = score_criteria(stored.criteria)
    response.update(
        profile=profile,
        criteria=criteria,
        qualification_gaps=score.qualification_gaps,
        uncertainty="Evidence is incomplete or uncertain."
        if score.uncertain or stored.processing_status == StageStatus.UNCERTAIN
        else "Assessment is advisory; a human makes the decision.",
    )
    if score.uncertain:
        response.update(processing_status="uncertain", anomaly_code="LOW_CONFIDENCE")
    if score.fit_rating is not None:
        response.update(fit_rating=score.fit_rating, rating_basis=RATING_BASIS)
    return response


@router.get("/applications/{application_id}/assessment")
def read_assessment(
    application_id: str, request: Request, user: Annotated[dict, Depends(human_reader)]
):
    db = database(request)
    doc = scoped_application(db, application_id, user)
    run_id = doc.get("resume", {}).get("run_id")
    record = (
        db.ai_assessments.find_one(
            {"application_id": doc["_id"], "run_id": run_id},
            sort=[("created_at", -1), ("_id", -1)],
        )
        if run_id
        else None
    )
    result = assessment_view(doc, record)
    db.applications.update_one(
        {"_id": doc["_id"]},
        {
            "$push": {
                "_audit": human_audit(
                    user, "ai.assessment.viewed", application_id=doc["_id"]
                )
            }
        },
    )
    return result


def transition_user(user: Annotated[dict, Depends(current_user)]):
    roles = set(user.get("roles", []))
    if (
        user.get("actor_type", "human_user") != "human_user"
        or "administrator" in roles
        or not roles & {"recruiter", "hiring_manager"}
    ):
        raise HTTPException(
            403, "Only authorized human users may make this transition."
        )
    return user


@router.post("/applications/{application_id}/transitions")
def transition_application(
    application_id: str,
    body: TransitionInput,
    request: Request,
    user: Annotated[dict, Depends(transition_user)],
):
    db = database(request)
    query = {"_id": object_id(application_id)}
    if "recruiter" not in user["roles"]:
        query["transition_manager_ids"] = user["_id"]
    doc = db.applications.find_one(query)
    if doc is None:
        raise HTTPException(404, "Application not found")
    previous = doc["state"]
    if (previous, body.target_state) not in ALLOWED_TRANSITIONS:
        raise HTTPException(422, "Invalid pipeline transition")
    now, decision_id, event_id = utcnow(), ObjectId(), ObjectId()
    decision = {
        "id": decision_id,
        "from_state": previous,
        "target_state": body.target_state,
        "actor_id": user["_id"],
        "occurred_at": now,
    }
    if body.reason is not None:
        # Human rationale belongs to the private decision record, not logs,
        # public responses, notification payloads or free-form audit fields.
        decision["reason"] = body.reason
    notification = {
        "id": event_id,
        "application_id": doc["_id"],
        "recipient_application_id": doc["_id"],
        "transition": body.target_state,
        "delivery_status": "pending",
        "created_at": now,
    }
    updated = db.applications.find_one_and_update(
        {**query, "state": previous},
        {
            "$set": {"state": body.target_state, "updated_at": now},
            "$push": {
                "_transitions": decision,
                "_notification_events": notification,
                "_audit": human_audit(
                    user,
                    "application.transitioned",
                    application_id=doc["_id"],
                    reference=decision_id,
                ),
            },
        },
        return_document=ReturnDocument.AFTER,
    )
    if updated is None:
        raise HTTPException(409, "Application changed; reload before retrying")
    return public_application(updated)


def public_scorecard(card, application_id):
    return {
        "id": str(card["id"]),
        "application_id": str(application_id),
        "interviewer_id": str(card["interviewer_id"]),
        "technical_score": card["technical_score"],
        "communication_score": card["communication_score"],
        "feedback": card["feedback"],
        "created_at": aware(card["created_at"]),
    }


@router.post("/applications/{application_id}/scorecards", status_code=201)
def submit_scorecard(
    application_id: str,
    body: ScorecardInput,
    request: Request,
    user: Annotated[dict, Depends(current_user)],
):
    if user.get(
        "actor_type", "human_user"
    ) != "human_user" or "interviewer" not in user.get("roles", []):
        raise HTTPException(403, "Only assigned interviewers may submit a scorecard")
    db = database(request)
    query = {"_id": object_id(application_id), "interviewer_ids": user["_id"]}
    doc = db.applications.find_one(query)
    if doc is None:
        raise HTTPException(403, "Only assigned interviewers may submit a scorecard")
    if doc["state"] != "Technical Interview":
        raise HTTPException(422, "Application is not in Technical Interview")
    card = {
        **body.model_dump(),
        "id": ObjectId(),
        "interviewer_id": user["_id"],
        "created_at": utcnow(),
    }
    saved = db.applications.update_one(
        {
            **query,
            "state": "Technical Interview",
            "_scorecards.interviewer_id": {"$ne": user["_id"]},
        },
        {
            "$push": {
                "_scorecards": card,
                "_audit": human_audit(
                    user,
                    "scorecard.submitted",
                    application_id=doc["_id"],
                    reference=card["id"],
                ),
            }
        },
    )
    if not saved.modified_count:
        raise HTTPException(409, "Scorecard already submitted or application changed")
    return public_scorecard(card, doc["_id"])


@router.get("/applications/{application_id}/scorecards")
def list_scorecards(
    application_id: str, request: Request, user: Annotated[dict, Depends(human_reader)]
):
    db = database(request)
    doc = scoped_application(db, application_id, user)
    cards = doc.get("_scorecards", [])
    if not set(user["roles"]) & {"recruiter", "hiring_manager", "administrator"}:
        cards = [card for card in cards if card["interviewer_id"] == user["_id"]]
    audit_admin_read(db, user, [doc])
    return {"items": [public_scorecard(card, doc["_id"]) for card in cards]}


@router.get("/applications/{application_id}/notification-events")
def list_notification_events(
    application_id: str, request: Request, user: Annotated[dict, Depends(human_reader)]
):
    db = database(request)
    doc = scoped_application(db, application_id, user)
    audit_admin_read(db, user, [doc])
    # Recipient details, human rationale and AI-only material are never exposed.
    return [
        {
            "id": str(event["id"]),
            "application_id": str(doc["_id"]),
            "transition": event["transition"],
            "delivery_status": event["delivery_status"],
            "created_at": aware(event["created_at"]),
        }
        for event in doc.get("_notification_events", [])
    ]
