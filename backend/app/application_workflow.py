"""Scoped assessment reads and human workflow operations.

Human transitions, their audit references and notification events are committed
in one application update. The status feed can read canonical provider
outcomes from the separate dispatcher.
"""

from datetime import datetime
from typing import Annotated, Literal

from bson import ObjectId
from bson.errors import InvalidBSON
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator
from pymongo.errors import PyMongoError

from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.schemas import CandidateProfile, CriterionResult
from app.ai.scoring import RATING_BASIS, score_criteria
from app.assessment_history import active_input_unverified, history_fields
from app.audit_materializer import canonical_application_audit_view
from app.applications import (
    application_reader,
    audit_admin_read,
    aware,
    can_transition_application,
    is_transition_actor,
    object_id,
    public_application,
    staff_scope,
    utcnow,
)
from app.recruitment import current_user, database
from app.status_notifications import current_statuses
from app.user_identity import RoleAssignment
from app.workflow_operations import OperationInput, commit, replay, require_revision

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


class TransitionInput(OperationInput):
    expected_state: State
    target_state: State
    reason: str | None = Field(default=None, min_length=1, max_length=2000)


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


def scoped_application(db, application_id, user, *, assigned=False):
    doc = db.applications.find_one(
        {"_id": object_id(application_id), **staff_scope(user, assigned=assigned)}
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
    run_id = resume.get("run_id")
    response = {
        "application_id": str(doc["_id"]),
        "job_id": str(doc["job_id"]),
        "advisory_only": True,
        "run_id": run_id
        if isinstance(run_id, str) and 0 < len(run_id) <= 128
        else "not-started",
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
    resume = doc.get("resume", {})
    run_id, assessment_id = resume.get("run_id"), resume.get("assessment_id")
    # Only the worker's fenced pointer publishes a result; recency cannot do so.
    record = (
        db.ai_assessments.find_one(
            {"_id": assessment_id, "application_id": doc["_id"], "run_id": run_id},
        )
        if isinstance(assessment_id, ObjectId)
        and isinstance(run_id, str)
        and 0 < len(run_id) <= 128
        else None
    )
    if active_input_unverified(db, doc):
        # The published result's input does not match the reference: no content here, the run keeps its
        # own status, and `last_successful` carries the reason (contract section 4.1).
        result = assessment_view(doc, None)
        result["processing_status"] = resume["processing_status"]
        result["uncertainty"] = "The published assessment could not be verified."
    else:
        result = assessment_view(doc, record)
    result.update(
        history_fields(db, doc, result, view=assessment_view, stored_model=StoredAssessment)
    )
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


def audit_reader(user: Annotated[dict, Depends(current_user)]):
    try:
        roles = RoleAssignment.model_validate({"roles": user.get("roles")}).roles
    except ValidationError:
        raise HTTPException(403, "Forbidden") from None
    if user.get("actor_type", "human_user") != "human_user" or not set(roles) & {
        "recruiter", "hiring_manager", "administrator",
    }:
        raise HTTPException(403, "Forbidden")
    return user


@router.get("/applications/{application_id}/audit-records")
def list_application_audit_records(
    application_id: str, request: Request, user: Annotated[dict, Depends(audit_reader)]
):
    db = database(request)
    identifier = object_id(application_id)
    try:
        application = db.applications.find_one({"_id": identifier}, {"job_id": 1})
        if application is None:
            raise HTTPException(404, "Application not found")
        if not set(user["roles"]) & {"recruiter", "administrator"}:
            if db.job_requisitions.find_one({
                "_id": application["job_id"], "responsible_manager_ids": user["_id"],
            }, {"_id": 1}) is None:
                raise HTTPException(404, "Application not found")
        records = db.audit_records.find({
            "entity_type": "application", "entity_id": identifier,
        }).sort([("occurred_at", -1), ("_id", -1)])
        result = [canonical_application_audit_view(record, identifier) for record in records]
        audit_admin_read(db, user, [application])
    except (PyMongoError, InvalidBSON, KeyError, TypeError, ValueError, OverflowError):
        raise HTTPException(503, "Audit records unavailable") from None
    return result


def transition_user(user: Annotated[dict, Depends(current_user)]):
    if not is_transition_actor(user):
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
    doc = db.applications.find_one({"_id": object_id(application_id)})
    if doc is None or not can_transition_application(db, doc, user):
        raise HTTPException(404, "Application not found")
    result = replay(doc, body, user, "application.transitioned")
    if result is not None:
        return {**public_application(doc), **result}
    require_revision(doc, body)
    if doc["state"] != body.expected_state:
        raise HTTPException(409, "Application changed; reload before retrying")
    if (body.expected_state, body.target_state) not in ALLOWED_TRANSITIONS:
        raise HTTPException(422, "Invalid pipeline transition")
    now, decision_id, event_id = utcnow(), ObjectId(), ObjectId()
    decision = {
        "id": decision_id,
        "from_state": body.expected_state,
        "target_state": body.target_state,
        "actor_id": user["_id"],
        "occurred_at": now,
    }
    if body.reason is not None:
        decision["reason"] = body.reason
    result = commit(
        db.applications,
        doc,
        body,
        user,
        "application.transitioned",
        {"state": body.target_state, "updated_at": now},
        changes={"state": body.target_state, "updated_at": now},
        scope={"state": body.expected_state},
        replay_scope={},
        pushes={
            "_transitions": decision,
            "_notification_events": {
                "id": event_id,
                "application_id": doc["_id"],
                "recipient_application_id": doc["_id"],
                "transition": body.target_state,
                "delivery_status": "pending",
                "created_at": now,
            },
            "_audit": human_audit(
                user,
                "application.transitioned",
                application_id=doc["_id"],
                reference=decision_id,
            ),
        },
    )
    return {**public_application(doc), **result}


@router.get("/applications/{application_id}/notification-events")
def list_notification_events(
    application_id: str, request: Request, user: Annotated[dict, Depends(human_reader)]
):
    db = database(request)
    doc = scoped_application(db, application_id, user)
    audit_admin_read(db, user, [doc])
    intents = doc.get("_notification_events", [])
    statuses = {}
    if request.app.state.settings.notification_dispatch_enabled:
        try:
            statuses = current_statuses(db, doc["_id"], intents)
        except (PyMongoError, ValueError):
            raise HTTPException(503, "Notification status unavailable") from None
    # Recipient details, human rationale and AI-only material are never exposed.
    return [
        {
            "id": str(event["id"]),
            "application_id": str(doc["_id"]),
            "transition": event["transition"],
            "delivery_status": statuses.get(event["id"], event["delivery_status"]),
            "created_at": aware(event["created_at"]),
        }
        for event in intents
    ]
