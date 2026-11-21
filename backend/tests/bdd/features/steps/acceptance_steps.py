"""DEL-09-02: synthetic HTTP acceptance steps; no live service claims."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from behave import given, then, when
from bson import ObjectId

from tests.application_support import staff_headers
from tests.bdd_support import bdd_settings
from tests.candidate_access_support import SyntheticSesClient
from tests.workflow_support import operation, ratings, workflow_environment


PRIVATE_TRANSITION_REASON = "Synthetic private rationale"
PRIVATE_AI_DETAILS = {
    "raw_prompt": "Synthetic confidential prompt",
    "raw_ai_output": "Synthetic confidential provider output",
    "internal_rationale": "Synthetic confidential scoring rationale",
}


def workflow(context, state="Applied", *, settings=None):
    patcher = pytest.MonkeyPatch()
    context.add_cleanup(patcher.undo)
    manager = workflow_environment(patcher, settings=settings or bdd_settings())
    context.client, context.db, context.application_id = manager.__enter__()
    context.add_cleanup(manager.__exit__, None, None, None)
    context.acceptance_workflow = True
    context.headers, context.actor_id = staff_headers(context.db)
    context.db.applications.update_one(
        {"_id": context.application_id}, {"$set": {"state": state}}
    )


def path(context, suffix):
    return f"/v1/applications/{context.application_id}/{suffix}"


def transition(context, *, target="Screened", headers=None):
    before = context.db.applications.find_one({"_id": context.application_id})
    context.response = context.client.post(
        path(context, "transitions"),
        headers=context.headers if headers is None else headers,
        json=operation(
            expected_state=before["state"],
            target_state=target,
            reason=PRIVATE_TRANSITION_REASON,
        ),
    )


@given("an application exists in Applied state")
def applied(context):
    workflow(context)


@given("an application exists in Technical Interview state")
def technical_interview(context):
    workflow(context, "Technical Interview")


@when("the recruiter moves the application to Screened")
@when("an authorized recruiter moves it to Screened")
def screen(context):
    transition(context)


@when("an authorized user requests an invalid state transition")
def invalid_transition(context):
    transition(context, target="Offer")


@when("an AI service attempts to move the application to Rejected")
@when("the AI service attempts to reject an application")
def service_transition(context):
    headers, actor_id = staff_headers(context.db)
    context.db.internal_users.update_one(
        {"_id": actor_id}, {"$set": {"actor_type": "service"}}
    )
    transition(context, target="Rejected", headers=headers)


@when("an unauthorized user attempts to move it to Offer")
@when("an unauthorized user attempts to change the application status")
def unauthorized_transition(context):
    headers, _ = staff_headers(context.db, "interviewer")
    transition(context, target="Offer", headers=headers)


@then("the transition should succeed")
def transitioned(context):
    assert context.response.status_code == 200
    assert context.response.json()["state"] == "Screened"
    assert context.db.applications.find_one()["state"] == "Screened"


@then("the audit record should contain the actor and timestamp")
def transition_audit(context):
    event = context.db.applications.find_one()["_audit"][-1]
    assert event["action"] == "application.transitioned"
    assert event["actor_id"] == str(context.actor_id)
    assert event["actor_type"] == "human_user"
    assert isinstance(event["occurred_at"], datetime)


@then("the action should be denied with HTTP 403")
def denied_service(context):
    assert context.response.status_code == 403
    doc = context.db.applications.find_one()
    assert doc["state"] == "Applied"
    assert not doc.get("_transitions") and not doc.get("_notification_events")


@then("a notification event should be created")
@then("a candidate notification should be created")
def notification_created(context):
    assert context.response.status_code == 200
    context.notification_response = context.client.get(
        path(context, "notification-events"), headers=context.headers
    )
    assert context.notification_response.status_code == 200
    events = context.notification_response.json()
    assert len(events) == 1
    context.notification = events[0]
    assert context.notification["delivery_status"] == "pending"


@then("the notification should reference the updated application status")
def notification_state(context):
    assert context.notification["transition"] == "Screened"
    assert context.notification["application_id"] == str(context.application_id)


@then("the notification should not expose confidential AI details")
@then("the notification event projection should contain only candidate-safe metadata")
def notification_privacy(context):
    assert set(context.notification) == {
        "id",
        "application_id",
        "transition",
        "delivery_status",
        "created_at",
    }
    assert "Synthetic private" not in context.notification_response.text


@then("the stored notification event should exclude the private transition reason")
def stored_notification_privacy(context):
    document = context.db.applications.find_one({"_id": context.application_id})
    (decision,) = document["_transitions"]
    (event,) = document["_notification_events"]
    assert decision["reason"] == PRIVATE_TRANSITION_REASON
    assert "reason" not in event
    assert PRIVATE_TRANSITION_REASON not in repr(event)


@then("no candidate notification should be created")
def no_notification(context):
    doc = context.db.applications.find_one()
    assert doc["state"] == "Applied"
    assert not doc.get("_notification_events")
    assert not doc.get("_transitions")


@given("an authorized human transition has occurred")
def ready_notification(context):
    workflow(context)
    transition(context)
    assert context.response.status_code == 200
    context.db.applications.update_one(
        {"_id": context.application_id},
        {
            "$set": {
                "_notification_events.0.raw_prompt": "Synthetic private prompt",
                "_notification_events.0.internal_rationale": "Synthetic private rationale",
            }
        },
    )


@when("the notification event is recorded")
def read_notification(context):
    notification_created(context)


@then("the notification should reference the application")
def notification_application(context):
    assert context.notification["application_id"] == str(context.application_id)


@then("the notification event should be traceable")
def notification_trace(context):
    doc = context.db.applications.find_one()
    event = doc["_notification_events"][0]
    decision = doc["_transitions"][0]
    audit = doc["_audit"][-1]
    assert str(event["id"]) == context.notification["id"]
    assert event["application_id"] == doc["_id"]
    assert event["transition"] == decision["target_state"]
    assert event["created_at"] == decision["occurred_at"]
    assert audit["input_reference"] == str(decision["id"])
    assert audit["entity_id"] == str(doc["_id"])


@given("a pending status notification from a recruiter transition")
def pending_status_notification(context):
    # Import when selected so unrelated scenarios can run before the dispatcher ships.
    from app.status_notifications import SesStatusSender

    workflow(context, settings=bdd_settings(notification_dispatch_enabled=True))
    transition(context)
    notification_created(context)
    context.notification_id = ObjectId(context.notification["id"])
    context.application_before = context.db.applications.find_one(
        {"_id": context.application_id}
    )
    (intent,) = context.application_before["_notification_events"]
    context.dispatch_time = intent["created_at"]
    context.ses = SyntheticSesClient()
    context.status_sender = SesStatusSender(
        context.ses,
        "notifications@example.com",
        allowed_recipients=["synthetic@example.com"],
    )


@given("a pending status notification with private AI details")
def pending_private_status_notification(context):
    pending_status_notification(context)
    updated = context.db.applications.update_one(
        {"_id": context.application_id},
        {
            "$set": {
                f"_notification_events.0.{field}": value
                for field, value in PRIVATE_AI_DETAILS.items()
            }
        },
    )
    assert updated.modified_count == 1


def dispatch_initial_notification(context):
    from app.status_notifications import materialize

    batch = materialize(context.db, max_batch=1)
    assert batch.inserted == 1 and not batch.failures
    return dispatch_notification_at(context, context.dispatch_time)


def dispatch_notification_at(context, when_due):
    from app.status_notifications import dispatch_one

    return dispatch_one(context.db, context.status_sender, clock=lambda: when_due)


def canonical_notification(context):
    event = context.db.notification_events.find_one(
        {"_id": context.notification_id, "application_id": context.application_id}
    )
    assert event is not None
    return event


@when("the status dispatcher sends the notification")
def send_status_notification(context):
    assert dispatch_initial_notification(context) == "accepted"


@then("the outbound message should contain the candidate's status and application reference")
def status_message_content(context):
    (request,) = context.ses.payloads
    assert request["Destination"] == {"ToAddresses": ["synthetic@example.com"]}
    text = request["Message"]["Body"]["Text"]["Data"]
    assert "Screened" in text
    assert str(context.application_id) in text


@then("the outbound request should exclude private AI and transition details")
def status_message_confidentiality(context):
    (payload,) = context.ses.payloads
    request = json.dumps(payload).casefold()
    for private_text in (*PRIVATE_AI_DETAILS.values(), PRIVATE_TRANSITION_REASON):
        assert private_text.casefold() not in request


@when("the provider rejects the first notification attempt with throttling")
def throttle_status_notification(context):
    context.ses.outcome = "Throttling"
    assert dispatch_initial_notification(context) == "pending"


@then("the same notification should have a retry scheduled after one minute")
def status_notification_retry_scheduled(context):
    assert len(context.ses.payloads) == 1
    event = canonical_notification(context)
    (attempt,) = event["attempts"]
    assert event["delivery_status"] == "pending"
    assert event["attempt_count"] == 1
    assert attempt["outcome"] == "retryable"
    context.retry_due_at = context.dispatch_time + timedelta(minutes=1)
    assert event["available_at"] == context.retry_due_at


@when("the dispatcher tries before and at the scheduled retry time")
def retry_status_notification(context):
    context.ses.outcome = "accepted"
    early = context.retry_due_at - timedelta(seconds=1)
    assert dispatch_notification_at(context, early) is None
    assert len(context.ses.payloads) == 1
    assert dispatch_notification_at(context, context.retry_due_at) == "accepted"


@then("only the due retry should be accepted by the provider")
def status_notification_retry_accepted(context):
    first_request, retry_request = context.ses.payloads
    assert first_request == retry_request
    event = canonical_notification(context)
    assert event["delivery_status"] == "accepted"
    assert event["attempt_count"] == 2
    first, retry = event["attempts"]
    assert first["outcome"] == "retryable"
    assert retry["outcome"] == "accepted"
    assert retry["message_id"] == "synthetic-message-id"

    response = context.client.get(
        path(context, "notification-events"), headers=context.headers
    )
    assert response.status_code == 200
    (item,) = response.json()
    assert item["id"] == str(context.notification_id)
    assert item["delivery_status"] == "accepted"


@then("the completed application transition should remain unchanged")
def status_notification_leaves_transition_unchanged(context):
    application = context.db.applications.find_one({"_id": context.application_id})
    assert application["state"] == "Screened"
    assert application == context.application_before


@given("an application with completed AI processing exists")
@given("an AI assessment has been generated")
def completed_assessment(context):
    seed_assessment(context, "completed", [
        {
            "criterion": "Python",
            "type": "required",
            "result": "met",
            "evidence_refs": ["skills[0]"],
        },
        {
            "criterion": "Synthetic unmet requirement",
            "type": "required",
            "result": "not_met",
            "evidence_refs": [],
        },
    ])


@given("an application with a low-confidence AI assessment exists")
def low_confidence_assessment(context):
    seed_assessment(context, "uncertain", [{
        "criterion": "Python",
        "type": "required",
        "result": "unknown",
        "evidence_refs": [],
    }])


def seed_assessment(context, status, criteria):
    workflow(context)
    context.db.applications.update_one(
        {"_id": context.application_id},
        {
            "$set": {
                "resume": {"run_id": "synthetic-run", "processing_status": status}
            }
        },
    )
    assessment_id = context.db.ai_assessments.insert_one(
        {
            "application_id": context.application_id,
            "run_id": "synthetic-run",
            "processing_status": status,
            "created_at": datetime(2026, 11, 13, tzinfo=UTC),
            "profile": {
                "skills": ["Python"],
                "experience": [],
                "education": [],
                "total_experience_years": 0,
            },
            "criteria": criteria,
            "raw_prompt": "Synthetic private prompt",
            "raw_ai_output": "Synthetic private output",
            "credentials": "Synthetic private credentials",
        }
    ).inserted_id
    context.db.applications.update_one(
        {"_id": context.application_id},
        {"$set": {"resume.assessment_id": assessment_id}},
    )


@given("an application with pending AI processing exists")
def pending_assessment(context):
    workflow(context)


@given("an application with failed AI processing exists")
def failed_assessment(context):
    workflow(context)
    context.db.applications.update_one(
        {"_id": context.application_id},
        {
            "$set": {
                "resume": {
                    "run_id": "synthetic-run",
                    "processing_status": "failed",
                    "anomaly_code": "PDF_CORRUPT",
                }
            }
        },
    )


@when("an authorized recruiter requests the assessment")
def read_assessment(context):
    context.response = context.client.get(
        path(context, "assessment"), headers=context.headers
    )
    assert context.response.status_code == 200


@then("the response should include the structured candidate profile")
def assessment_profile(context):
    assert context.response.json()["profile"]["skills"] == ["Python"]


@then("the response should include qualification gaps")
def assessment_gaps(context):
    assert context.response.json()["qualification_gaps"] == ["Synthetic unmet requirement"]


@then("the assessment should be labeled as advisory only")
def advisory(context):
    assert context.response.json()["advisory_only"] is True
    assert context.db.applications.find_one()["state"] == "Applied"


@then("the assessment should explain that a human makes the decision")
def completed_assessment_advice(context):
    assert context.response.json()["uncertainty"] == (
        "Assessment is advisory; a human makes the decision."
    )


@then("the assessment should explain its low confidence")
def assessment_uncertainty(context):
    assert context.response.json()["uncertainty"] == "Evidence is incomplete or uncertain."


@then("the assessment processing status should be {status}")
def assessment_status(context, status):
    assert context.response.json()["processing_status"] == status
    assert "fit_rating" not in context.response.json()


@then("a processing anomaly should be visible")
def assessment_anomaly(context):
    assert context.response.json()["anomaly_code"] == "PDF_CORRUPT"


@then("the response should not expose raw prompts or credentials")
def assessment_privacy(context):
    assert "Synthetic private" not in context.response.text
    assert not {"raw_prompt", "raw_ai_output", "credentials"} & set(
        context.response.json()
    )


@given("an application eligible for interview exists")
def eligible_interview(context):
    workflow(context, "Technical Interview")


@given("an application with existing scorecards exists")
def existing_scorecards(context):
    assigned_interviewer(context)
    revision = context.db.applications.find_one()["workflow_revision"]
    created = context.client.post(
        path(context, "scorecards"),
        headers=context.interviewer_headers,
        json=operation(revision, criteria=ratings()),
    )
    assert created.status_code == 201
    assert context.db.applications.find_one()["_scorecards"]


@when("the recruiter assigns an interviewer to the application")
def assign_interviewer(context):
    context.interviewer_headers, context.interviewer_id = staff_headers(
        context.db, "interviewer"
    )
    context.response = context.client.put(
        path(context, "interviewers"),
        headers=context.headers,
        json=operation(interviewer_ids=[str(context.interviewer_id)]),
    )


@then("the interviewer assignment should succeed")
def assigned(context):
    assert context.response.status_code == 200
    assert context.db.applications.find_one()["interviewer_ids"] == [
        context.interviewer_id
    ]


@then("the assignment should be recorded in the audit trail")
def assignment_audit(context):
    event = context.db.applications.find_one()["_audit"][-1]
    assert event["action"] == "application.interviewers.updated"
    assert event["actor_id"] == str(context.actor_id)
    assert isinstance(event["occurred_at"], datetime)


@given("an interviewer is assigned to an application")
def assigned_interviewer(context):
    workflow(context, "Technical Interview")
    assign_interviewer(context)
    assigned(context)


@given("an interviewer is not assigned to an application")
def unassigned_interviewer(context):
    workflow(context, "Technical Interview")
    context.interviewer_headers, _ = staff_headers(context.db, "interviewer")


@when("the interviewer submits a complete scorecard")
def submit_scorecard(context):
    submit_criteria(context, ratings())


@when("the interviewer attempts to submit a scorecard")
def revoked_interviewer_submission(context):
    # Create a real owned draft, then revoke assignment through the recruiter API.
    context.interviewer_headers, context.interviewer_id = staff_headers(
        context.db, "interviewer"
    )
    revision = context.db.applications.find_one().get("workflow_revision", 0)
    assigned_response = context.client.put(
        path(context, "interviewers"),
        headers=context.headers,
        json=operation(revision, interviewer_ids=[str(context.interviewer_id)]),
    )
    assert assigned_response.status_code == 200
    created = context.client.post(
        path(context, "scorecards"),
        headers=context.interviewer_headers,
        json=operation(revision + 1, criteria=ratings()),
    )
    assert created.status_code == 201
    context.card = created.json()
    assert context.card["status"] == "draft"
    revoked = context.client.put(
        path(context, "interviewers"),
        headers=context.headers,
        json=operation(revision + 2, interviewer_ids=[]),
    )
    assert revoked.status_code == 200
    context.application_before = context.db.applications.find_one(
        {"_id": context.application_id}
    )
    assert context.application_before["interviewer_ids"] == []
    context.response = context.client.post(
        path(context, f"scorecards/{context.card['id']}/submit"),
        headers=context.interviewer_headers,
        json=operation(context.application_before["workflow_revision"]),
    )


@when("the interviewer attempts to create a scorecard draft")
def unassigned_draft(context):
    context.application_before = context.db.applications.find_one(
        {"_id": context.application_id}
    )
    context.response = context.client.post(
        path(context, "scorecards"),
        headers=context.interviewer_headers,
        json=operation(
            context.application_before.get("workflow_revision", 0), criteria=ratings()
        ),
    )


@when("the interviewer submits a scorecard with missing required fields")
def incomplete_scorecard(context):
    criteria = ratings()
    criteria.pop("technical_knowledge")
    submit_criteria(context, criteria)


def submit_criteria(context, criteria):
    revision = context.db.applications.find_one().get("workflow_revision", 0)
    created = context.client.post(
        path(context, "scorecards"),
        headers=context.interviewer_headers,
        json=operation(revision, criteria=criteria),
    )
    assert created.status_code == 201, (
        f"Expected scorecard draft creation to return 201, got {created.status_code}"
    )
    context.card = created.json()
    context.response = context.client.post(
        path(context, f"scorecards/{context.card['id']}/submit"),
        headers=context.interviewer_headers,
        json=operation(revision + 1),
    )


@then("the existing scorecard submission endpoint should have been called")
def submitted_existing_route(context):
    assert context.response.request.method == "POST"
    assert context.response.request.url.path == path(
        context, f"scorecards/{context.card['id']}/submit"
    )


@then("the denied scorecard operation should leave the application unchanged")
def unchanged_denied_scorecard(context):
    assert context.db.applications.find_one(
        {"_id": context.application_id}
    ) == context.application_before


@then("the scorecard should be saved successfully")
def saved_scorecard(context):
    assert context.response.status_code == 200
    assert context.response.json()["status"] == "submitted"
    read = context.client.get(
        path(context, "scorecards"), headers=context.interviewer_headers
    )
    assert read.status_code == 200
    card = read.json()["items"][0]
    assert card["status"] == "submitted" and card["criteria"] == ratings()
    assert context.db.applications.find_one()["state"] == "Technical Interview"


@then("the scorecard submission should be audited")
def scorecard_audit(context):
    events = [
        event
        for event in context.db.applications.find_one()["_audit"]
        if event["action"] == "scorecard.submitted"
    ]
    assert len(events) == 1
    event = events[0]
    assert event["input_reference"] == context.card["id"]
    assert event["actor_id"] == str(context.interviewer_id)
    assert isinstance(event["occurred_at"], datetime)


@when("an unauthenticated user requests the scorecards")
def unauthenticated_scorecards(context):
    context.response = context.client.get(path(context, "scorecards"))


def seed_application(context, job_id, state="Applied"):
    now = datetime(2026, 11, 13, tzinfo=UTC)
    return context.db.applications.insert_one(
        {
            "job_id": job_id,
            "state": state,
            "candidate": {
                "full_name": "Synthetic Candidate",
                "email": "synthetic@example.test",
            },
            "created_at": now,
            "updated_at": now,
        }
    ).inserted_id


@given("applications for multiple jobs exist")
def multiple_jobs(context):
    context.selected_job = ObjectId()
    context.selected_application = seed_application(context, context.selected_job)
    seed_application(context, ObjectId())


@when("the recruiter filters applications by job")
def filter_job(context):
    context.response = context.client.get(
        "/v1/applications",
        params={"job_id": str(context.selected_job)},
        headers=context.headers,
    )


@then("only applications for the selected job should be returned")
def selected_job_only(context):
    assert context.response.status_code == 200
    assert [item["id"] for item in context.response.json()["items"]] == [
        str(context.selected_application)
    ]


@given("applications in different pipeline states exist")
def multiple_states(context):
    context.selected_application = seed_application(context, ObjectId(), "Screened")
    seed_application(context, ObjectId())


@when("the recruiter filters applications by Screened state")
def filter_state(context):
    context.response = context.client.get(
        "/v1/applications", params={"state": "Screened"}, headers=context.headers
    )


@then("only Screened applications should be returned")
def screened_only(context):
    assert context.response.status_code == 200
    items = context.response.json()["items"]
    assert [item["id"] for item in items] == [str(context.selected_application)]
    assert items[0]["state"] == "Screened"


@when("an unauthenticated user requests the application list")
def unauthenticated_applications(context):
    context.response = context.client.get("/v1/applications")


@when("the recruiter submits an invalid pipeline state filter")
def invalid_filter(context):
    context.response = context.client.get(
        "/v1/applications", params={"state": "invalid"}, headers=context.headers
    )


@then("the stored creation and publication audit records should identify the recruiter")
def requisition_audit(context):
    events = context.db.job_requisitions.find_one(
        {"_id": ObjectId(context.job_id)}
    )["_audit"]
    assert [event["action"] for event in events] == [
        "requisition.created",
        "requisition.published",
    ]
    assert all(
        event["actor_id"] == str(context.actor_id)
        and isinstance(event["occurred_at"], datetime)
        for event in events
    )
