from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from json import loads

import mongomock
import pytest
from bson import ObjectId
from jsonschema import ValidationError
from pymongo.errors import AutoReconnect

from tests.test_schema_validation import validate_payload


NOW = datetime(2026, 11, 19, tzinfo=UTC)
AI_AUDIT_KEY = '[1,"0123456789abcdef01234567","0123456789abcdef0123456789abcdef",2,"assessment",1,"completed"]'


@pytest.fixture
def ai_audit_record():
    return {
        "id": "4e04f04fb2b75f94015dcc57",
        "actor_type": "service",
        "service_name": "ai-pipeline",
        "action": "ai.assessment.generated",
        "entity_type": "application",
        "entity_id": "0123456789abcdef01234567",
        "occurred_at": NOW.isoformat(),
        "source": {"collection": "applications", "document_id": "0123456789abcdef01234567", "position": 0},
    }


def test_canonical_audit_schema_accepts_keyed_and_legacy_ai_records(ai_audit_record):
    validate_payload(ai_audit_record, "AuditRecord")
    validate_payload(ai_audit_record | {"source_event_key": AI_AUDIT_KEY}, "AuditRecord")
    management_record = ai_audit_record | {
        "actor_type": "management_command",
        "actor_id": "bootstrap_admin",
        "action": "user.bootstrapped",
        "entity_type": "internal_user",
        "source": {"collection": "internal_users", "document_id": "0123456789abcdef01234567", "position": 0},
    }
    del management_record["service_name"]
    validate_payload(management_record, "AuditRecord")
    del management_record["actor_id"]
    with pytest.raises(ValidationError):
        validate_payload(management_record, "AuditRecord")


@pytest.mark.parametrize("changes", [
    {"source_event_key": AI_AUDIT_KEY + "\n"},
    {"source_event_key": AI_AUDIT_KEY.replace("0123456789abcdef0123456789abcdef", "short-run-id")},
    {"source_event_key": AI_AUDIT_KEY.replace('"assessment",1,"completed"', '"worker",0,"failed"')},
    {"source_event_key": AI_AUDIT_KEY.replace(",2,", ",2147483648,")},
    {"source_event_key": AI_AUDIT_KEY.replace(",1,", ",2147483648,")},
    {"actor_type": "human_user", "actor_id": "0123456789abcdef01234567"},
    {"actor_type": "management_command", "actor_id": "bootstrap_admin"},
    {"service_name": "other-service"},
    {"entity_type": "requisition"},
    {"action": "ai.assessment.viewed"},
    {"action": "ai.assessment.started"},
])
def test_canonical_audit_schema_rejects_invalid_source_key_or_scope(ai_audit_record, changes):
    with pytest.raises(ValidationError):
        validate_payload(ai_audit_record | {"source_event_key": AI_AUDIT_KEY} | changes, "AuditRecord")



def test_audit_schema_requires_a_valid_run_id_only_for_human_reanalysis(ai_audit_record):
    human = {
        **ai_audit_record,
        "actor_type": "human_user",
        "actor_id": "0123456789abcdef01234567",
        "action": "ai.reanalysis.requested",
    }
    del human["service_name"]
    run_id = "a" * 32
    validate_payload({**human, "run_id": run_id}, "AuditRecord")
    for invalid in (
        human,
        {**human, "run_id": run_id.upper()},
        {**human, "run_id": run_id + "\n"},
        {**human, "run_id": run_id, "actor_type": "service", "service_name": "ai-pipeline"},
        {**human, "run_id": run_id, "entity_type": "job_requisition"},
        {**human, "run_id": run_id, "action": "application.viewed"},
    ):
        with pytest.raises(ValidationError):
            validate_payload(invalid, "AuditRecord")


def test_ai_source_key_attempt_bounds_match_openapi_and_runtime(ai_audit_record):
    from app.ai.audit import validate_ai_source_key

    max_key = AI_AUDIT_KEY.replace(",2,", ",2147483647,").replace(",1,", ",2147483647,")
    validate_payload(ai_audit_record | {"source_event_key": max_key}, "AuditRecord")
    assert validate_ai_source_key(
        max_key, ai_audit_record["entity_id"], ai_audit_record["action"],
    ) == max_key

    for overflow_key in (
        AI_AUDIT_KEY.replace(",2,", ",2147483648,"),
        AI_AUDIT_KEY.replace(",1,", ",2147483648,"),
    ):
        with pytest.raises(ValidationError):
            validate_payload(ai_audit_record | {"source_event_key": overflow_key}, "AuditRecord")
        with pytest.raises(ValueError):
            validate_ai_source_key(
                overflow_key, ai_audit_record["entity_id"], ai_audit_record["action"],
            )


def test_resume_audit_reference_preserves_distinct_long_and_opaque_s3_versions():
    from urllib.parse import unquote

    from app.ai.audit import ai_source_fields, build_ai_audit_event, resume_audit_reference
    from app.audit_materializer import materialize_batch

    application_id = ObjectId()
    key = f"resumes/{application_id}/{'a' * 32}.pdf"

    # Synthetic verified S3 versions >256 chars that still fit the 512-char reference budget
    # stay exact, reversible, and distinct rather than collapsing to the bare object key.
    v257, v258 = "v" + "a" * 256, "v" + "a" * 257
    ref257 = resume_audit_reference({"object_key": key, "object_version": v257})
    ref258 = resume_audit_reference({"object_key": key, "object_version": v258})
    assert ref257 != ref258
    assert ref257 != key and ref258 != key
    assert len(ref257) <= 512 and len(ref258) <= 512
    assert unquote(ref257.partition("#")[2], errors="strict") == v257
    assert unquote(ref258.partition("#")[2], errors="strict") == v258

    # Versions exceeding the 512-char direct budget (up to S3's 1024-byte limit) or carrying
    # opaque non-token characters use a bounded, collision-resistant digest with no raw leak.
    v443, v1024 = "v" + "b" * 442, "v" + "b" * 1023
    opaque = "opaque version private@example.invalid"
    ref443 = resume_audit_reference({"object_key": key, "object_version": v443})
    ref1024 = resume_audit_reference({"object_key": key, "object_version": v1024})
    ref_opaque = resume_audit_reference({"object_key": key, "object_version": opaque})
    assert len({ref257, ref258, ref443, ref1024, ref_opaque, key}) == 6
    assert all(len(ref) <= 512 for ref in (ref443, ref1024, ref_opaque))
    assert all(ref.startswith(f"{key}#sha256:") for ref in (ref443, ref1024, ref_opaque))
    assert "private@example.invalid" not in ref_opaque

    # Absent or invalid "null" versions still produce the bare object key.
    assert resume_audit_reference({"object_key": key}) == key
    assert resume_audit_reference({"object_key": key, "object_version": ""}) == key
    assert resume_audit_reference({"object_key": key, "object_version": "null"}) == key

    # All distinct version references survive canonical audit normalization and replay.
    db = mongomock.MongoClient().hiretrack
    run_id = "0123456789abcdef0123456789abcdef"
    refs = [ref257, ref258, ref443, ref1024, ref_opaque]
    events = [
        build_ai_audit_event(
            action="ai.text_extraction.completed",
            entity_id=str(application_id),
            input_reference=ref,
            occurred_at=NOW,
        ) | ai_source_fields(str(application_id), run_id, idx, "text_extraction", 1, "completed")
        for idx, ref in enumerate(refs, start=1)
    ]
    db.applications.insert_one({"_id": application_id, "_audit": events})
    first = materialize_batch(db, max_batch=20)
    second = materialize_batch(db, max_batch=20)
    assert first.inserted == len(refs) and not first.failures
    assert second.replayed == len(refs) and not second.failures
    stored_refs = [
        doc["input_reference"]
        for doc in db.audit_records.find({"entity_id": application_id}).sort("source.position", 1)
    ]
    assert stored_refs == refs

    # Malformed version fragments are rejected by canonical normalization.
    bad_app = ObjectId()
    bad_key = f"resumes/{bad_app}/{'b' * 32}.pdf"
    bad_refs = [
        f"{bad_key}#",
        f"{bad_key}#null",
        f"{bad_key}#v%2f1",
        f"{bad_key}#v1%20",
        f"{bad_key}#sha256:short",
        f"{bad_key}#sha256:{'A' * 64}",
    ]
    db.applications.insert_one({
        "_id": bad_app,
        "_audit": [
            {
                "actor_type": "service",
                "service_name": "ai-pipeline",
                "action": "ai.text_extraction.completed",
                "entity_type": "application",
                "entity_id": str(bad_app),
                "input_reference": bad_ref,
                "occurred_at": NOW,
            }
            for bad_ref in bad_refs
        ],
    })
    rejected = materialize_batch(db, max_batch=20)
    assert [failure.code for failure in rejected.failures] == ["invalid_intent"] * len(bad_refs)


def human_event(**changes):
    return {
        "actor_type": "human_user",
        "actor_id": str(ObjectId()),
        "action": "application.transitioned",
        "occurred_at": NOW,
        **changes,
    }



@pytest.mark.parametrize("change", [
    {"id": None},
    {"id": "0123456789abcdef01234567"},
    {"run_id": None},
    {"run_id": "a" * 31},
    {"run_id": "A" * 32},
    {"run_id": "a" * 32 + "\n"},
    {"entity_id": None},
    {"entity_id": "0123456789abcdef01234567"},
    {"actor_type": "service", "service_name": "ai-pipeline"},
])
def test_reanalysis_materializer_rejects_invalid_intent_without_stopping(change):
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    application_id = ObjectId()
    event = human_event(
        id=ObjectId(), action="ai.reanalysis.requested",
        entity_type="application", entity_id=str(application_id), run_id="a" * 32,
    )
    bad = {**event, **change}
    if change == {"id": None}:
        del bad["id"]
    if change == {"entity_id": None}:
        del bad["entity_id"]
    db.applications.insert_one({"_id": application_id, "_audit": [bad, event]})

    batch = materialize_batch(db, max_batch=10)

    assert [failure.code for failure in batch.failures] == ["invalid_intent"]
    assert (batch.inserted, batch.replayed) == (1, 0)
    assert db.audit_records.find_one()["_id"] == event["id"]


def test_reanalysis_materializer_discards_unrelated_fields_and_detects_run_id_conflict():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    application_id, event_id = ObjectId(), ObjectId()
    db.applications.insert_one({"_id": application_id, "_audit": [human_event(
        id=event_id, action="ai.reanalysis.requested", entity_type="application",
        entity_id=str(application_id), run_id="a" * 32,
        input_reference=str(ObjectId()), key_hash="fake-hash",
        idempotency_key="synthetic-key", candidate="synthetic-person", provider={"raw": "synthetic"},
    )]})

    assert materialize_batch(db, max_batch=10).inserted == 1
    original = db.audit_records.find_one({"_id": event_id})
    assert set(original) == {
        "_id", "actor_type", "actor_id", "action", "entity_type", "entity_id",
        "occurred_at", "source", "run_id",
    }
    assert original["run_id"] == "a" * 32
    db.applications.update_one({"_id": application_id}, {"$set": {"_audit.0.run_id": "b" * 32}})
    assert [f.code for f in materialize_batch(db, max_batch=10).failures] == ["inconsistent"]
    assert db.audit_records.find_one({"_id": event_id}) == original


def test_legacy_identical_events_remain_distinct_and_replay_preserves_source():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    event = human_event(reason="Private synthetic rationale")
    application_id = db.applications.insert_one({"_audit": [event, event]}).inserted_id
    before = db.applications.find_one({"_id": application_id})

    first = materialize_batch(db, max_batch=10)
    second = materialize_batch(db, max_batch=10)

    assert (first.inserted, second.replayed, first.next_cursor) == (2, 2, None)
    records = list(db.audit_records.find().sort("source.position", 1))
    assert len({record["_id"] for record in records}) == 2
    assert records[0]["entity_id"] == application_id
    assert records[0]["actor_id"] == event["actor_id"]
    assert [record["source"]["position"] for record in records] == [0, 1]
    assert all("Private synthetic rationale" not in str(record) for record in records)
    assert db.applications.find_one({"_id": application_id}) == before


def test_continues_valid_events_in_bounded_pages_and_reports_invalid_source():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    application_id = db.applications.insert_one({
        "_audit": [human_event(actor_id="private@example.invalid"), human_event()],
    }).inserted_id
    user_id = db.internal_users.insert_one({
        "_audit": [{
            "actor_type": "management_command",
            "actor_id": "bootstrap_admin",
            "action": "user.bootstrapped",
            "occurred_at": NOW,
        }],
    }).inserted_id

    page = materialize_batch(db, max_batch=2)
    last = materialize_batch(db, max_batch=2, after=page.next_cursor)

    assert page.inserted == 1 and len(page.failures) == 1
    assert page.failures[0].document_id == application_id
    assert "private@example.invalid" not in repr(page)
    assert last.inserted == 1 and last.next_cursor is None
    bootstrap = db.audit_records.find_one({"entity_id": user_id})
    assert bootstrap["actor_type"] == "management_command"
    assert bootstrap["actor_id"] == "bootstrap_admin"


def test_concurrent_consumers_keep_one_record_and_detect_different_payload():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    event_id = ObjectId()
    application_id = db.applications.insert_one({"_audit": [human_event(id=event_id)]}).inserted_id

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: materialize_batch(db, max_batch=10), range(4)))

    original = db.audit_records.find_one({"_id": event_id})
    assert db.audit_records.count_documents({}) == 1
    assert sum(result.inserted for result in results) == 1
    assert sum(result.replayed for result in results) == 3

    db.applications.update_one({"_id": application_id}, {"$set": {"_audit.0.actor_id": str(ObjectId())}})
    collision = materialize_batch(db, max_batch=10)
    assert [failure.code for failure in collision.failures] == ["inconsistent"]
    assert db.audit_records.find_one({"_id": event_id}) == original


def test_insert_acknowledgment_loss_is_recoverable(monkeypatch):
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    db.applications.insert_one({"_audit": [human_event()]})
    insert = db.audit_records.insert_one

    def committed_without_reply(record):
        insert(record)
        raise AutoReconnect("private synthetic server detail")

    with monkeypatch.context() as patch:
        patch.setattr(type(db.audit_records), "insert_one", lambda self, record: committed_without_reply(record))
        interrupted = materialize_batch(db, max_batch=10)
    replay = materialize_batch(db, max_batch=10)
    assert [failure.code for failure in interrupted.failures] == ["database_error"]
    assert "private synthetic server detail" not in repr(interrupted)
    assert replay.replayed == 1
    assert db.audit_records.count_documents({}) == 1


def test_malformed_owner_id_does_not_block_other_sources_or_leak_raw_id():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    db.applications.insert_one({"_id": "private@example.invalid", "_audit": [human_event()]})
    db.applications.insert_one({"_audit": [human_event()]})
    batch = materialize_batch(db, max_batch=10)
    assert batch.inserted == 1
    assert [failure.code for failure in batch.failures] == ["invalid_owner_id"]
    assert "private@example.invalid" not in repr(batch)


def test_replay_detects_noncanonical_bson_timestamp_and_position():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    db.applications.insert_one({"_audit": [human_event()]})
    materialize_batch(db, max_batch=10)
    db.audit_records.update_one({}, {"$set": {"occurred_at": NOW.isoformat(), "source.position": False}})
    batch = materialize_batch(db, max_batch=10)
    assert batch.replayed == 0
    assert [failure.code for failure in batch.failures] == ["inconsistent"]


def test_replacement_with_a_new_id_cannot_reuse_a_canonical_source_position():
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    application_id = db.applications.insert_one({"_audit": [human_event()]}).inserted_id
    materialize_batch(db, max_batch=10)
    db.applications.update_one(
        {"_id": application_id}, {"$set": {"_audit.0": human_event(id=ObjectId())}},
    )
    batch = materialize_batch(db, max_batch=10)
    assert [failure.code for failure in batch.failures] == ["inconsistent"]
    assert db.audit_records.count_documents({}) == 1


def test_one_admin_list_read_gets_distinct_canonical_ids_per_application():
    from app.applications import audit_admin_read
    from app.audit_materializer import materialize_batch

    db = mongomock.MongoClient().hiretrack
    ids = db.applications.insert_many([{}, {}]).inserted_ids
    audit_admin_read(db, {"_id": ObjectId(), "roles": ["administrator"]}, [{"_id": ident} for ident in ids])
    first = materialize_batch(db, max_batch=10)
    assert first.inserted == 2 and not first.failures
    assert len(db.audit_records.distinct("_id")) == 2
    assert len(db.audit_records.distinct("source.operation_id")) == 1


def test_audit_index_uses_reviewed_direction_and_refuses_conflicts():
    import pytest

    from app.runtime_indexes import RuntimeIndexError, prepare_audit_indexes, verify_audit_indexes

    db = mongomock.MongoClient().hiretrack
    with pytest.raises(RuntimeIndexError):
        verify_audit_indexes(db)
    prepare_audit_indexes(db)
    verify_audit_indexes(db)
    assert db.audit_records.index_information()["ix_audit_entity_time"]["key"] == [
        ("entity_id", 1), ("occurred_at", -1),
    ]

    conflict = mongomock.MongoClient().hiretrack
    conflict.audit_records.create_index(
        [("entity_id", 1), ("occurred_at", 1)], name="ix_audit_entity_time",
    )
    with pytest.raises(RuntimeIndexError):
        prepare_audit_indexes(conflict)
    assert conflict.audit_records.index_information()["ix_audit_entity_time"]["key"][-1] == (
        "occurred_at", 1,
    )


def test_audit_setup_is_explicit_and_does_not_require_other_collection_grants(monkeypatch):
    from app import prepare_runtime_indexes as cli
    from tests.application_support import synthetic_settings

    mongo = mongomock.MongoClient()
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    monkeypatch.setattr(cli, "MongoClient", lambda *args, **kwargs: mongo)
    db = mongo.hiretrack_applications_test
    assert cli.main(["--audit", "--check"]) == 4
    assert cli.main(["--audit", "--prepare"]) == 0
    assert cli.main(["--audit", "--check"]) == 0
    assert db.list_collection_names() == ["audit_records"]


def test_cli_reports_safe_partial_failure_and_exposes_continuation(monkeypatch, capsys):
    from app import audit_materializer as cli
    from tests.application_support import synthetic_settings

    mongo = mongomock.MongoClient()
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    monkeypatch.setattr(cli, "MongoClient", lambda *args, **kwargs: mongo)
    db = mongo.hiretrack_applications_test
    identifier = db.applications.insert_one({
        "_audit": [human_event(actor_id="private@example.invalid"), human_event(), human_event()],
    }).inserted_id
    assert cli.main(["--max-batch", "2"]) == 1
    first = capsys.readouterr().out
    assert "private@example.invalid" not in first
    batch = loads(first)
    assert batch["inserted"] == 1
    assert batch["failures"] == [{"source": f"applications:{identifier}:0", "code": "invalid_intent"}]
    assert cli.main(["--max-batch", "2", "--after", batch["next_cursor"]]) == 0
    assert loads(capsys.readouterr().out)["inserted"] == 1
    assert cli.main(["--max-batch", "2", "--after", "synthetic-private-cursor"]) == 2
    assert "synthetic-private-cursor" not in capsys.readouterr().err
