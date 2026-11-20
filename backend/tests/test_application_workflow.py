"""State matrix, authorization, race, immutable feedback and privacy coverage."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta

import pytest
from bson import ObjectId
from pymongo.errors import OperationFailure

from tests.application_support import staff_headers
from tests.fixture_data import make_pipeline_transition_cases
from tests.test_schema_validation import validate_payload
from tests.workflow_support import (
    assign,
    draft,
    interview,
    operation,
    ratings,
    workflow_environment,
)

CARD = {"criteria": ratings()}


@pytest.mark.parametrize("case", make_pipeline_transition_cases())
def test_all_transition_pairs_are_enforced_and_atomic(monkeypatch, case):
    previous, target = case["current_state"], case["target_state"]
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        db.applications.update_one({"_id": app_id}, {"$set": {"state": previous}})
        response = client.post(
            f"/v1/applications/{app_id}/transitions",
            json=operation(
                expected_state=previous,
                target_state=target,
                reason="Synthetic internal reason",
            ),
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
                json=operation(expected_state="Applied", target_state="Rejected"),
                headers=headers,
            ).status_code
            == 403
        )
        assert db.applications.find_one()["state"] == "Applied"


def test_manager_read_access_does_not_grant_write_access(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, manager_id = staff_headers(db, "hiring_manager")
        detail = client.get(f"/v1/applications/{app_id}", headers=headers)
        assert detail.status_code == 200
        assert detail.json().get("can_transition") is False
        path = f"/v1/applications/{app_id}/transitions"
        assert (
            client.post(
                path,
                json=operation(expected_state="Applied", target_state="Screened"),
                headers=headers,
            ).status_code
            == 404
        )
        db.job_requisitions.update_one(
            {"_id": db.applications.find_one({"_id": app_id})["job_id"]},
            {"$set": {"responsible_manager_ids": [manager_id]}},
        )
        detail = client.get(f"/v1/applications/{app_id}", headers=headers)
        assert detail.json().get("can_transition") is True
        assert (
            client.post(
                path,
                json=operation(expected_state="Applied", target_state="Screened"),
                headers=headers,
            ).status_code
            == 200
        )


def test_revoked_dual_role_interviewer_loses_assignment_scoped_reads(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db, "recruiter")
        db.internal_users.update_one(
            {"_id": actor_id}, {"$set": {"roles": ["recruiter", "interviewer"]}}
        )
        detail = f"/v1/applications/{app_id}"
        paths = (detail, f"{detail}/scorecards")
        db.applications.update_one({"_id": app_id}, {"$set": {"interviewer_ids": [actor_id]}})
        for path in paths:
            assert client.get(path, params={"scope": "assigned"}, headers=headers).status_code == 200

        db.applications.update_one({"_id": app_id}, {"$set": {"interviewer_ids": []}})
        for path in paths:
            assert client.get(path, headers=headers).status_code == 200
            assert client.get(path, params={"scope": "assigned"}, headers=headers).status_code == 404


def test_transition_database_failure_has_no_partial_event(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)

        def unavailable(*args, **kwargs):
            raise OperationFailure("synthetic-private-driver-error")

        monkeypatch.setattr(db.applications, "find_one_and_update", unavailable)
        response = client.post(
            f"/v1/applications/{app_id}/transitions",
            json=operation(expected_state="Applied", target_state="Screened"),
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
                json=operation(expected_state="Applied", target_state="Screened"),
                headers=headers,
            ).status_code

        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(pool.map(change, range(8)))
        assert statuses.count(200) == 1 and set(statuses) <= {200, 409}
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
                    json=operation(expected_state="Applied", target_state="Rejected")
                    if path == "transitions"
                    else operation(**CARD),
                    headers=headers,
                )
                if path in {"transitions", "scorecards"}
                else client.get(url, headers=headers)
            )
            assert response.status_code == 401


@pytest.mark.parametrize(
    "overrides",
    [
        {"interviewer_id": "spoofed"},
        {"actor_type": "human_user"},
        {"technical_score": 4},
        {"feedback": "obsolete"},
    ],
)
def test_scorecard_rejects_client_actor_and_obsolete_payload(monkeypatch, overrides):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, user_id = staff_headers(db, "interviewer")
        db.applications.update_one(
            {"_id": app_id},
            {"$set": {"state": "Technical Interview", "interviewer_ids": [user_id]}},
        )
        response = client.post(
            f"/v1/applications/{app_id}/scorecards",
            json=operation(**CARD, **overrides),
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
        assert (
            client.post(path, json=operation(**CARD), headers=other).status_code == 403
        )
        created = client.post(path, json=operation(**CARD), headers=assigned)
        assert created.status_code == 201
        validate_payload(created.json(), "ScorecardMutationResult")
        response = client.post(
            path + f"/{created.json()['id']}/submit",
            json=operation(1),
            headers=assigned,
        )
        assert response.status_code == 200
        assert (
            client.patch(
                path + f"/{created.json()['id']}",
                json=operation(2, **CARD),
                headers=assigned,
            ).status_code
            == 409
        )
        doc = db.applications.find_one()
        assert (
            doc["state"] == "Technical Interview" and "_notification_events" not in doc
        )
        assert doc["_scorecards"][0]["criteria"] == ratings()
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
                f"/v1/applications/{app_id}/scorecards",
                json=operation(**CARD),
                headers=headers,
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
        assessment_id = db.ai_assessments.insert_one(
            {
                "application_id": app_id,
                "run_id": "synthetic-run",
                "processing_status": "completed",
                "created_at": datetime.now(UTC),
                "profile": {"email": "synthetic-private@example.com"},
                "raw_ai_output": "synthetic-private-provider-output",
                "fit_rating": 100,
            }
        ).inserted_id
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"resume.assessment_id": assessment_id}}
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
        assessment_id = db.ai_assessments.insert_one(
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
        ).inserted_id
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"resume.assessment_id": assessment_id}}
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
        assessment_id = db.ai_assessments.insert_one(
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
        ).inserted_id
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"resume.assessment_id": assessment_id}}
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


def assessment_record(app_id, *, run_id="synthetic-run"):
    """A synthetic, rateable document; insertion alone does not publish it."""
    return {
        "_id": ObjectId(),
        "application_id": app_id,
        "run_id": run_id,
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
    }


@pytest.mark.parametrize(
    "pointer_fields",
    [
        pytest.param({}, id="absent"),
        pytest.param({"assessment_id": None}, id="null"),
        pytest.param({"assessment_id": ""}, id="empty"),
        pytest.param({"assessment_id": "a" * 24}, id="string-id"),
        pytest.param({"assessment_id": {"$ne": None}}, id="query-operator"),
        pytest.param({"assessment_id": []}, id="list"),
        pytest.param({"assessment_id": 7}, id="integer"),
        pytest.param({"assessment_id": ObjectId()}, id="missing-target"),
    ],
)
def test_unpublished_assessments_are_unavailable_without_a_valid_pointer(
    monkeypatch, pointer_fields
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        db.ai_assessments.insert_one(assessment_record(app_id))
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                        **pointer_fields,
                    }
                }
            },
        )
        before = db.applications.find_one({"_id": app_id})
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        body = response.json()
        validate_payload(body, "Assessment")
        assert body["processing_status"] == "pending"
        assert body["advisory_only"] is True and body["uncertainty"]
        assert not {"profile", "criteria", "fit_rating", "rating_basis"} & body.keys()
        after = db.applications.find_one({"_id": app_id})
        for field in ("state", "resume", "_transitions", "_notification_events"):
            assert after.get(field) == before.get(field)
        assert after["_audit"][-1]["action"] == "ai.assessment.viewed"
        assert after["_audit"][-1]["actor_id"] == str(actor_id)


def test_only_the_published_assessment_is_visible_after_a_newer_orphan_insert(
    monkeypatch,
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        published = assessment_record(app_id)
        db.ai_assessments.insert_one(published)
        orphan = assessment_record(app_id)
        orphan["created_at"] += timedelta(days=1)
        orphan["criteria"][0]["result"] = "not_met"
        orphan["profile"]["skills"] = ["synthetic-unpublished"]
        db.ai_assessments.insert_one(orphan)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                        "assessment_id": published["_id"],
                    }
                }
            },
        )
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        body = response.json()
        validate_payload(body, "Assessment")
        assert body["fit_rating"] == 100
        assert body["profile"]["skills"] == ["Python"]
        assert "synthetic-unpublished" not in response.text


@pytest.mark.parametrize("mismatch", ["application", "run"])
def test_a_pointer_to_another_application_or_run_never_falls_back(
    monkeypatch, mismatch
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        foreign = assessment_record(app_id)
        if mismatch == "application":
            foreign["application_id"] = ObjectId()
        else:
            foreign["run_id"] = "another-synthetic-run"
        db.ai_assessments.insert_one(foreign)
        db.ai_assessments.insert_one(assessment_record(app_id))
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                        "assessment_id": foreign["_id"],
                    }
                }
            },
        )
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        assert response.json()["processing_status"] == "pending"
        assert not {"profile", "criteria", "fit_rating"} & response.json().keys()


@pytest.mark.parametrize("run_id", [None, "", "x" * 129, {"$ne": None}, []])
def test_a_published_pointer_requires_a_valid_active_run(monkeypatch, run_id):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        published = assessment_record(app_id)
        db.ai_assessments.insert_one(published)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": run_id,
                        "processing_status": "completed",
                        "assessment_id": published["_id"],
                    }
                }
            },
        )
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        validate_payload(response.json(), "Assessment")
        assert response.json()["run_id"] == "not-started"
        assert "fit_rating" not in response.json()
        assert "profile" not in response.json()


@pytest.mark.parametrize(
    ("role", "assigned", "expected_status"),
    [
        ("hiring_manager", False, 200),
        ("administrator", False, 200),
        ("interviewer", True, 200),
        ("interviewer", False, 404),
        ("service", False, 403),
    ],
)
def test_published_assessments_preserve_role_and_scope_checks(
    monkeypatch, role, assigned, expected_status
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db, role)
        published = assessment_record(app_id)
        db.ai_assessments.insert_one(published)
        db.applications.update_one(
            {"_id": app_id},
            {
                "$set": {
                    "resume": {
                        "run_id": "synthetic-run",
                        "processing_status": "completed",
                        "assessment_id": published["_id"],
                    },
                    "interviewer_ids": [actor_id] if assigned else [],
                }
            },
        )
        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == expected_status
        if expected_status == 200:
            assert response.json()["fit_rating"] == 100
            assert response.json()["advisory_only"] is True
        else:
            assert (
                "profile" not in response.json() and "fit_rating" not in response.json()
            )
            assert "_audit" not in db.applications.find_one({"_id": app_id})


def test_transition_replay_restores_recorded_result_without_duplicate_effects(
    monkeypatch,
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        path = f"/v1/applications/{app_id}/transitions"
        first = operation(expected_state="Applied", target_state="Screened")
        response = client.post(path, headers=headers, json=first)
        assert response.status_code == 200, response.text
        assert response.json()["workflow_revision"] == 1
        second = operation(
            1, expected_state="Screened", target_state="Technical Interview"
        )
        assert client.post(path, headers=headers, json=second).status_code == 200
        replay = client.post(path, headers=headers, json=first)
        assert replay.status_code == 200
        assert replay.json()["state"] == "Screened"
        assert replay.json()["workflow_revision"] == 1
        saved = db.applications.find_one({"_id": app_id})
        assert saved["state"] == "Technical Interview"
        assert len(saved["_audit"]) == len(saved["_notification_events"]) == 2


def test_operation_id_cannot_be_reused_for_different_content_or_actor(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        other, _ = staff_headers(db)
        body = operation(expected_state="Applied", target_state="Screened")
        path = f"/v1/applications/{app_id}/transitions"
        assert client.post(path, headers=headers, json=body).status_code == 200
        assert client.post(path, headers=other, json=body).status_code == 409
        assert (
            client.post(
                path, headers=headers, json={**body, "target_state": "Rejected"}
            ).status_code
            == 409
        )


def test_stale_transition_and_parallel_replay_are_distinct(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db)
        path = f"/v1/applications/{app_id}/transitions"
        body = operation(expected_state="Applied", target_state="Screened")
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(
                pool.map(
                    lambda _: client.post(path, headers=headers, json=body), range(8)
                )
            )
        assert [r.status_code for r in results] == [200] * 8
        assert (
            len(db.applications.find_one({"_id": app_id})["_notification_events"]) == 1
        )
        stale = operation(expected_state="Applied", target_state="Rejected")
        assert client.post(path, headers=headers, json=stale).status_code == 409


def test_job_responsibility_controls_manager_and_revoked_replay(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, _ = staff_headers(db)
        manager, manager_id = staff_headers(db, "hiring_manager")
        doc = db.applications.find_one({"_id": app_id})
        path = f"/v1/applications/{app_id}/transitions"
        body = operation(expected_state="Applied", target_state="Screened")
        db.applications.update_one(
            {"_id": app_id}, {"$set": {"transition_manager_ids": [manager_id]}}
        )
        assert client.post(path, headers=manager, json=body).status_code == 404
        job_path = f"/v1/requisitions/{doc['job_id']}/responsible-managers"
        assigned = client.put(
            job_path, headers=recruiter, json=operation(manager_ids=[str(manager_id)])
        )
        assert assigned.status_code == 200, assigned.text
        assert client.post(path, headers=manager, json=body).status_code == 200
        revoked = client.put(
            job_path, headers=recruiter, json=operation(1, manager_ids=[])
        )
        assert revoked.status_code == 200
        assert client.post(path, headers=manager, json=body).status_code == 404


@pytest.mark.parametrize(
    "role", ["administrator", "hiring_manager", "interviewer", "service"]
)
def test_only_recruiter_manages_assignments(monkeypatch, role):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, _ = staff_headers(db, role)
        interview(db, app_id)
        path = f"/v1/applications/{app_id}/interviewers"
        assert (
            client.put(
                path, headers=headers, json=operation(interviewer_ids=[])
            ).status_code
            == 403
        )
        job_id = db.applications.find_one({"_id": app_id})["job_id"]
        assert (
            client.put(
                f"/v1/requisitions/{job_id}/responsible-managers",
                headers=headers,
                json=operation(manager_ids=[]),
            ).status_code
            == 403
        )


def test_draft_submit_reopen_preserves_history_and_never_moves_pipeline(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, interviewer, _, created = draft(client, db, app_id)
        path = f"/v1/applications/{app_id}/scorecards/{created['id']}"
        submitted = client.post(
            path + "/submit", headers=interviewer, json=operation(2)
        )
        assert submitted.status_code == 200, submitted.text
        assert submitted.json()["status"] == "submitted"
        assert (
            client.patch(
                path, headers=interviewer, json=operation(3, criteria=ratings())
            ).status_code
            == 409
        )
        reopened = client.post(path + "/reopen", headers=recruiter, json=operation(3))
        assert reopened.status_code == 201, reopened.text
        revised = reopened.json()
        assert (
            revised["version"] == 2 and revised["previous_version_id"] == created["id"]
        )
        revised_criteria = ratings()
        revised_criteria["technical_knowledge"]["rating"] = 2
        new_path = f"/v1/applications/{app_id}/scorecards/{revised['id']}"
        assert (
            client.patch(
                new_path,
                headers=interviewer,
                json=operation(4, criteria=revised_criteria),
            ).status_code
            == 200
        )
        own = client.get(
            f"/v1/applications/{app_id}/scorecards", headers=interviewer
        ).json()
        assert own["workflow_revision"] == 5
        by_id = {item["id"]: item for item in own["items"]}
        assert by_id[created["id"]]["criteria"]["technical_knowledge"]["rating"] == 4
        assert by_id[revised["id"]]["criteria"]["technical_knowledge"]["rating"] == 2
        assert by_id[created["id"]]["superseded"] is True
        assert by_id[revised["id"]]["superseded"] is False
        reviewed = client.get(
            f"/v1/applications/{app_id}/scorecards", headers=recruiter
        ).json()
        assert [item["id"] for item in reviewed["items"]] == [created["id"]]
        assert reviewed["items"][0]["superseded"] is True
        validate_payload(reviewed, "ScorecardList")
        saved = db.applications.find_one({"_id": app_id})
        assert saved["state"] == "Technical Interview" and not saved.get(
            "_notification_events"
        )


def test_incomplete_draft_can_be_saved_but_not_submitted(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        _, interviewer, _, card = draft(client, db, app_id, criteria={})
        path = f"/v1/applications/{app_id}/scorecards/{card['id']}"
        assert (
            client.post(
                path + "/submit", headers=interviewer, json=operation(2)
            ).status_code
            == 422
        )
        response = client.patch(
            path, headers=interviewer, json=operation(2, criteria=ratings())
        )
        assert response.status_code == 200
        assert (
            client.post(
                path + "/submit", headers=interviewer, json=operation(3)
            ).status_code
            == 200
        )


@pytest.mark.parametrize("bad", [True, 0, 6, 2.5, "4"])
def test_four_criterion_ratings_are_strict_integers(monkeypatch, bad):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        _, interviewer, _ = assign(client, db, app_id)
        criteria = ratings()
        criteria["problem_solving"]["rating"] = bad
        response = client.post(
            f"/v1/applications/{app_id}/scorecards",
            headers=interviewer,
            json=operation(1, criteria=criteria),
        )
        assert response.status_code == 422


def test_revoked_assignment_denies_reads_mutations_and_replay(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, interviewer, _, card = draft(client, db, app_id)
        root = f"/v1/applications/{app_id}"
        save = operation(2, criteria=ratings())
        assert (
            client.patch(
                root + f"/scorecards/{card['id']}", headers=interviewer, json=save
            ).status_code
            == 200
        )
        assert (
            client.put(
                root + "/interviewers",
                headers=recruiter,
                json=operation(3, interviewer_ids=[]),
            ).status_code
            == 200
        )
        assert client.get(root + "/scorecards", headers=interviewer).status_code == 404
        assert (
            client.patch(
                root + f"/scorecards/{card['id']}", headers=interviewer, json=save
            ).status_code
            == 403
        )
        assert (
            client.post(
                root + f"/scorecards/{card['id']}/submit",
                headers=interviewer,
                json=operation(4),
            ).status_code
            == 403
        )


def test_concurrent_submit_and_reopen_cannot_duplicate_versions(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, interviewer, _, card = draft(client, db, app_id)
        path = f"/v1/applications/{app_id}/scorecards/{card['id']}"
        submitted = operation(2)
        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = list(
                pool.map(
                    lambda _: client.post(
                        path + "/submit", headers=interviewer, json=submitted
                    ),
                    range(4),
                )
            )
        assert [r.status_code for r in responses] == [200] * 4
        with ThreadPoolExecutor(max_workers=4) as pool:
            statuses = list(
                pool.map(
                    lambda _: (
                        client.post(
                            path + "/reopen", headers=recruiter, json=operation(3)
                        ).status_code
                    ),
                    range(4),
                )
            )
        assert statuses.count(201) == 1 and set(statuses) == {201, 409}
        assert len(db.applications.find_one({"_id": app_id})["_scorecards"]) == 2


def test_legacy_records_are_preserved_read_only_without_fabricated_criteria(
    monkeypatch,
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, _ = staff_headers(db)
        _, interviewer_id = staff_headers(db, "interviewer")
        from app.applications import utcnow

        legacy = {
            "id": ObjectId(),
            "interviewer_id": interviewer_id,
            "technical_score": 4,
            "communication_score": 3,
            "feedback": "Synthetic legacy feedback",
            "created_at": utcnow().replace(microsecond=0),
        }
        db.applications.update_one(
            {"_id": app_id}, {"$push": {"_scorecards": deepcopy(legacy)}}
        )
        response = client.get(
            f"/v1/applications/{app_id}/scorecards", headers=recruiter
        )
        assert response.status_code == 200
        item = response.json()["items"][0]
        assert item["format"] == "legacy" and item["read_only"] is True
        assert "criteria" not in item
        assert db.applications.find_one({"_id": app_id})["_scorecards"] == [legacy]


def test_recruiter_can_reopen_legacy_as_blank_draft_without_converting_ratings(
    monkeypatch,
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, interviewer, interviewer_id = assign(client, db, app_id)
        from app.applications import utcnow

        legacy = {
            "id": ObjectId(),
            "interviewer_id": interviewer_id,
            "technical_score": 4,
            "communication_score": 3,
            "feedback": "Synthetic legacy feedback",
            "created_at": utcnow(),
        }
        db.applications.update_one({"_id": app_id}, {"$push": {"_scorecards": legacy}})
        path = f"/v1/applications/{app_id}/scorecards"
        response = client.post(
            path + f"/{legacy['id']}/reopen", headers=recruiter, json=operation(1)
        )
        assert response.status_code == 201
        assert response.json()["version"] == 1
        items = client.get(path, headers=interviewer).json()["items"]
        assert items[0]["format"] == "legacy" and items[1]["criteria"] == {}


def test_recruiter_can_reload_assignment_revision_without_public_job_disclosure(
    monkeypatch,
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, interviewer, interviewer_id = assign(client, db, app_id)
        response = client.get(
            f"/v1/applications/{app_id}/interviewers", headers=recruiter
        )
        assert response.status_code == 200
        assert response.json()["interviewer_ids"] == [str(interviewer_id)]
        assert response.json()["workflow_revision"] == 1
        assert (
            client.get(
                f"/v1/applications/{app_id}/interviewers", headers=interviewer
            ).status_code
            == 403
        )


@pytest.mark.parametrize("role", ["interviewer", "hiring_manager"])
def test_role_change_is_rechecked_before_operation_replay(monkeypatch, role):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        headers, actor_id = staff_headers(db)
        path = f"/v1/applications/{app_id}/transitions"
        body = operation(expected_state="Applied", target_state="Screened")
        assert client.post(path, headers=headers, json=body).status_code == 200
        db.internal_users.update_one({"_id": actor_id}, {"$set": {"roles": [role]}})
        assert client.post(path, headers=headers, json=body).status_code == (
            403 if role == "interviewer" else 404
        )


@pytest.mark.parametrize("invalid", ["unknown", "inactive", "wrong_role", "duplicate"])
def test_assignment_validates_current_member_roles_without_partial_writes(
    monkeypatch, invalid
):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        interview(db, app_id)
        recruiter, _ = staff_headers(db)
        _, member_id = staff_headers(db, "interviewer")
        if invalid == "unknown":
            member_id = ObjectId()
        if invalid == "inactive":
            db.internal_users.update_one(
                {"_id": member_id}, {"$set": {"active": False}}
            )
        if invalid == "wrong_role":
            db.internal_users.update_one(
                {"_id": member_id}, {"$set": {"roles": ["hiring_manager"]}}
            )
        ids = [str(member_id)] * (2 if invalid == "duplicate" else 1)
        response = client.put(
            f"/v1/applications/{app_id}/interviewers",
            headers=recruiter,
            json=operation(interviewer_ids=ids),
        )
        assert response.status_code == 422
        saved = db.applications.find_one({"_id": app_id})
        assert not saved.get("interviewer_ids") and not saved.get("_audit")


def test_journal_and_audit_exclude_scorecard_content_and_reason(monkeypatch):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        _, interviewer, _, created = draft(client, db, app_id)
        assert (
            client.post(
                f"/v1/applications/{app_id}/scorecards/{created['id']}/submit",
                headers=interviewer,
                json=operation(2),
            ).status_code
            == 200
        )
        doc = db.applications.find_one({"_id": app_id})
        assert doc["_audit"][-1]["action"] == "scorecard.submitted"
        assert "Synthetic technical evidence" not in str(doc["_audit"])
        assert "Synthetic technical evidence" not in str(doc["_workflow_operations"])


@pytest.mark.parametrize("change", ["revoked", "stage", "superseded"])
def test_reopen_capability_tracks_current_authorized_state(monkeypatch, change):
    with workflow_environment(monkeypatch) as (client, db, app_id):
        recruiter, interviewer, _, created = draft(client, db, app_id)
        path = f"/v1/applications/{app_id}/scorecards"
        assert client.post(path + f"/{created['id']}/submit", headers=interviewer, json=operation(2)).status_code == 200
        before = client.get(path, headers=recruiter).json()
        assert before["items"][0]["can_reopen"] is True
        if change == "revoked":
            db.applications.update_one({"_id": app_id}, {"$set": {"interviewer_ids": []}})
        elif change == "stage":
            db.applications.update_one({"_id": app_id}, {"$set": {"state": "Offer"}})
        else:
            assert client.post(path + f"/{created['id']}/reopen", headers=recruiter, json=operation(3)).status_code == 201
        after = client.get(path, headers=recruiter).json()
        assert len(after["items"]) == 1
        assert after["items"][0]["can_reopen"] is False
        assert after["items"][0]["criteria"] == ratings()
        own = client.get(path, headers=interviewer, params={"scope": "assigned"})
        if own.status_code == 200:
            assert all(card["can_reopen"] is False for card in own.json()["items"])
