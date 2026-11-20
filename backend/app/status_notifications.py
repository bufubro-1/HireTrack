"""Canonical dispatch of human-transition notifications through SES v1."""

import re
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import get_args

from bson import ObjectId
from pydantic import EmailStr, TypeAdapter, ValidationError
from pymongo import ReadPreference, ReturnDocument
from pymongo.errors import DuplicateKeyError, PyMongoError
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.applications import PipelineState, aware, utcnow
from app.ses_client import require_bounded_ses_client


_TRANSITIONS = frozenset(get_args(PipelineState)) - {"Applied"}
_RETRY_SECONDS = (60, 300)
_MAX_ATTEMPTS = len(_RETRY_SECONDS) + 1
_ATTEMPT_LEASE = timedelta(seconds=60)
_EMAIL = TypeAdapter(EmailStr)
_MESSAGE_ID = re.compile(r"[A-Za-z0-9-]{1,128}")
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}")
_CURSOR = re.compile(r"([0-9a-f]{24}):([0-9]{1,10})")
_THROTTLED = frozenset({"Throttling", "ThrottlingException", "TooManyRequestsException"})
_REJECTED = frozenset({
    "MessageRejected", "MailFromDomainNotVerifiedException",
    "ConfigurationSetDoesNotExistException", "ConfigurationSetSendingPausedException",
    "AccountSendingPausedException",
})
_DELIVERY_STATES = frozenset({"pending", "sending", "accepted", "unknown", "failed"})
_OPERATOR_ROLE = "hiretrack_notification_operator"
_READ_OPTIONS = {"read_concern": ReadConcern("majority"), "read_preference": ReadPreference.PRIMARY}
_WRITE_CONCERN = WriteConcern(w="majority", j=True)


@dataclass(frozen=True)
class SendResult:
    outcome: str
    message_id: str | None = None


class SesStatusSender:
    def __init__(self, client, sender_email: str, *, allowed_recipients):
        require_bounded_ses_client(client)
        self.client = client
        self.sender_email = str(_EMAIL.validate_python(sender_email))
        self.allowed_recipients = frozenset(
            str(_EMAIL.validate_python(recipient)) for recipient in allowed_recipients
        )
        if not self.allowed_recipients:
            raise ValueError()

    def send(self, *, recipient: str, application_id: ObjectId, transition: str) -> SendResult:
        if not isinstance(application_id, ObjectId) or transition not in _TRANSITIONS:
            return SendResult("rejected")
        try:
            recipient = str(_EMAIL.validate_python(recipient))
        except ValidationError:
            return SendResult("rejected")
        if recipient not in self.allowed_recipients:
            return SendResult("rejected")
        text = (
            f"Your HireTrack application status has changed to {transition}. "
            f"Your application reference is {application_id}. "
            "Use this reference on the HireTrack application status page."
        )
        try:
            value = self.client.send_email(
                Source=self.sender_email,
                Destination={"ToAddresses": [recipient]},
                Message={
                    "Subject": {"Data": "HireTrack application status update", "Charset": "UTF-8"},
                    "Body": {"Text": {"Data": text, "Charset": "UTF-8"}},
                },
            )
        except Exception as exc:  # Only recognized non-acceptance is eligible for retry.
            response = getattr(exc, "response", None)
            error = response.get("Error") if isinstance(response, dict) else None
            code = error.get("Code") if isinstance(error, dict) else None
            if isinstance(code, str) and code in _THROTTLED:
                return SendResult("retryable")
            if isinstance(code, str) and code in _REJECTED:
                return SendResult("rejected")
            return SendResult("unknown")
        message_id = value.get("MessageId") if isinstance(value, dict) else None
        if isinstance(message_id, str) and _MESSAGE_ID.fullmatch(message_id):
            return SendResult("accepted", message_id)
        return SendResult("unknown")


@dataclass
class Materialization:
    inserted: int = 0
    replayed: int = 0
    failures: list[tuple[str, int, str]] = field(default_factory=list)
    next_cursor: str | None = None


def parse_cursor(after: str | None) -> tuple[ObjectId | None, int]:
    if after is None:
        return None, -1
    match = _CURSOR.fullmatch(after)
    if match is None:
        raise ValueError()
    return ObjectId(match[1]), int(match[2])


def _intents(db, after):
    start_id, position = parse_cursor(after)
    query = {"_notification_events": {"$exists": True, "$ne": []}}
    if start_id is not None:
        query["_id"] = {"$gte": start_id}
    source = db.applications.with_options(**_READ_OPTIONS)
    with source.find(query, {"_notification_events": 1}).sort("_id", 1) as documents:
        for application in documents:
            application_id = application["_id"]
            if not isinstance(application_id, ObjectId):
                raise ValueError()
            intents = application["_notification_events"]
            if not isinstance(intents, list):
                intents = [None]
            start = position + 1 if application_id == start_id else 0
            for number in range(start, len(intents)):
                yield application_id, number, intents[number]


def _identity(application_id, intent):
    if not isinstance(intent, dict):
        raise ValueError()
    event_id, transition, created_at = intent.get("id"), intent.get("transition"), intent.get("created_at")
    if (
        not isinstance(event_id, ObjectId)
        or intent.get("application_id") != application_id
        or intent.get("recipient_application_id") != application_id
        or not isinstance(transition, str) or transition not in _TRANSITIONS
        or not isinstance(created_at, datetime)
    ):
        raise ValueError()
    return {
        "_id": event_id, "application_id": application_id, "transition": transition,
        "created_at": aware(created_at),
    }


def _copy_intent(collection, application_id, intent):
    if isinstance(intent, dict) and intent.get("delivery_status") in ("sent", "failed"):
        # Legacy outcomes are preserved in their original source without resending.
        return "legacy"
    if not isinstance(intent, dict) or intent.get("delivery_status") != "pending":
        return "invalid_intent"
    try:
        identity = _identity(application_id, intent)
    except ValueError:
        return "invalid_intent"
    try:
        collection.insert_one({
            **identity, "delivery_status": "pending", "available_at": identity["created_at"],
            "attempt_count": 0, "attempts": [],
        })
        return "inserted"
    except DuplicateKeyError:
        original = collection.find_one({"_id": identity["_id"]}, {key: 1 for key in identity})
        if original is None or not isinstance(original.get("created_at"), datetime):
            return "inconsistent"
        original["created_at"] = aware(original["created_at"])
        return "replayed" if original == identity else "inconsistent"


def _durable_events(db):
    return db.notification_events.with_options(write_concern=_WRITE_CONCERN, **_READ_OPTIONS)


def materialize(db, *, max_batch: int, after: str | None = None) -> Materialization:
    """Visit a bounded page of durable transition intents without changing their source."""
    if type(max_batch) is not int or not 1 <= max_batch <= 1000:
        raise ValueError()
    collection = _durable_events(db)
    result = Materialization()
    previous = None
    with closing(_intents(db, after)) as intents:
        for index, (application_id, number, intent) in enumerate(intents):
            if index == max_batch:
                result.next_cursor = previous
                break
            previous = f"{application_id}:{number}"
            try:
                outcome = _copy_intent(collection, application_id, intent)
            except PyMongoError:
                outcome = "database_error"
            if outcome == "inserted":
                result.inserted += 1
            elif outcome == "replayed":
                result.replayed += 1
            elif outcome != "legacy":
                result.failures.append((str(application_id), number, outcome))
    return result


def _finish(collection, event, attempt_id, result, now, *, pre_send_failure=False):
    attempt_count = event["attempt_count"]
    expired = aware(event["lease_expires_at"]) <= now
    if expired and not pre_send_failure:
        # Keep a late SES message ID as reconciliation evidence; the status still needs an operator.
        result = SendResult("unknown", result.message_id)
    outcome = result.outcome
    if outcome == "retryable":
        status = "pending" if attempt_count < _MAX_ATTEMPTS else "failed"
    else:
        status = "failed" if outcome == "rejected" else outcome
    path = f"attempts.{attempt_count - 1}"
    fields = {
        "delivery_status": status, f"{path}.outcome": outcome, f"{path}.finished_at": now,
    }
    unset = {"lease_expires_at": "", "attempt_id": "", "available_at": ""}
    if status == "pending":
        fields["available_at"] = now + timedelta(seconds=_RETRY_SECONDS[attempt_count - 1])
        unset.pop("available_at")
    if result.message_id is not None:
        fields[f"{path}.message_id"] = result.message_id
    active_attempt = {
        "delivery_status": "sending", "attempt_id": attempt_id,
        "lease_expires_at": {"$lte" if expired else "$gt": now},
    }
    recovered_attempt = {
        "delivery_status": "unknown", "attempt_count": attempt_count,
        "attempts": {"$elemMatch": {"id": attempt_id, "message_id": {"$exists": False}}},
    }
    query = {"_id": event["_id"]}
    if pre_send_failure:
        # Recovery assumed a send was possible. This sender knows it never called SES.
        query["$or"] = [active_attempt, recovered_attempt]
    else:
        query.update(active_attempt)
    update = collection.update_one(query, {"$set": fields, "$unset": unset})
    if update.matched_count:
        return status
    if result.message_id is not None:
        # A different dispatcher may have recovered this same attempt first.
        # Attach evidence only while it is still the current unresolved attempt.
        evidence = collection.update_one(
            {"_id": event["_id"], **recovered_attempt},
            {"$set": {f"{path}.message_id": result.message_id}},
        )
        if evidence.matched_count:
            return "unknown"
    return "superseded"


def dispatch_one(db, sender: SesStatusSender, *, clock=utcnow) -> str | None:
    """Recover one expired attempt, or send after atomically reserving one attempt."""
    collection = _durable_events(db)
    now = clock()
    expired = collection.find_one(
        {"delivery_status": "sending", "lease_expires_at": {"$lte": now}},
        sort=[("lease_expires_at", 1), ("_id", 1)],
    )
    if expired is not None:
        return _finish(collection, expired, expired["attempt_id"], SendResult("unknown"), now)
    attempt_id = ObjectId()
    event = collection.find_one_and_update(
        {"delivery_status": "pending", "available_at": {"$lte": now}, "attempt_count": {"$lt": _MAX_ATTEMPTS}},
        {
            "$set": {"delivery_status": "sending", "attempt_id": attempt_id, "lease_expires_at": now + _ATTEMPT_LEASE},
            "$inc": {"attempt_count": 1},
            "$push": {"attempts": {"id": attempt_id, "started_at": now}},
        },
        sort=[("available_at", 1), ("_id", 1)],
        return_document=ReturnDocument.AFTER,
    )
    if event is None:
        return None
    owner = event["application_id"]
    try:
        application = db.applications.with_options(**_READ_OPTIONS).find_one(
            {"_id": owner, "_notification_events": {"$elemMatch": {
                "id": event["_id"], "application_id": owner, "recipient_application_id": owner,
                "transition": event["transition"], "delivery_status": "pending",
            }}},
            {"candidate.email": 1},
        )
    except PyMongoError:
        # Nothing was sent, so this is known non-acceptance, not an ambiguous attempt.
        return _finish(
            collection, event, attempt_id, SendResult("retryable"), clock(), pre_send_failure=True,
        )
    candidate = (application or {}).get("candidate")
    recipient = candidate.get("email") if isinstance(candidate, dict) else None
    if clock() >= aware(event["lease_expires_at"]):
        result = SendResult("unknown")
    elif not isinstance(recipient, str):
        result = SendResult("rejected")
    else:
        result = sender.send(recipient=recipient, application_id=owner, transition=event["transition"])
    return _finish(collection, event, attempt_id, result, clock())


def current_statuses(db, application_id, intents) -> dict:
    ids = [intent["id"] for intent in intents if intent["delivery_status"] == "pending"]
    if not ids:
        return {}
    results = {}
    collection = db.notification_events.with_options(**_READ_OPTIONS)
    records = collection.find(
        {"_id": {"$in": ids}, "application_id": application_id}, {"delivery_status": 1},
    )
    for record in records:
        status = record.get("delivery_status")
        if not isinstance(status, str) or status not in _DELIVERY_STATES:
            raise ValueError()
        results[record["_id"]] = status
    return results


def require_operator(db, auth) -> str:
    users = auth.get("authenticatedUsers", [])
    roles = auth.get("authenticatedUserRoles", [])
    allowed_roles = ({"role": _OPERATOR_ROLE, "db": "admin"}, {"role": _OPERATOR_ROLE, "db": db.name})
    if len(users) != 1 or not any(role in roles for role in allowed_roles):
        raise PermissionError()
    actor = users[0].get("user")
    if not isinstance(actor, str) or not _TOKEN.fullmatch(actor):
        raise PermissionError()
    return actor


def reconcile(db, *, auth, event_id, attempt_id, disposition, evidence_reference, message_id=None, now=None):
    """Resolve one unknown attempt using trusted connection auth and reviewed evidence."""
    actor_id = require_operator(db, auth)
    if (
        not isinstance(event_id, ObjectId) or not isinstance(attempt_id, ObjectId)
        or disposition not in ("accepted", "failed", "retryable")
        or not isinstance(evidence_reference, str) or not _TOKEN.fullmatch(evidence_reference)
        or (disposition == "accepted") != (message_id is not None)
        or (message_id is not None and (
            not isinstance(message_id, str) or not _MESSAGE_ID.fullmatch(message_id)
        ))
    ):
        raise ValueError()
    collection = _durable_events(db)
    query = {"_id": event_id, "delivery_status": "unknown"}
    event = collection.find_one({**query, "attempts.id": attempt_id})
    if event is None or event["attempts"][-1]["id"] != attempt_id:
        return False
    attempt_count = event["attempt_count"]
    recorded_message_id = event["attempts"][-1].get("message_id")
    if recorded_message_id is not None and recorded_message_id != message_id:
        return False
    now = now or utcnow()
    if disposition == "retryable" and attempt_count >= _MAX_ATTEMPTS:
        raise ValueError()
    status = "pending" if disposition == "retryable" else disposition
    fields = {"delivery_status": status}
    if status == "pending":
        fields["available_at"] = now + timedelta(seconds=_RETRY_SECONDS[attempt_count - 1])
    evidence = {
        "attempt_id": attempt_id, "operator_id": actor_id, "occurred_at": now,
        "disposition": disposition, "evidence_reference": evidence_reference,
    }
    if message_id is not None:
        evidence["message_id"] = message_id
    # Match the evidence observed for this attempt, including the absence of an SES ID.
    message_match = {"$exists": False} if recorded_message_id is None else recorded_message_id
    query["attempt_count"] = attempt_count
    query["attempts"] = {"$elemMatch": {"id": attempt_id, "message_id": message_match}}
    return bool(collection.update_one(
        query, {"$set": fields, "$push": {"reconciliations": evidence}},
    ).matched_count)
