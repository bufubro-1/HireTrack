from behave import then, when
from bson import ObjectId

from tests.application_support import staff_headers, submit
from tests.workflow_support import operation, ratings


@when("a recruiter screens a submitted application")
def human_transition(context):
    application = submit(context.client, context.job_id).json()["application"]
    context.application_id = application["id"]
    context.headers, _ = staff_headers(context.db)
    context.response = context.client.post(
        f"/v1/applications/{context.application_id}/transitions",
        json=operation(
            expected_state="Applied",
            target_state="Screened",
            reason="Synthetic private rationale",
        ),
        headers=context.headers,
    )
    assert context.response.status_code == 200


@then("one pending notification should exist without the private decision reason")
def safe_notification(context):
    response = context.client.get(
        f"/v1/applications/{context.application_id}/notification-events",
        headers=context.headers,
    )
    assert response.status_code == 200 and len(response.json()) == 1
    assert response.json()[0]["delivery_status"] == "pending"
    assert "Synthetic private rationale" not in response.text


@when("an assigned interviewer submits the same scorecard twice")
def immutable_scorecard(context):
    application = submit(context.client, context.job_id).json()["application"]
    context.application_id = ObjectId(application["id"])
    headers, interviewer_id = staff_headers(context.db, "interviewer")
    context.db.applications.update_one(
        {"_id": context.application_id},
        {"$set": {"state": "Technical Interview", "interviewer_ids": [interviewer_id]}},
    )
    url = f"/v1/applications/{context.application_id}/scorecards"
    created = context.client.post(
        url, json=operation(criteria=ratings()), headers=headers
    )
    assert created.status_code == 201
    card_url = url + f"/{created.json()['id']}"
    assert (
        context.client.post(
            card_url + "/submit", json=operation(1), headers=headers
        ).status_code
        == 200
    )
    replacement = ratings()
    replacement["technical_knowledge"]["rating"] = 1
    assert (
        context.client.patch(
            card_url, json=operation(2, criteria=replacement), headers=headers
        ).status_code
        == 409
    )


@then("the first scorecard should be preserved without an automatic pipeline change")
def preserved_scorecard(context):
    doc = context.db.applications.find_one({"_id": context.application_id})
    assert doc["_scorecards"][0]["criteria"] == ratings()
    assert doc["_scorecards"][0]["status"] == "submitted"
    assert doc["state"] == "Technical Interview"
    assert "_notification_events" not in doc


@when("a recruiter reads an application without an assessment")
def pending_assessment(context):
    application = submit(context.client, context.job_id).json()["application"]
    headers, _ = staff_headers(context.db)
    context.response = context.client.get(
        f"/v1/applications/{application['id']}/assessment", headers=headers
    )


@then("the assessment should be pending and advisory without a fabricated rating")
def no_fabrication(context):
    assert context.response.status_code == 200
    body = context.response.json()
    assert body["processing_status"] == "pending" and body["advisory_only"] is True
    assert "fit_rating" not in body
