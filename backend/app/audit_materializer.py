"""Copy committed audit intents to the append-only canonical collection."""

import argparse
import hashlib
import json
import re
import sys
import warnings
from contextlib import closing
from dataclasses import dataclass, field
from datetime import UTC, datetime
from urllib.parse import unquote

from bson import ObjectId
from bson.json_util import CANONICAL_JSON_OPTIONS, dumps
from pymongo import MongoClient, ReadPreference
from pymongo.errors import DuplicateKeyError, PyMongoError
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern

from app.ai.audit import (
    SERVICE_NAME, _VERSION_DIGEST, build_ai_audit_event, resume_audit_reference, validate_ai_source_key,
)
from app.ai.anomalies import AnomalyCode
from app.config import Settings


_SOURCES = {
    "applications": ("application", frozenset({
        "application.transitioned", "application.viewed", "application.interviewers.updated",
        "scorecard.draft.created", "scorecard.draft.saved", "scorecard.submitted",
        "scorecard.reopened", "ai.assessment.viewed", "ai.reanalysis.requested",
    })),
    "job_requisitions": ("job_requisition", frozenset({
        "requisition.created", "requisition.updated", "requisition.published", "requisition.closed",
        "requisition.responsible_managers.updated",
    })),
    "internal_users": ("user", frozenset({"user.created", "user.roles_updated", "user.deactivated"})),
}
_MAX_BATCH = 1000
_CURSOR = re.compile(
    r"(applications|job_requisitions|internal_users):([0-9a-f]{24}):([0-9]{1,10})"
)
_REANALYSIS_RUN_ID = re.compile(r"[0-9a-f]{32}")
_RESUME_KEY = re.compile(r"resumes/[0-9a-f]{24}/[0-9a-f]{32}\.pdf")
_CANONICAL_OPTIONS = (
    "model_version", "prompt_version", "schema_version", "embedding_model_version",
)
_READ_OPTIONS = {"read_concern": ReadConcern("majority"), "read_preference": ReadPreference.PRIMARY}
_WRITE_CONCERN = WriteConcern(w="majority", j=True)


@dataclass(frozen=True)
class Source:
    collection: str
    document_id: ObjectId
    position: int

    def cursor(self) -> str:
        return f"{self.collection}:{self.document_id}:{self.position}"


@dataclass(frozen=True)
class Failure:
    collection: str
    document_id: ObjectId | None
    position: int | None
    code: str

    def cursor(self) -> str:
        if self.document_id is None:
            return f"{self.collection}:unknown"
        return f"{self.collection}:{self.document_id}:{self.position}"


@dataclass
class Batch:
    inserted: int = 0
    replayed: int = 0
    failures: list[Failure] = field(default_factory=list)
    next_cursor: str | None = None


def _parse_cursor(value: str | None) -> Source | None:
    if value is None:
        return None
    match = _CURSOR.fullmatch(value)
    if match is None:
        raise ValueError()
    collection, identifier, position = match.groups()
    return Source(collection, ObjectId(identifier), int(position))


def _intents(db, after, failures):
    collections = tuple(_SOURCES)
    start = 0 if after is None else collections.index(after.collection)
    for name in collections[start:]:
        query = {"_audit": {"$exists": True, "$ne": []}}
        collection = db[name].with_options(**_READ_OPTIONS)
        if (after is None or name != after.collection) and collection.find_one(
            {**query, "_id": {"$not": {"$type": "objectId"}}}, {"_id": 1},
        ) is not None:
            failures.append(Failure(name, None, None, "invalid_owner_id"))
        query["_id"] = {"$type": "objectId"}
        if after is not None and name == after.collection:
            query["_id"]["$gte"] = after.document_id
        with collection.find(query, {"_audit": 1}).sort("_id", 1) as documents:
            for document in documents:
                document_id = document["_id"]
                events = document["_audit"]
                if not isinstance(events, list):
                    events = [None]
                offset = 0
                if after is not None and name == after.collection and document_id == after.document_id:
                    offset = after.position + 1
                for position in range(offset, len(events)):
                    yield Source(name, document_id, position), events[position]


def _object_id(value) -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    if isinstance(value, str) and ObjectId.is_valid(value):
        return ObjectId(value)
    raise ValueError()


def _occurred_at(value) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
        if value.tzinfo is None:
            raise ValueError()
    if not isinstance(value, datetime):
        raise ValueError()
    value = value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
    # Duplicate comparison uses the same precision as BSON.
    return value.replace(microsecond=value.microsecond // 1000 * 1000)


def _derived_id(namespace: str, identity: str) -> ObjectId:
    # The full identity is also stored and compared. A truncated digest collision
    # is an inconsistency and never permits updating the record.
    digest = hashlib.sha256(f"hiretrack:audit:{namespace}:v1:{identity}".encode("ascii")).digest()
    return ObjectId(digest[:12])


def _normalise_service(event, source, record):
    if source.collection != "applications" or event.get("service_name") != SERVICE_NAME:
        raise ValueError()
    input_reference = event.get("input_reference")
    if input_reference is not None:
        if not isinstance(input_reference, str) or len(input_reference) > 512:
            raise ValueError()
        key, separator, encoded_version = input_reference.partition("#")
        if not _RESUME_KEY.fullmatch(key) or key.split("/")[1] != str(source.document_id):
            raise ValueError()
        if separator:
            if encoded_version.startswith("sha256:"):
                if not _VERSION_DIGEST.fullmatch(encoded_version):
                    raise ValueError()
            elif resume_audit_reference({
                "object_key": key, "object_version": unquote(encoded_version, errors="strict"),
            }) != input_reference:
                raise ValueError()
    options = {key: event[key] for key in _CANONICAL_OPTIONS if key in event}
    counts = event.get("masked_counts")
    if counts is not None and (
        not isinstance(counts, dict)
        or any(type(count) is not int or not 0 <= count <= 2**63 - 1 for count in counts.values())
    ):
        raise ValueError()
    safe = build_ai_audit_event(
        action=record["action"], entity_id=str(source.document_id),
        input_reference=input_reference,
        output_reference=(
            str(_object_id(event["output_reference"])) if "output_reference" in event else None
        ),
        anomaly_code=AnomalyCode(event["anomaly_code"]) if "anomaly_code" in event else None,
        masked_counts=counts,
        **options,
    )
    for key in (*_CANONICAL_OPTIONS, "input_reference", "output_reference", "anomaly_code", "masked_counts"):
        if key in safe:
            record[key] = safe[key]
    record["service_name"] = SERVICE_NAME


def _normalise(source: Source, event) -> dict:
    if not isinstance(event, dict):
        raise ValueError()
    entity_type, actions = _SOURCES[source.collection]
    action = event.get("action")
    actor_type = event.get("actor_type")
    if not isinstance(action, str) or event.get("entity_type", entity_type) != entity_type:
        raise ValueError()
    if _object_id(event.get("entity_id", source.document_id)) != source.document_id:
        raise ValueError()
    occurred_at = _occurred_at(event.get("occurred_at"))
    record = {
        "actor_type": actor_type,
        "action": action,
        "entity_type": entity_type,
        "entity_id": source.document_id,
        "occurred_at": occurred_at,
        "source": {
            "collection": source.collection, "document_id": source.document_id,
            "position": source.position,
        },
    }
    if actor_type == "service":
        _normalise_service(event, source, record)
        if "source_event_key" in event:
            record["source_event_key"] = validate_ai_source_key(
                event["source_event_key"], str(source.document_id), action,
            )
    elif actor_type == "human_user" and action in actions:
        record["actor_id"] = str(_object_id(event.get("actor_id")))
        if action == "ai.reanalysis.requested":
            run_id = event.get("run_id")
            if (
                not isinstance(event.get("id"), ObjectId)
                or event.get("entity_type") != "application"
                or "entity_id" not in event
                or not isinstance(run_id, str)
                or _REANALYSIS_RUN_ID.fullmatch(run_id) is None
            ):
                raise ValueError()
            record["run_id"] = run_id
        elif "input_reference" in event:
            record["input_reference"] = str(_object_id(event["input_reference"]))
    elif (actor_type == "management_command" and source.collection == "internal_users"
          and action == "user.bootstrapped" and event.get("actor_id") == "bootstrap_admin"):
        record["actor_id"] = "bootstrap_admin"
    else:
        raise ValueError()
    if "source_event_key" in record:
        record["_id"] = _derived_id("ai", record["source_event_key"])
    elif "source_operation_id" in event and action == "application.viewed":
        operation_id = _object_id(event["source_operation_id"])
        record["source"]["operation_id"] = operation_id
        record["_id"] = _derived_id("read", f"{source.document_id}:{operation_id}")
    elif "id" in event:
        record["_id"] = _object_id(event["id"])
    else:
        record["_id"] = _derived_id("legacy", source.cursor())
    return record


def canonical_application_audit_view(document, application_id):
    """Validate canonical metadata and expose only the approved audit fields."""

    source = document["source"]
    if (
        not isinstance(document.get("occurred_at"), datetime)
        or not isinstance(source, dict)
        or source.get("collection") != "applications"
        or source.get("document_id") != application_id
        or type(source.get("position")) is not int
        or source["position"] < 0
    ):
        raise ValueError()
    event = {**document, "id": document["_id"]}
    if "operation_id" in source:
        event["source_operation_id"] = source["operation_id"]
    result = _normalise(Source("applications", application_id, source["position"]), event)
    if result["_id"] != document["_id"]:
        raise ValueError()
    result["id"] = str(result.pop("_id"))
    result["entity_id"] = str(result["entity_id"])
    result["source"]["document_id"] = str(result["source"]["document_id"])
    if "operation_id" in result["source"]:
        result["source"]["operation_id"] = str(result["source"]["operation_id"])
    return result


def _insert(collection, expected):
    occupied = collection.find_one({
        "entity_id": expected["entity_id"], "source.collection": expected["source"]["collection"],
        "source.position": expected["source"]["position"],
        "_id": {"$ne": expected["_id"]},
    }, {"_id": 1})
    if occupied is not None:
        return "inconsistent"
    try:
        collection.insert_one(expected)
        return "inserted"
    except DuplicateKeyError:
        existing = collection.find_one({"_id": expected["_id"]})
        if existing is None:
            return "inconsistent"
        left = dumps(existing, json_options=CANONICAL_JSON_OPTIONS, sort_keys=True)
        right = dumps(expected, json_options=CANONICAL_JSON_OPTIONS, sort_keys=True)
        return "replayed" if left == right else "inconsistent"


def materialize_batch(db, *, max_batch: int, after: str | None = None) -> Batch:
    """Visit at most max_batch intents, returning safe failures and a continuation."""

    if type(max_batch) is not int or not 1 <= max_batch <= _MAX_BATCH:
        raise ValueError()
    collection = db.audit_records.with_options(write_concern=_WRITE_CONCERN, **_READ_OPTIONS)
    batch = Batch()
    last = None
    with closing(_intents(db, _parse_cursor(after), batch.failures)) as intents:
        for index, (source, event) in enumerate(intents):
            if index == max_batch:
                batch.next_cursor = last.cursor()
                break
            last = source
            try:
                expected = _normalise(source, event)
            except (ValueError, TypeError, OverflowError, AttributeError):
                outcome = "invalid_intent"
            else:
                try:
                    outcome = _insert(collection, expected)
                except PyMongoError:
                    outcome = "database_error"
                except (ValueError, TypeError, OverflowError):
                    outcome = "inconsistent"
            if outcome == "inserted":
                batch.inserted += 1
            elif outcome == "replayed":
                batch.replayed += 1
            else:
                batch.failures.append(Failure(source.collection, source.document_id, source.position, outcome))
    return batch


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError() from None


def main(argv: list[str] | None = None) -> int:
    parser = _Parser(description="Materialize a bounded batch of audit intents.", allow_abbrev=False)
    parser.add_argument("--max-batch", type=int, required=True)
    parser.add_argument("--after")
    client = None
    try:
        args = parser.parse_args(argv)
        if not 1 <= args.max_batch <= _MAX_BATCH:
            raise ValueError()
        _parse_cursor(args.after)
        settings = Settings()
        if settings.mongodb_uri is None:
            raise ValueError()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            client = MongoClient(
                settings.mongodb_uri.get_secret_value(), serverSelectionTimeoutMS=2000,
                connectTimeoutMS=2000, socketTimeoutMS=5000, timeoutMS=10000,
            )
        db = client[settings.mongodb_database]
        batch = materialize_batch(db, max_batch=args.max_batch, after=args.after)
        print(json.dumps({
            "inserted": batch.inserted, "replayed": batch.replayed,
            "failed": len(batch.failures), "next_cursor": batch.next_cursor,
            "failures": [{"source": failure.cursor(), "code": failure.code} for failure in batch.failures],
        }))
        return 1 if batch.failures else 0
    except (ValueError, OSError, Warning, PyMongoError):
        print("Audit materialization unavailable; verify configuration and privileges.", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":
    raise SystemExit(main())
