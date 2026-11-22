"""Synthetic HTTP coverage for canonical audit privacy and job-scoped access."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from bson import ObjectId
from bson.errors import InvalidBSON
from pymongo.errors import OperationFailure

from app.ai.audit import ai_source_fields, build_ai_audit_event
from app.audit_materializer import materialize_batch
from tests.application_support import staff_headers
from tests.test_schema_validation import validate_payload
from tests.workflow_support import workflow_environment

NOW = datetime(2026, 11, 22, 10, tzinfo=UTC)


def add_event(db, app_id, actor_id, *, event_id=None, when=NOW):
    event_id = event_id or ObjectId()
    db.applications.update_one({"_id": app_id}, {"$push": {"_audit": {
        "id": event_id, "actor_type": "human_user", "actor_id": str(actor_id),
        "action": "application.transitioned", "occurred_at": when,
    }}})
    assert not materialize_batch(db, max_batch=100).failures
    return event_id


def test_audit_read_authenticates_before_resolving_the_application(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        for identifier in (str(app_id), str(ObjectId()), "invalid"):
            path = f"/v1/applications/{identifier}/audit-records"
            response = client.get(path)
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
            assert client.get(path, headers={"Authorization": "Bearer invalid"}).status_code == 401
        headers, user_id = staff_headers(db)
        db.internal_users.update_one({"_id": user_id}, {"$set": {"active": False}})
        assert client.get(f"/v1/applications/{app_id}/audit-records", headers=headers).status_code == 401


@pytest.mark.parametrize("role", ["interviewer", "candidate", "service"])
def test_audit_read_rejects_non_audit_roles_even_when_assigned(monkeypatch, role):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db, role)
        db.applications.update_one({"_id": app_id}, {"$set": {"interviewer_ids": [user_id]}})
        assert client.get(f"/v1/applications/{app_id}/audit-records", headers=headers).status_code == 403


def test_audit_read_rejects_service_actor_with_recruiter_role(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db)
        db.internal_users.update_one({"_id": user_id}, {"$set": {"actor_type": "service"}})
        assert client.get(f"/v1/applications/{app_id}/audit-records", headers=headers).status_code == 403


@pytest.mark.parametrize("roles", [
    ["service", "recruiter"], {"recruiter": True}, "recruiter", ["recruiter", {}],
])
def test_audit_read_rejects_invalid_stored_role_shapes(monkeypatch, roles):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db)
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": roles}})
        response = client.get(f"/v1/applications/{app_id}/audit-records", headers=headers)
        assert response.status_code == 403


@pytest.mark.parametrize("roles", [
    ["recruiter", "hiring_manager"], ["administrator", "interviewer"],
])
def test_audit_read_preserves_valid_combined_staff_roles(monkeypatch, roles):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db)
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": roles}})
        response = client.get(f"/v1/applications/{app_id}/audit-records", headers=headers)
        assert response.status_code == 200 and response.json() == []


def test_audit_read_requires_current_job_responsibility_for_managers(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, manager_id = staff_headers(db, "hiring_manager")
        job_id = db.applications.find_one({"_id": app_id})["job_id"]
        path = f"/v1/applications/{app_id}/audit-records"
        assert client.get(path, headers=headers).status_code == 404
        db.job_requisitions.update_one({"_id": job_id}, {"$set": {"responsible_manager_ids": [manager_id]}})
        response = client.get(path, headers=headers)
        assert response.status_code == 200 and response.json() == []
        db.job_requisitions.update_one({"_id": job_id}, {"$set": {"responsible_manager_ids": []}})
        assert client.get(path, headers=headers).status_code == 404


@pytest.mark.parametrize("role", ["recruiter", "administrator"])
def test_audit_read_is_canonical_only_and_keeps_admin_read_auditing(monkeypatch, role):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db, role)
        db.applications.update_one({"_id": app_id}, {"$set": {"_audit": [{
            "id": ObjectId(), "actor_type": "human_user", "actor_id": str(actor_id),
            "action": "application.transitioned", "occurred_at": NOW,
        }]}})
        response = client.get(f"/v1/applications/{app_id}/audit-records", headers=headers)
        assert response.status_code == 200 and response.json() == []
        assert db.audit_records.count_documents({}) == 0
        events = db.applications.find_one({"_id": app_id})["_audit"]
        assert len(events) == (2 if role == "administrator" else 1)
        if role == "administrator":
            assert events[-1]["action"] == "application.viewed"
            assert events[-1]["actor_id"] == str(actor_id)


def test_audit_read_returns_only_this_application_in_stable_newest_first_order(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        early = ObjectId("000000000000000000000001")
        low, high = ObjectId("000000000000000000000002"), ObjectId("000000000000000000000003")
        add_event(db, app_id, actor_id, event_id=early, when=NOW - timedelta(seconds=1))
        add_event(db, app_id, actor_id, event_id=low)
        add_event(db, app_id, actor_id, event_id=high)
        other_id = db.applications.insert_one({"job_id": ObjectId(), "state": "Applied"}).inserted_id
        add_event(db, other_id, actor_id)
        db.audit_records.update_many({}, {"$set": {
            "raw_prompt": "synthetic-private-content@example.invalid",
            "password_hash": "synthetic-private-password", "candidate": {"name": "Synthetic private name"},
        }})
        response = client.get(f"/v1/applications/{app_id}/audit-records", headers=headers)
        assert response.status_code == 200
        assert [item["id"] for item in response.json()] == [str(high), str(low), str(early)]
        for item in response.json():
            validate_payload(item, "AuditRecord")
            assert item["entity_id"] == str(app_id)
            assert item["source"]["document_id"] == str(app_id)
        assert "synthetic-private" not in response.text and "Synthetic private" not in response.text
        assert "raw_prompt" not in response.text and "password_hash" not in response.text


def test_audit_read_preserves_valid_ai_provenance_without_raw_fields(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        event = build_ai_audit_event(
            action="ai.assessment.generated", entity_id=str(app_id),
            model_version="synthetic-model-v1", prompt_version="synthetic-prompt-v1",
            schema_version="v1", input_reference=f"resumes/{app_id}/{'a' * 32}.pdf#version-1",
            output_reference=str(ObjectId()), masked_counts={"email": 2}, occurred_at=NOW,
        )
        event.update(ai_source_fields(str(app_id), "a" * 32, 1, "assessment", 1, "completed"))
        db.applications.update_one({"_id": app_id}, {"$push": {"_audit": event}})
        assert materialize_batch(db, max_batch=100).inserted == 1
        db.audit_records.update_one({}, {"$set": {"raw_provider_response": "synthetic-secret-response"}})
        response = client.get(f"/v1/applications/{app_id}/audit-records", headers=headers)
        assert response.status_code == 200
        item = response.json()[0]
        validate_payload(item, "AuditRecord")
        assert item["service_name"] == "ai-pipeline"
        assert item["source_event_key"] == event["source_event_key"]
        assert item["model_version"] == "synthetic-model-v1"
        assert item["input_reference"].endswith("#version-1")
        assert item["masked_counts"] == {"email": 2}
        assert "synthetic-secret-response" not in response.text


@pytest.mark.parametrize("identifier", ["invalid", "000000000000000000000000"])
def test_audit_read_missing_or_invalid_application_is_404(monkeypatch, identifier):
    with workflow_environment(monkeypatch) as (client, db, _):
        headers, _ = staff_headers(db)
        assert client.get(f"/v1/applications/{identifier}/audit-records", headers=headers).status_code == 404


@pytest.mark.parametrize("failure", [
    "permission", "invalid_bson", "invalid_actor", "invalid_source", "invalid_time", "iso_string", "offset_overflow",
])
def test_audit_read_unavailable_or_malformed_canonical_data_is_sanitized(monkeypatch, failure):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        record_id = add_event(db, app_id, actor_id)
        if failure == "permission":
            def unavailable(*args, **kwargs):
                raise OperationFailure("synthetic-private-db-uri", code=13)
            monkeypatch.setattr(db.audit_records, "find", unavailable)
        elif failure == "invalid_bson":
            record = db.audit_records.find_one({"_id": record_id})
            def undecodable():
                yield record
                raise InvalidBSON("synthetic-private-bson-date")
            monkeypatch.setattr(db.audit_records, "find", lambda *args, **kwargs: SimpleNamespace(
                sort=lambda *args: undecodable(),
            ))
        else:
            change = {
                "invalid_actor": {"actor_id": "synthetic-private@example.invalid"},
                "invalid_source": {"source.collection": "internal_users"},
                "invalid_time": {"occurred_at": "synthetic-private-time"},
                "iso_string": {"occurred_at": "2026-11-22T11:00:00+00:00"},
                "offset_overflow": {"occurred_at": "0001-01-01T00:00:00+01:00"},
            }[failure]
            db.audit_records.update_one({"_id": record_id}, {"$set": change})
        response = client.get(f"/v1/applications/{app_id}/audit-records", headers=headers)
        assert response.status_code == 503
        assert "synthetic-private" not in response.text
