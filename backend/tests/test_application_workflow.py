"""State matrix, authorization, race, immutable feedback and privacy coverage."""

from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pytest
from bson import ObjectId
from pymongo.errors import OperationFailure

from tests.application_support import staff_headers
from tests.fixture_data import make_pipeline_transition_cases
from tests.test_schema_validation import validate_payload
from tests.workflow_support import workflow_environment

CARD = {
    "technical_score": 4,
    "communication_score": 5,
    "feedback": "Synthetic API feedback",
}


@pytest.mark.parametrize("case", make_pipeline_transition_cases())
def test_all_transition_pairs_are_enforced_and_atomic(monkeypatch, case):
    previous, target = case["current_state"], case["target_state"]
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        db.applications.update_one({"_id": app_id}, {"$set": {"state": previous}})
        response = client.post(
            f"/v1/applications/{app_id}/transitions",
            json={"target_state": target, "reason": "Synthetic internal reason"},
            headers=headers,
        )
        doc = db.applications.find_one()
        if case["allowed"]:
            assert response.status_code == 200
            validate_payload(response.json(), "Application")
            assert doc["state"] == target
            assert (
                len(doc["_audit"])
                == len(doc["_transitions"])
                == len(doc["_notification_events"])
                == 1
            )
            assert doc["_audit"][0]["actor_id"] == str(actor_id)
            assert "reason" not in doc["_audit"][0]
            assert doc["_transitions"][0]["reason"] == "Synthetic internal reason"
            assert doc["_notification_events"][0]["delivery_status"] == "pending"
            assert "Synthetic internal reason" not in response.text
        else:
            assert response.status_code == 422
            assert doc["state"] == previous
            assert "_audit" not in doc and "_notification_events" not in doc


@pytest.mark.parametrize("role", ["administrator", "interviewer", "service"])
def test_non_decision_roles_cannot_transition(monkeypatch, role):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db, role)
        assert (
            client.post(
                f"/v1/applications/{app_id}/transitions",
                json={"target_state": "Rejected"},
                headers=headers,
            ).status_code
            == 403
        )
        assert db.applications.find_one()["state"] == "Applied"


def test_manager_read_access_does_not_grant_write_access(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, manager_id = staff_headers(db, "hiring_manager")
        assert (
            client.get(f"/v1/applications/{app_id}", headers=headers).status_code == 200
        )
        path = f"/v1/applications/{app_id}/transitions"
        assert (
            client.post(
                path, json={"target_state": "Screened"}, headers=headers
            ).status_code
            == 404
        )
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"transition_manager_ids": [manager_id]}}
        )
        assert (
            client.post(
                path, json={"target_state": "Screened"}, headers=headers
            ).status_code
            == 200
        )


def test_transition_database_failure_has_no_partial_event(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)

        def unavailable(*args, **kwargs):
            raise OperationFailure("synthetic-private-driver-error")

        monkeypatch.setattr(db.applications, "find_one_and_update", unavailable)
        response = client.post(
            f"/v1/applications/{app_id}/transitions",
            json={"target_state": "Screened"},
            headers=headers,
        )
        assert response.status_code == 503 and "synthetic-private" not in response.text
        assert db.applications.find_one()["state"] == "Applied"
        assert "_notification_events" not in db.applications.find_one()


def test_concurrent_transition_creates_one_notification_and_retry_cannot_duplicate(
    monkeypatch,
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)

        def change(_):
            return client.post(
                f"/v1/applications/{app_id}/transitions",
                json={"target_state": "Screened"},
                headers=headers,
            ).status_code

        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(pool.map(change, range(8)))
        assert statuses.count(200) == 1 and set(statuses) <= {200, 409, 422}
        assert len(db.applications.find_one()["_notification_events"]) == 1
        assert len(db.applications.find_one()["_audit"]) == 1


@pytest.mark.parametrize(
    "path", ["assessment", "transitions", "scorecards", "notification-events"]
)
def test_missing_and_invalid_credentials_are_401(monkeypatch, path):
    with workflow_environment(monkeypatch) as (client, _, app_id):
        url = f"/v1/applications/{app_id}/{path}"
        for headers in ({}, {"Authorization": "Bearer synthetic-invalid-token"}):
            response = (
                client.post(
                    url,
                    json={"target_state": "Rejected"}
                    if path == "transitions"
                    else CARD,
                    headers=headers,
                )
                if path in {"transitions", "scorecards"}
                else client.get(url, headers=headers)
            )
            assert response.status_code == 401


@pytest.mark.parametrize(
    "overrides",
    [
        {"technical_score": 0},
        {"technical_score": 6},
        {"technical_score": True},
        {"communication_score": 4.5},
        {"feedback": " "},
        {"interviewer_id": "spoofed"},
        {"actor_type": "human_user"},
    ],
)
def test_scorecard_rejects_invalid_ratings_or_client_actor(monkeypatch, overrides):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db, "interviewer")
        db.applications.update_one(
            {"_id": app_id},
            {"$set": {"state": "Technical Interview", "interviewer_ids": [user_id]}},
        )
        response = client.post(
            f"/v1/applications/{app_id}/scorecards",
            json={**CARD, **overrides},
            headers=headers,
        )
        assert response.status_code == 422
        assert "_scorecards" not in db.applications.find_one()


def test_scorecard_is_assigned_only_immutable_and_does_not_move_pipeline(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        assigned, user_id = staff_headers(db, "interviewer")
        other, _ = staff_headers(db, "interviewer")
        db.applications.update_one(
            {"_id": app_id},
            {"$set": {"state": "Technical Interview", "interviewer_ids": [user_id]}},
        )
        path = f"/v1/applications/{app_id}/scorecards"
        assert client.post(path, json=CARD, headers=other).status_code == 403
        created = client.post(path, json=CARD, headers=assigned)
        assert created.status_code == 201
        validate_payload(created.json(), "Scorecard")
        assert (
            client.post(
                path, json={**CARD, "feedback": "Replacement"}, headers=assigned
            ).status_code
            == 409
        )
        doc = db.applications.find_one()
        assert (
            doc["state"] == "Technical Interview" and "_notification_events" not in doc
        )
        assert doc["_scorecards"][0]["feedback"] == CARD["feedback"]
        assert client.get(path, headers=other).status_code == 404
        recruiter, _ = staff_headers(db)
        assert len(client.get(path, headers=recruiter).json()["items"]) == 1


def test_scorecard_requires_technical_interview(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db, "interviewer")
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"interviewer_ids": [user_id]}}
        )
        assert (
            client.post(
                f"/v1/applications/{app_id}/scorecards", json=CARD, headers=headers
            ).status_code
            == 422
        )


def test_assessment_pending_and_corrupt_data_never_fabricates_a_rating(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        path = f"/v1/applications/{app_id}/assessment"
        first = client.get(path, headers=headers)
        assert (
            first.status_code == 200 and first.json()["processing_status"] == "pending"
        )
        assert "fit_rating" not in first.json()
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                    }
                }
            },
        )
        db.ai_assessments.insert_one(
            {
                "application_id": app_id,
                "run_id": "synthetic-run",
                "processing_status": "completed",
                "created_at": datetime.now(UTC),
                "profile": {"email": "synthetic-private@example.com"},
                "raw_ai_output": "synthetic-private-provider-output",
                "fit_rating": 100,
            }
        )
        response = client.get(path, headers=headers)
        assert response.json()["anomaly_code"] == "SCHEMA_MISMATCH"
        assert (
            "fit_rating" not in response.json()
            and "synthetic-private" not in response.text
        )
        events = db.applications.find_one()["_audit"]
        assert all(
            event["action"] == "ai.assessment.viewed"
            and event["actor_id"] == str(actor_id)
            for event in events
        )


def test_assessment_scope_and_score_are_server_computed(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                    }
                }
            },
        )
        db.ai_assessments.insert_one(
            {
                "application_id": app_id,
                "run_id": "synthetic-run",
                "processing_status": "completed",
                "created_at": datetime.now(UTC),
                "profile": {
                    "skills": ["Python"],
                    "experience": [],
                    "education": [],
                    "total_experience_years": 0,
                },
                "criteria": [
                    {
                        "criterion": "Python",
                        "type": "required",
                        "result": "met",
                        "evidence_refs": ["skills[0]"],
                    }
                ],
                "fit_rating": 3,
                "raw_ai_output": "synthetic-private-provider-output",
            }
        )
        path = f"/v1/applications/{app_id}/assessment"
        response = client.get(path, headers=headers)
        assert response.json()["fit_rating"] == 100
        validate_payload(response.json(), "Assessment")
        assert response.json()["advisory_only"] is True
        assert "synthetic-private" not in response.text
        other, _ = staff_headers(db, "interviewer")
        assert client.get(path, headers=other).status_code == 404
        assert (
            client.get(
                f"/v1/applications/{ObjectId()}/assessment", headers=headers
            ).status_code
            == 404
        )


def test_assessment_with_invalid_evidence_index_fails_closed(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                    }
                }
            },
        )
        db.ai_assessments.insert_one(
            {
                "application_id": app_id,
                "run_id": "synthetic-run",
                "processing_status": "completed",
                "created_at": datetime.now(UTC),
                "profile": {
                    "skills": ["Python"],
                    "experience": [],
                    "education": [],
                    "total_experience_years": 0,
                },
                "criteria": [
                    {
                        "criterion": "Python",
                        "type": "required",
                        "result": "met",
                        "evidence_refs": ["skills[9]"],
                    }
                ],
            }
        )
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.json()["anomaly_code"] == "SCHEMA_MISMATCH"
        assert "fit_rating" not in response.json()


def test_old_run_assessment_is_not_returned_as_current_result(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "current-synthetic-run",
                        "processing_status": "completed",
                    }
                }
            },
        )
        db.ai_assessments.insert_one(
            {
                "application_id": app_id,
                "run_id": "old-synthetic-run",
                "processing_status": "completed",
                "created_at": datetime.now(UTC),
                "fit_rating": 100,
            }
        )
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.json()["processing_status"] == "pending"
        assert response.json()["run_id"] == "current-synthetic-run"
        assert "fit_rating" not in response.json()
