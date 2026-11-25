"""Fixed runtime index contract; request paths verify and operators prepare."""

from dataclasses import dataclass

from app.user_identity import EMAIL_INDEX, prepare_user_indexes, verify_user_indexes


class RuntimeIndexError(Exception):
    """Required index metadata is missing or incompatible."""


@dataclass(frozen=True)
class _Index:
    name: str
    keys: tuple[tuple[str, int], ...]
    unique: bool = False
    sparse: bool = False
    ttl: int | None = None


_APPLICATION = (
    _Index("uq_application_upload_secret", (("_upload_secret_hash", 1),), unique=True, sparse=True),
    _Index("uq_application_completion", (("_upload.completion_hash", 1),), unique=True, sparse=True),
)
_CANDIDATE = (_Index("ix_candidate_read_hash", (("sessions.token_hash", 1),), sparse=True),)
_LIMITS = (_Index("ttl_candidate_limits", (("expires_at", 1),), ttl=0),)
_STAFF_SESSIONS = (_Index("ttl_staff_sessions", (("expires_at", 1),), ttl=0),)
_AUDIT = (_Index("ix_audit_entity_time", (("entity_id", 1), ("occurred_at", -1))),)


def _matches(metadata, spec):
    return (
        tuple(metadata.get("key", ())) == spec.keys
        and metadata.get("unique", False) is spec.unique
        and metadata.get("sparse", False) is spec.sparse
        and not metadata.get("hidden", False)
        and metadata.get("expireAfterSeconds") == spec.ttl
        and "partialFilterExpression" not in metadata
        and metadata.get("collation", {}).get("locale", "simple") == "simple"
    )


def _inspect(collection, specs, *, missing_allowed=False):
    indexes = collection.index_information()
    for spec in specs:
        existing = indexes.get(spec.name)
        if existing is not None:
            if not _matches(existing, spec):
                raise RuntimeIndexError()
        elif not missing_allowed:
            raise RuntimeIndexError()
        elif any(tuple(index.get("key", ())) == spec.keys for index in indexes.values()):
            # Do not drop/rename an equivalent legacy index automatically.
            raise RuntimeIndexError()
    return indexes


def _prepare(collection, specs):
    if not collection.write_concern.acknowledged:
        raise RuntimeIndexError()
    indexes = _inspect(collection, specs, missing_allowed=True)
    for spec in specs:
        if spec.name not in indexes:
            options = {"unique": spec.unique, "sparse": spec.sparse}
            if spec.ttl is not None:
                options["expireAfterSeconds"] = spec.ttl
            collection.create_index(list(spec.keys), name=spec.name, collation={"locale": "simple"}, **options)
    _inspect(collection, specs)


def verify_application_indexes(collection) -> None:
    _inspect(collection, _APPLICATION)


def verify_candidate_indexes(database) -> None:
    _inspect(database.candidate_access, _CANDIDATE)
    _inspect(database.candidate_access_limits, _LIMITS)


def prepare_application_indexes(collection) -> None:
    """Operator-only preparation, also used by isolated synthetic fixtures."""
    _prepare(collection, _APPLICATION)


def prepare_candidate_indexes(database) -> None:
    """Operator-only preparation; never called by the candidate HTTP policy."""
    _inspect(database.candidate_access, _CANDIDATE, missing_allowed=True)
    _inspect(database.candidate_access_limits, _LIMITS, missing_allowed=True)
    _prepare(database.candidate_access, _CANDIDATE)
    _prepare(database.candidate_access_limits, _LIMITS)


def verify_audit_indexes(database) -> None:
    _inspect(database.audit_records, _AUDIT)


def verify_staff_session_indexes(database) -> None:
    _inspect(database.staff_sessions, _STAFF_SESSIONS)


def prepare_audit_indexes(database) -> None:
    _prepare(database.audit_records, _AUDIT)


def verify_runtime_indexes(database) -> None:
    verify_user_indexes(database.internal_users)
    verify_application_indexes(database.applications)
    verify_candidate_indexes(database)
    verify_staff_session_indexes(database)


def prepare_runtime_indexes(database) -> None:
    """Create only missing approved indexes; never repair conflicts or records."""
    if not database.write_concern.acknowledged:
        raise RuntimeIndexError()
    for collection, specs in (
        (database.applications, _APPLICATION),
        (database.candidate_access, _CANDIDATE),
        (database.candidate_access_limits, _LIMITS),
        (database.staff_sessions, _STAFF_SESSIONS),
    ):
        _inspect(collection, specs, missing_allowed=True)
    user_indexes = database.internal_users.index_information()
    if EMAIL_INDEX not in user_indexes and any(
        list(index.get("key", [])) == [("email", 1)] for index in user_indexes.values()
    ):
        raise RuntimeIndexError()
    prepare_user_indexes(database.internal_users)
    prepare_application_indexes(database.applications)
    prepare_candidate_indexes(database)
    _prepare(database.staff_sessions, _STAFF_SESSIONS)
    verify_runtime_indexes(database)
