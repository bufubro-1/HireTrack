"""UC-06 real-resource read checks using synthetic in-memory storage."""

from datetime import UTC, datetime

import pytest
from behave import given, then, when
from bson import ObjectId

from tests.application_support import application_environment, staff_headers
from tests.bdd_support import bdd_settings


def scope_environment(context, role):
    patcher = pytest.MonkeyPatch()
    context.add_cleanup(patcher.undo)
    manager = application_environment(patcher, settings=bdd_settings())
    context.client, context.db, _, job_id, _ = manager.__enter__()
    context.add_cleanup(manager.__exit__, None, None, None)
    context.scope_headers, actor = staff_headers(context.db, role)
    other_job = context.db.job_requisitions.insert_one(
        {"status": "published", "title": "Second synthetic opening"}
    ).inserted_id
    context.scope_ids = []
    now = datetime.now(UTC)
    for index, job in enumerate((ObjectId(job_id), other_job)):
        identifier = context.db.applications.insert_one({
            "job_id": job, "state": "Applied", "created_at": now, "updated_at": now,
            "candidate": {"full_name": "Synthetic Scope", "email": "scope@example.test"},
            "interviewer_ids": [actor] if role == "interviewer" and index == 0 else [],
        }).inserted_id
        context.scope_ids.append(str(identifier))


@given("a recruiter and two applications for distinct existing jobs")
def recruiter_scope(context):
    scope_environment(context, "recruiter")


@given("an interviewer with one assigned and one unassigned existing application")
def interviewer_scope(context):
    scope_environment(context, "interviewer")


@when("the scope actor lists applications and reads both details")
def read_scope(context):
    context.scope_list = context.client.get("/v1/applications", headers=context.scope_headers)
    context.scope_details = [context.client.get(
        f"/v1/applications/{identifier}", headers=context.scope_headers
    ) for identifier in context.scope_ids]


@then("both applications should be readable by the recruiter")
def recruiter_reads(context):
    assert context.scope_list.status_code == 200
    assert {item["id"] for item in context.scope_list.json()["items"]} == set(context.scope_ids)
    for identifier, response in zip(context.scope_ids, context.scope_details, strict=True):
        assert response.status_code == 200
        assert response.json()["id"] == identifier
    assert len({response.json()["job_id"] for response in context.scope_details}) == 2


@then("only the assigned application should be readable by the interviewer")
def interviewer_reads(context):
    assert context.scope_list.status_code == 200
    assert [item["id"] for item in context.scope_list.json()["items"]] == context.scope_ids[:1]
    assigned, unassigned = context.scope_details
    assert assigned.status_code == 200
    assert assigned.json()["id"] == context.scope_ids[0]
    assert unassigned.status_code == 404
    assert unassigned.json() == {"detail": "Application not found"}


@when("anonymous and wrong-role actors request the list and an existing detail")
def forbidden_reads(context):
    wrong_headers, _ = staff_headers(context.db, "unsupported_role")
    paths = ("/v1/applications", f"/v1/applications/{context.scope_ids[0]}")
    context.anonymous_reads = [context.client.get(path) for path in paths]
    context.wrong_role_reads = [context.client.get(path, headers=wrong_headers) for path in paths]


@then("anonymous reads should return 401 and wrong-role reads should return 403")
def denied_reads(context):
    assert [response.status_code for response in context.anonymous_reads] == [401, 401]
    assert [response.status_code for response in context.wrong_role_reads] == [403, 403]
