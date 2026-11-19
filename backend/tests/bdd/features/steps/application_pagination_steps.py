"""Independent UC-06 page/scope/audit acceptance for the reviewed #86 contract."""

from datetime import UTC, datetime

import pytest
from behave import given, then, when
from bson import ObjectId

from tests.application_support import application_environment, staff_headers
from tests.bdd_support import bdd_settings


def pagination_environment(context, role):
    patcher = pytest.MonkeyPatch()
    context.add_cleanup(patcher.undo)
    manager = application_environment(patcher, settings=bdd_settings())
    context.client, context.db, _, job_id, _ = manager.__enter__()
    context.add_cleanup(manager.__exit__, None, None, None)
    context.headers, context.actor_id = staff_headers(context.db, role)
    context.pagination_job = ObjectId(job_id)


def seed_record(context, index, *, job_id=None, state="Applied", assigned=False):
    now = datetime(2026, 11, 15, tzinfo=UTC)
    document = {
        "_id": ObjectId(f"{index + 1:024x}"),
        "job_id": context.pagination_job if job_id is None else job_id,
        "candidate": {
            "full_name": "Synthetic Pagination Candidate",
            "email": "synthetic-pagination@example.test",
        },
        "state": state,
        "created_at": now,
        "updated_at": now,
        "interviewer_ids": [context.actor_id] if assigned else [],
    }
    context.db.applications.insert_one(document)
    return str(document["_id"])


def read_page(context, parameters):
    response = context.client.get(
        "/v1/applications", params=parameters, headers=context.headers
    )
    assert response.status_code == 200, f"Application list returned {response.status_code}"
    body = response.json()
    assert set(body) == {"items", "filters", "next_cursor"}, (
        f"Unexpected application-list fields: {sorted(body)}"
    )
    assert len(body["items"]) <= parameters.get("limit", 20)
    return body


def read_every_page(context, parameters):
    pages, cursors = [], set()
    query = dict(parameters)
    for _ in range(100):
        page = read_page(context, query)
        pages.append(page)
        cursor = page["next_cursor"]
        if cursor is None:
            return pages
        assert page["items"], "An empty page must not emit a continuation cursor"
        assert isinstance(cursor, str) and cursor and cursor not in cursors
        cursors.add(cursor)
        query["cursor"] = cursor
    raise AssertionError("Application pagination did not terminate")


def page_ids(pages):
    return [item["id"] for page in pages for item in page["items"]]


@given("a recruiter has more than twenty matching applications across several jobs")
def recruiter_pages(context):
    pagination_environment(context, "recruiter")
    other_job = ObjectId()
    context.expected_ids = []
    # Insert out of order, with both wrong-state and wrong-job distractors.
    for index in reversed(range(81)):
        app_id = seed_record(
            context,
            index,
            job_id=other_job if index % 3 == 2 else context.pagination_job,
            state="Applied" if index % 3 == 1 else "Screened",
        )
        if index % 3 == 0:
            context.expected_ids.append(app_id)
    context.expected_ids.sort()


@when("the recruiter follows all filtered pages and then clears the filters")
def filtered_pages(context):
    context.active_filters = {
        "job_id": str(context.pagination_job),
        "state": "Screened",
    }
    context.pages = read_every_page(context, context.active_filters)
    context.cleared_page = read_page(context, {})


@then("every matching application should appear exactly once with active filters")
def complete_filtered_pages(context):
    actual = page_ids(context.pages)
    assert actual == context.expected_ids
    assert len(actual) == len(set(actual)) == 27
    assert [len(page["items"]) for page in context.pages] == [20, 7]
    assert all(page["filters"] == context.active_filters for page in context.pages)
    assert all(
        item["job_id"] == str(context.pagination_job) and item["state"] == "Screened"
        for page in context.pages
        for item in page["items"]
    )
    assert context.pages[-1]["next_cursor"] is None


@then("clearing the filters should start a fresh unfiltered first page")
def cleared_filters(context):
    expected = [f"{index + 1:024x}" for index in range(20)]
    assert page_ids([context.cleared_page]) == expected
    assert context.cleared_page["filters"] == {}
    assert context.cleared_page["next_cursor"] is not None


@given("an interviewer has assigned applications after earlier unassigned records")
def interviewer_pages(context):
    pagination_environment(context, "interviewer")
    context.expected_ids = []
    for index in reversed(range(51)):
        assigned = index >= 25 and index % 3 == 1
        app_id = seed_record(context, index, assigned=assigned)
        if assigned:
            context.expected_ids.append(app_id)
    context.expected_ids.sort()


@when("the interviewer follows every two-item application page")
def follow_interviewer_pages(context):
    context.pages = read_every_page(context, {"limit": 2})


@then("every assigned application and no unassigned application should be returned")
def scoped_pages(context):
    actual = page_ids(context.pages)
    assert actual == context.expected_ids
    assert len(actual) == len(set(actual)) == 9
    assert [len(page["items"]) for page in context.pages] == [2, 2, 2, 2, 1]
    assert all(page["filters"] == {} for page in context.pages)
    assert context.pages[-1]["next_cursor"] is None


@given("an administrator can read more applications than fit in two pages")
def administrator_pages(context):
    pagination_environment(context, "administrator")
    for index in reversed(range(23)):
        seed_record(context, index)


@when("the administrator reads the first two seven-item application pages")
def read_admin_pages(context):
    first = read_page(context, {"limit": 7})
    assert first["next_cursor"] is not None
    second = read_page(context, {"limit": 7, "cursor": first["next_cursor"]})
    assert second["next_cursor"] is not None
    context.pages = [first, second]


@then("only applications returned on those pages should have one read audit record")
def returned_page_audit(context):
    actual = page_ids(context.pages)
    assert actual == [f"{index + 1:024x}" for index in range(14)]
    assert len(actual) == len(set(actual)) == 14
    returned = set(actual)
    for document in context.db.applications.find():
        events = document.get("_audit", [])
        if str(document["_id"]) not in returned:
            assert events == []
            continue
        assert len(events) == 1
        assert events[0]["action"] == "application.viewed"
        assert events[0]["actor_id"] == str(context.actor_id)
        assert events[0]["actor_type"] == "human_user"
        assert isinstance(events[0]["occurred_at"], datetime)
