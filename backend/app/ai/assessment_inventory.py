"""Read-only inventory of stored AI assessments (KAA-05, #146, AWS-SHARED-05).

The worker inserts an assessment document *before* the fenced application update that publishes
its pointer, so a failed publication, a crash after the insert, a stale worker or an insert that
was applied but reported as failed can leave a document that nothing points to. This module only
*classifies*; it never writes or deletes. The operator-controlled cleanup of PR #170 (stopped
worker, settled writes, recorded scope, separate authorization) decides what to do with a class.

What keeps an assessment alive: ``resume.assessment_id`` of *any* application (the keep set is the union
over all applications; a pointer held only by a different application than the document's owner is
reported in ``cross_references`` and the document is held) and, once reanalysis keeps history
(``docs/architecture/AI_REANALYSIS_CONTRACT.md``), ``ai_last_result.assessment_id`` (the newest published
result, protected independently of the history window) and every ``ai_history[].assessment_id``. The reader
shows a result only through such a pointer, so an unreferenced document is invisible but is
never to be deleted on that ground alone:

- ``REFERENCED``: kept.
- ``IN_FLIGHT``: the application's claim for this very attempt is ``processing`` with a live lease,
  so the document is about to be published or refused. Hold.
- ``RECENT``: created within the settle window; writes may still be arriving. Hold.
- ``UNKNOWN``: the document or its application does not have the expected shape, only another
  application points at it, its creation time is missing or not a date (so the settle window cannot be
  judged), or the run, claim, lease or publication state cannot be verified. Report, never delete.
- ``ORPHAN_*``: unreferenced and not in flight; deletion candidates, each to be re-verified with
  ``classify_assessment`` immediately before it is acted on.

The scan fails closed (``UnreadableReferences``) when an application holds a ``resume`` field this
module does not know, a malformed ``ai_history`` or an ``ai_history`` entry with a field outside
``KNOWN_HISTORY_FIELDS``, or a malformed ``ai_last_result`` or one with a field outside
``KNOWN_LAST_RESULT_FIELDS``, because an unknown field could be a reference.
Only identifiers, attempt numbers and class names are reported: no profile, criterion, version
text, resume content or exception message.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from bson import ObjectId

from app.ai.anomalies import StageStatus

# Every key the application code writes under `resume` (intake, worker, lease renewal and recovery).
KNOWN_RESUME_FIELDS = frozenset(
    {
        "object_key", "object_version", "content_type", "size_bytes", "sha256", "verified_at",
        "run_id", "processing_status", "attempt", "attempts", "started_at", "finished_at",
        "lease_id", "lease_expires_at", "anomaly_code", "assessment_id",
        # Written by the reanalysis admission (#216) and by the publication of a result with a recorded input (#215).
        "run_kind", "requested_by", "requested_at", "assessment_input",
    }
)
# Every key an `ai_history` entry may hold (docs/architecture/AI_REANALYSIS_CONTRACT.md, section 2). An entry
# with another key could carry a reference this module cannot see, so the scan stops instead.
KNOWN_HISTORY_FIELDS = frozenset(
    {"run_id", "run_kind", "processing_status", "anomaly_code", "assessment_id", "input", "requested_at", "finished_at"}
)
# Every key `ai_last_result` may hold (the newest published result of a closed run, section 2.3 of the same
# contract). Its `assessment_id` keeps a document alive even after the history window has dropped the run.
KNOWN_LAST_RESULT_FIELDS = frozenset({"run_id", "assessment_id", "input", "processing_status", "finished_at"})
_INVALID_APPLICATION_ID = "<invalid application ID>"
DEFAULT_SETTLE_SECONDS = 60.0
_ASSESSMENT_FIELDS = {"application_id": 1, "run_id": 1, "attempt": 1, "created_at": 1}
# Inclusion projection for ai_embeddings: never project or read raw `vector` values.
_EMBEDDING_FIELDS = {"application_id": 1, "run_id": 1, "assessment_id": 1, "job_id": 1, "created_at": 1}


class Classification(StrEnum):
    REFERENCED = "referenced"
    IN_FLIGHT = "in_flight"
    RECENT = "recent"
    UNKNOWN = "unknown"
    ORPHAN_SUPERSEDED = "orphan_superseded"  # another attempt of the same run is published
    ORPHAN_UNPUBLISHED = "orphan_unpublished"  # the run has no published result and this attempt is over
    ORPHAN_REPLACED_RUN = "orphan_replaced_run"  # the application moved on to another run
    ORPHAN_APPLICATION_MISSING = "orphan_application_missing"


ORPHANS = frozenset(c for c in Classification if c.name.startswith("ORPHAN_"))


class UnreadableReferences(Exception):
    """The application records cannot be read safely; the message carries a count, never a data-controlled key."""


@dataclass(frozen=True)
class InventoryItem:
    assessment_id: str
    application_id: str | None
    run_id: str | None
    attempt: int | None
    classification: Classification
    reason: str  # a fixed phrase, never data


@dataclass(frozen=True)
class InventoryReport:
    items: tuple[InventoryItem, ...]
    dangling: tuple[tuple[str, str], ...]  # (application_id, assessment_id) pointers to a missing document
    # (holder application_id, assessment_id): a pointer to a document of another application (an integrity finding)
    cross_references: tuple[tuple[str, str], ...] = ()

    def counts(self) -> dict[str, int]:
        return dict(Counter(item.classification.value for item in self.items))

    def candidates(self) -> tuple[InventoryItem, ...]:
        return tuple(item for item in self.items if item.classification in ORPHANS)


@dataclass(frozen=True)
class EmbeddingInventoryItem:
    embedding_id: str
    assessment_id: str | None
    application_id: str | None
    run_id: str | None
    classification: Classification
    reason: str  # fixed phrase, never data


@dataclass(frozen=True)
class EmbeddingInventoryReport:
    items: tuple[EmbeddingInventoryItem, ...]
    cross_references: tuple[tuple[str, str], ...] = ()

    def counts(self) -> dict[str, int]:
        return dict(Counter(item.classification.value for item in self.items))

    def candidates(self) -> tuple[EmbeddingInventoryItem, ...]:
        return tuple(item for item in self.items if item.classification in ORPHANS)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _is_id(value) -> bool:
    return isinstance(value, ObjectId)


def _references(application: dict) -> tuple[set[ObjectId], set[str]]:
    """The assessment ids an application keeps, and the run ids its history has closed."""

    refs: set[ObjectId] = set()
    runs: set[str] = set()
    pointer = (application.get("resume") or {}).get("assessment_id")
    if pointer is not None:
        if not _is_id(pointer):
            raise UnreadableReferences("malformed resume.assessment_id")
        refs.add(pointer)
    last = application.get("ai_last_result")
    if last is not None:
        if not isinstance(last, dict) or not isinstance(last.get("run_id"), str) or not _is_id(last.get("assessment_id")):
            raise UnreadableReferences("malformed ai_last_result")
        extra = set(last) - KNOWN_LAST_RESULT_FIELDS
        if extra:
            raise UnreadableReferences(f"unknown ai_last_result fields ({len(extra)})")
        refs.add(last["assessment_id"])
    history = application.get("ai_history")
    if history is None:
        return refs, runs
    if not isinstance(history, list):
        raise UnreadableReferences("malformed ai_history")
    for entry in history:
        if not isinstance(entry, dict) or not isinstance(entry.get("run_id"), str):
            raise UnreadableReferences("malformed ai_history")
        extra = set(entry) - KNOWN_HISTORY_FIELDS
        if extra:
            raise UnreadableReferences(f"unknown ai_history fields ({len(extra)})")
        runs.add(entry["run_id"])
        referenced = entry.get("assessment_id")
        if referenced is not None:
            if not _is_id(referenced):
                raise UnreadableReferences("malformed ai_history")
            refs.add(referenced)
    return refs, runs


def _reference_pairs(application: dict) -> set[tuple[ObjectId, str]]:
    """(assessment_id, run_id) pairs held by an application across resume, ai_last_result, and ai_history."""

    pairs: set[tuple[ObjectId, str]] = set()
    resume = application.get("resume")
    if isinstance(resume, dict):
        pointer = resume.get("assessment_id")
        run_id = resume.get("run_id")
        if _is_id(pointer) and isinstance(run_id, str):
            pairs.add((pointer, run_id))
    last = application.get("ai_last_result")
    if isinstance(last, dict) and _is_id(last.get("assessment_id")) and isinstance(last.get("run_id"), str):
        pairs.add((last["assessment_id"], last["run_id"]))
    history = application.get("ai_history")
    if isinstance(history, list):
        for entry in history:
            if isinstance(entry, dict) and _is_id(entry.get("assessment_id")) and isinstance(entry.get("run_id"), str):
                pairs.add((entry["assessment_id"], entry["run_id"]))
    return pairs


def _load_applications(db) -> tuple[dict[object, dict], dict[ObjectId, set[object]]]:
    """Every application's record, and for each referenced assessment id the applications that name it."""

    loaded: dict[object, dict] = {}
    holders: dict[ObjectId, set[object]] = {}
    unknown: set[str] = set()
    for application in db.applications.find({}, {"resume": 1, "ai_history": 1, "ai_last_result": 1}):
        resume = application.get("resume")
        if resume is not None:
            if not isinstance(resume, dict):
                raise UnreadableReferences("malformed resume")
            unknown |= set(resume) - KNOWN_RESUME_FIELDS
        refs, closed_runs = _references(application)
        # A BSON _id may be an embedded document (not hashable) or free text: key the record by an opaque token, so
        # one malformed application never stops the scan, its references still protect their documents, and its raw
        # identifier is never kept or reported.
        key = application["_id"] if _is_id(application["_id"]) else _MalformedApplicationKey()
        loaded[key] = {
            "resume": resume,
            "refs": refs,
            "ref_pairs": _reference_pairs(application),
            "closed_runs": closed_runs,
        }
        for ref in refs:
            holders.setdefault(ref, set()).add(key)
    if unknown:
        raise UnreadableReferences(f"unknown resume fields ({len(unknown)})")
    return loaded, holders


# A run ID is ``secrets.token_hex(16)`` (app/applications.py). Anything else may hold free-form text and must
# not reach the report or the saved operator evidence.
_RUN_ID = re.compile(r"[0-9a-f]{32}")


def _is_run_id(value) -> bool:
    return isinstance(value, str) and _RUN_ID.fullmatch(value) is not None


def _shape_problem(document: dict) -> str | None:
    attempt = document.get("attempt")
    run_id = document.get("run_id")
    if not _is_id(document.get("_id")):
        return "_id is not an assessment identifier"
    if not _is_id(document.get("application_id")):
        return "application_id is not an identifier"
    if not _is_run_id(run_id):
        return "run_id is missing or malformed"
    if type(attempt) is not int or attempt < 1:
        return "attempt is missing or malformed"
    return None


def _classify(document: dict, applications: dict[ObjectId, dict], holders, find_assessment, now: datetime, settle: float):
    problem = _shape_problem(document)
    if problem is not None:
        return Classification.UNKNOWN, "document shape: " + problem
    # The keep set is the union over all applications: a retained application's pointer protects a document
    # whichever application owns it. A pointer held only by another application is an integrity finding.
    named_by = holders.get(document["_id"], set())
    if document["application_id"] in named_by:
        return Classification.REFERENCED, "an application pointer names it"
    if named_by:
        return Classification.UNKNOWN, "only another application points at it"
    created = document.get("created_at")
    if not isinstance(created, datetime):
        return Classification.UNKNOWN, "the document's age cannot be determined"
    recent = settle > 0 and _aware(created) > now - timedelta(seconds=settle)
    application = applications.get(document["application_id"])
    if application is None:
        if recent:
            return Classification.RECENT, "created within the settle window"
        return Classification.ORPHAN_APPLICATION_MISSING, "the application no longer exists"
    resume = application["resume"]
    if not resume or not _is_run_id(resume.get("run_id")):
        return Classification.UNKNOWN, "the application has no valid run identifier"
    if recent:
        return Classification.RECENT, "created within the settle window"
    status = resume.get("processing_status")
    if not isinstance(status, str) or status not in StageStatus:
        return Classification.UNKNOWN, "the application's processing status cannot be verified"
    run_id, attempt = document["run_id"], document["attempt"]
    if run_id != resume["run_id"]:
        return Classification.ORPHAN_REPLACED_RUN, "the application moved on to another run"
    current = resume.get("attempt")
    if type(current) is not int or attempt > current:
        return Classification.UNKNOWN, "the attempt is ahead of the application's claim counter"
    expires = resume.get("lease_expires_at")
    if attempt == current and status == StageStatus.PROCESSING:
        if not isinstance(expires, datetime):
            return Classification.UNKNOWN, "the lease of the current claim cannot be verified"
        if _aware(expires) > now:
            return Classification.IN_FLIGHT, "the claim for this attempt holds a live lease"
    pointer = resume.get("assessment_id")
    published_status = status in (StageStatus.COMPLETED, StageStatus.UNCERTAIN)
    if pointer is not None or published_status:
        published = find_assessment(pointer) if pointer is not None else None
        if (
            not published_status
            or published is None
            or published.get("application_id") != document["application_id"]
            or published.get("run_id") != run_id
            or type(published.get("attempt")) is not int
            or not attempt < published["attempt"] <= current
        ):
            return Classification.UNKNOWN, "the published attempt cannot be verified"
        return Classification.ORPHAN_SUPERSEDED, "another attempt of this run is published"
    return Classification.ORPHAN_UNPUBLISHED, "this attempt ended without a published result"


def _check_settle(settle_seconds) -> None:
    """A settle window is a finite number of seconds, zero or more. Zero switches the hold off and is for tests."""

    if (
        isinstance(settle_seconds, bool)
        or not isinstance(settle_seconds, int | float)
        or not math.isfinite(settle_seconds)
        or settle_seconds < 0
    ):
        raise ValueError("settle_seconds must be a finite number of seconds, zero or more")


class _MalformedApplicationKey:
    """Stands for an application whose ``_id`` is not an ObjectId; compares by identity and holds no data."""

    __slots__ = ()


def _safe_application_id(value) -> str:
    """An application identifier for the report, or a fixed marker: the data may hold private text."""

    return str(value) if _is_id(value) else _INVALID_APPLICATION_ID


def _item(document: dict, classification: Classification, reason: str) -> InventoryItem:
    assessment_id = document["_id"]
    application_id = document.get("application_id")
    run_id, attempt = document.get("run_id"), document.get("attempt")
    return InventoryItem(
        assessment_id=str(assessment_id) if _is_id(assessment_id) else "<invalid assessment ID>",
        application_id=str(application_id) if _is_id(application_id) else None,
        run_id=run_id if _is_run_id(run_id) else None,
        attempt=attempt if type(attempt) is int and attempt >= 1 else None,
        classification=classification,
        reason=reason,
    )


def inventory_assessments(db, *, now: datetime | None = None, settle_seconds: float = DEFAULT_SETTLE_SECONDS):
    """Classify every stored assessment. Read-only; fails closed on references it cannot read."""

    _check_settle(settle_seconds)
    now = _aware(now or datetime.now(UTC))
    applications, holders = _load_applications(db)
    assessments = list(db.ai_assessments.find({}, _ASSESSMENT_FIELDS))
    documents = {document["_id"]: document for document in assessments if _is_id(document["_id"])}
    items = [
        _item(document, *_classify(document, applications, holders, documents.get, now, settle_seconds))
        for document in assessments
    ]
    dangling = sorted(
        (_safe_application_id(app_id), str(ref))
        for app_id, application in applications.items()
        for ref in application["refs"]
        if ref not in documents
    )
    cross = sorted(
        (_safe_application_id(holder), str(document_id))
        for document_id, named_by in holders.items()
        if document_id in documents
        for holder in named_by
        if holder != documents[document_id].get("application_id")
    )
    return InventoryReport(tuple(sorted(items, key=lambda item: item.assessment_id)), tuple(dangling), tuple(cross))


def classify_assessment(
    db,
    assessment_id: ObjectId | str,
    *,
    now: datetime | None = None,
    settle_seconds: float = DEFAULT_SETTLE_SECONDS,
):
    """Re-verify an ObjectId or the hex assessment ID from the report with fresh reads.

    Returns None when the document is gone. Invalid strings raise bson.errors.InvalidId.
    """

    _check_settle(settle_seconds)
    now = _aware(now or datetime.now(UTC))
    if isinstance(assessment_id, str):
        assessment_id = ObjectId(assessment_id)

    def find_assessment(identifier):
        return db.ai_assessments.find_one({"_id": identifier}, _ASSESSMENT_FIELDS)

    document = find_assessment(assessment_id)
    if document is None:
        return None
    applications, holders = _load_applications(db)
    return _item(document, *_classify(document, applications, holders, find_assessment, now, settle_seconds))


def _embedding_shape_problem(document: dict) -> str | None:
    if not _is_id(document.get("_id")):
        return "_id is not an embedding identifier"
    if not _is_id(document.get("application_id")):
        return "application_id is not an identifier"
    if not _is_id(document.get("assessment_id")):
        return "assessment_id is not an identifier"
    if not _is_id(document.get("job_id")):
        return "job_id is not an identifier"
    if not _is_run_id(document.get("run_id")):
        return "run_id is missing or malformed"
    return None


def _classify_embedding(
    document: dict,
    applications: dict[object, dict],
    holders: dict[ObjectId, set[object]],
    now: datetime,
    settle: float,
) -> tuple[Classification, str]:
    problem = _embedding_shape_problem(document)
    if problem is not None:
        return Classification.UNKNOWN, "document shape: " + problem
    named_by = holders.get(document["assessment_id"], set())
    if document["application_id"] in named_by:
        owner = applications[document["application_id"]]
        if (document["assessment_id"], document["run_id"]) in owner["ref_pairs"]:
            return Classification.REFERENCED, "an application pointer names its assessment"
        return Classification.UNKNOWN, "embedding run does not match referenced assessment pointer"
    if named_by:
        return Classification.UNKNOWN, "only another application points at its assessment"
    created = document.get("created_at")
    if not isinstance(created, datetime):
        return Classification.UNKNOWN, "the document's age cannot be determined"
    recent = settle > 0 and _aware(created) > now - timedelta(seconds=settle)
    application = applications.get(document["application_id"])
    if application is None:
        if recent:
            return Classification.RECENT, "created within the settle window"
        return Classification.ORPHAN_APPLICATION_MISSING, "the application no longer exists"
    resume = application["resume"]
    if not resume or not _is_run_id(resume.get("run_id")):
        return Classification.UNKNOWN, "the application has no valid run identifier"
    if recent:
        return Classification.RECENT, "created within the settle window"
    status = resume.get("processing_status")
    if not isinstance(status, str) or status not in StageStatus:
        return Classification.UNKNOWN, "the application's processing status cannot be verified"
    if document["run_id"] != resume["run_id"]:
        return Classification.ORPHAN_REPLACED_RUN, "the application moved on to another run"
    if status == StageStatus.PROCESSING:
        expires = resume.get("lease_expires_at")
        if not isinstance(expires, datetime):
            return Classification.UNKNOWN, "the lease of the current claim cannot be verified"
        if _aware(expires) > now:
            return Classification.IN_FLIGHT, "the claim for this run holds a live lease"
    pointer = resume.get("assessment_id")
    published_status = status in (StageStatus.COMPLETED, StageStatus.UNCERTAIN)
    if pointer is not None or published_status:
        if published_status and _is_id(pointer) and pointer != document["assessment_id"]:
            return Classification.ORPHAN_SUPERSEDED, "another attempt of this run is published"
        return Classification.UNKNOWN, "the published attempt cannot be verified"
    return Classification.ORPHAN_UNPUBLISHED, "this attempt ended without a published result"


def _embedding_item(document: dict, classification: Classification, reason: str) -> EmbeddingInventoryItem:
    embedding_id = document.get("_id")
    assessment_id = document.get("assessment_id")
    application_id = document.get("application_id")
    run_id = document.get("run_id")
    return EmbeddingInventoryItem(
        embedding_id=str(embedding_id) if _is_id(embedding_id) else "<invalid embedding ID>",
        assessment_id=str(assessment_id) if _is_id(assessment_id) else None,
        application_id=str(application_id) if _is_id(application_id) else None,
        run_id=run_id if _is_run_id(run_id) else None,
        classification=classification,
        reason=reason,
    )


def inventory_embeddings(
    db,
    *,
    now: datetime | None = None,
    settle_seconds: float = DEFAULT_SETTLE_SECONDS,
) -> EmbeddingInventoryReport:
    """Classify every stored AI embedding. Read-only; never projects raw vectors; fails closed on unreadable references."""

    _check_settle(settle_seconds)
    now = _aware(now or datetime.now(UTC))
    applications, holders = _load_applications(db)
    embeddings = list(db.ai_embeddings.find({}, _EMBEDDING_FIELDS))
    items = [
        _embedding_item(document, *_classify_embedding(document, applications, holders, now, settle_seconds))
        for document in embeddings
    ]
    cross = sorted(
        {
            (_safe_application_id(holder), str(document["_id"]))
            for document in embeddings
            if _is_id(document.get("_id")) and _is_id(document.get("assessment_id"))
            for holder in holders.get(document["assessment_id"], set())
            if holder != document.get("application_id")
        }
    )
    return EmbeddingInventoryReport(tuple(sorted(items, key=lambda item: item.embedding_id)), tuple(cross))


def classify_embedding(
    db,
    embedding_id: ObjectId | str,
    *,
    now: datetime | None = None,
    settle_seconds: float = DEFAULT_SETTLE_SECONDS,
) -> EmbeddingInventoryItem | None:
    """Re-verify an ObjectId or hex embedding ID from the report with fresh reads.

    Returns None when the document is gone. Invalid strings raise bson.errors.InvalidId.
    Never projects the raw vector field.
    """

    _check_settle(settle_seconds)
    now = _aware(now or datetime.now(UTC))
    if isinstance(embedding_id, str):
        embedding_id = ObjectId(embedding_id)
    document = db.ai_embeddings.find_one({"_id": embedding_id}, _EMBEDDING_FIELDS)
    if document is None:
        return None
    applications, holders = _load_applications(db)
    return _embedding_item(document, *_classify_embedding(document, applications, holders, now, settle_seconds))
