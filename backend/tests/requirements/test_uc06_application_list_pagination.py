"""FR-05/UC-06 (#86): scoped, filtered and cursor-paginated application list.

Synthetic records only; mongomock via the shared application environment.
"""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

from tests.application_support import application_environment, staff_headers
from tests.test_schema_validation import openapi, validate_payload

STATES = ["Applied", "Screened", "Technical Interview", "Offer", "Rejected"]


def seed(db, job_id, count, *, state="Applied", interviewer_ids=None):
    now = datetime.now(UTC)
    docs = [
        {
            "_id": ObjectId(),
            "job_id": ObjectId(job_id),
            "candidate": {
                "full_name": f"Synthetic Candidate {index}",
                "email": f"synthetic-{index}@example.com",
            },
            "state": state(index) if callable(state) else state,
            "created_at": now,
            "updated_at": now,
            **(
                {"interviewer_ids": interviewer_ids(index)}
                if interviewer_ids
                else {}
            ),
        }
        for index in range(count)
    ]
    if docs:
        db.applications.insert_many(docs)
    return [str(doc["_id"]) for doc in docs]


def read_all(client, headers, query=""):
    pages, cursor = [], None
    while True:
        params = query + (("&" if query else "") + "cursor=" + cursor if cursor else "")
        response = client.get("/v1/applications?" + params, headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        validate_payload(body, "ApplicationList")
        pages.append(body)
        cursor = body["next_cursor"]
        if cursor is None:
            return pages
        assert len(pages) < 50, "pagination did not terminate"


def ids(pages):
    return [item["id"] for page in pages for item in page["items"]]


def test_default_pages_cover_more_than_twenty_records_without_gaps(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        expected = seed(db, job_id, 45)
        headers, _ = staff_headers(db)
        pages = read_all(client, headers)
        assert [len(page["items"]) for page in pages] == [20, 20, 5]
        assert ids(pages) == sorted(expected)
        assert len(set(ids(pages))) == 45
        assert all(page["filters"] == {} for page in pages)
        assert pages[-1]["next_cursor"] is None


@pytest.mark.parametrize("count,limit,sizes", [(20, 20, [20]), (21, 20, [20, 1]), (3, 1, [1, 1, 1]), (0, 5, [0])])
def test_page_boundaries(monkeypatch, count, limit, sizes):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        expected = seed(db, job_id, count)
        headers, _ = staff_headers(db, "hiring_manager")
        pages = read_all(client, headers, f"limit={limit}")
        assert [len(page["items"]) for page in pages] == sizes
        assert ids(pages) == sorted(expected)


def test_emitted_cursor_is_valid_under_the_request_contract(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        seed(db, job_id, 2)
        headers, _ = staff_headers(db)
        body = client.get("/v1/applications?limit=1", headers=headers).json()
        parameters = openapi["paths"]["/applications"]["get"]["parameters"]
        request_schema = next(p for p in parameters if p["name"] == "cursor")["schema"]
        response_schema = openapi["components"]["schemas"]["ApplicationList"]["properties"]["next_cursor"]
        assert response_schema["maxLength"] == request_schema["maxLength"]
        assert response_schema["minLength"] == request_schema["minLength"]
        assert request_schema["minLength"] <= len(body["next_cursor"]) <= request_schema["maxLength"]


def test_combined_job_and_state_filters_paginate_and_are_echoed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        other_job = str(
            db.job_requisitions.insert_one({"status": "published", "title": "Other synthetic opening"}).inserted_id
        )
        state_of = lambda index: STATES[index % len(STATES)]  # noqa: E731
        target = seed(db, job_id, 50, state=state_of)
        seed(db, other_job, 50, state=state_of)
        expected = [app_id for index, app_id in enumerate(target) if state_of(index) == "Screened"]
        headers, _ = staff_headers(db)
        pages = read_all(client, headers, f"limit=3&job_id={job_id}&state=Screened")
        assert ids(pages) == sorted(expected) and len(expected) == 10
        assert all(item["job_id"] == job_id and item["state"] == "Screened" for page in pages for item in page["items"])
        assert all(page["filters"] == {"job_id": job_id, "state": "Screened"} for page in pages)
        only_job = read_all(client, headers, f"job_id={job_id.upper()}")
        assert len(ids(only_job)) == 50 and only_job[0]["filters"] == {"job_id": job_id}
        only_state = read_all(client, headers, "state=Technical%20Interview")
        assert len(ids(only_state)) == 20 and only_state[0]["filters"] == {"state": "Technical Interview"}


def test_empty_results(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        seed(db, job_id, 5)
        headers, _ = staff_headers(db)
        for query, filters in [
            ("state=Offer", {"state": "Offer"}),
            ("job_id=" + "0" * 24, {"job_id": "0" * 24}),
            ("cursor=" + "f" * 24, {}),
        ]:
            body = client.get("/v1/applications?" + query, headers=headers).json()
            assert body == {"items": [], "filters": filters, "next_cursor": None}


def test_interviewer_scope_is_applied_before_filters_and_pagination(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        headers, user_id = staff_headers(db, "interviewer")
        assigned = lambda index: index % 4 == 1  # noqa: E731
        all_ids = seed(
            db,
            job_id,
            30,
            state=lambda index: "Screened" if index % 2 else "Applied",
            interviewer_ids=lambda index: [user_id] if assigned(index) else [ObjectId()],
        )
        expected = [app_id for index, app_id in enumerate(all_ids) if assigned(index)]
        pages = read_all(client, headers, "limit=2")
        assert ids(pages) == sorted(expected) and len(expected) == 8
        assert [len(page["items"]) for page in pages] == [2, 2, 2, 2]
        filtered = read_all(client, headers, "limit=2&state=Screened")
        assert ids(filtered) == sorted(expected)
        # A cursor taken from an unassigned record never widens the scope.
        hidden = [app_id for index, app_id in enumerate(all_ids) if not assigned(index)]
        body = client.get(f"/v1/applications?cursor={min(hidden)}", headers=headers).json()
        assert set(item["id"] for item in body["items"]) <= set(expected)
        assert client.get("/v1/applications?state=Applied", headers=headers).json()["items"] == []


def test_administrator_read_audits_only_the_returned_page(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        seeded = sorted(seed(db, job_id, 5))
        headers, admin_id = staff_headers(db, "administrator")
        first = client.get("/v1/applications?limit=2", headers=headers).json()
        audited = {str(doc["_id"]) for doc in db.applications.find({"_audit": {"$exists": True}})}
        assert audited == set(seeded[:2]) == {item["id"] for item in first["items"]}
        client.get("/v1/applications?limit=2&cursor=" + first["next_cursor"], headers=headers)
        audited = {str(doc["_id"]) for doc in db.applications.find({"_audit": {"$exists": True}})}
        assert audited == set(seeded[:4])
        event = db.applications.find_one({"_id": ObjectId(seeded[0])})["_audit"]
        assert len(event) == 1 and event[0]["actor_id"] == str(admin_id)
        assert event[0]["action"] == "application.viewed"
        recruiter, _ = staff_headers(db)
        client.get("/v1/applications", headers=recruiter)
        assert len(db.applications.find_one({"_id": ObjectId(seeded[4])}).get("_audit", [])) == 0


def test_unauthenticated_and_unauthorized_reads_are_denied(monkeypatch):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        seed(db, job_id, 1)
        assert client.get("/v1/applications").status_code == 401
        assert client.get("/v1/applications?state=Applied&limit=1").status_code == 401
        headers, user_id = staff_headers(db, "interviewer")
        db.internal_users.update_one({"_id": user_id}, {"$set": {"roles": ["service"]}})
        assert client.get("/v1/applications", headers=headers).status_code == 403
        assert client.get("/v1/applications?state=Applied", headers=headers).status_code == 403


@pytest.mark.parametrize(
    "query",
    [
        "requisition_id=" + "a" * 24,
        "status=Applied",
        "sort=-id",
        "limit=1&limit=2",
        "state=Applied&state=Screened",
        "job_id={job}&job_id={job}",
        "cursor={cursor}&cursor={cursor}",
        "limit=0",
        "limit=101",
        "limit=abc",
        "cursor=",
        "cursor=not-a-valid-cursor-val",
        "cursor=abcdefghijkl",
        "cursor=" + "a" * 25,
        "cursor=" + "g" * 24,
        "job_id=",
        "job_id=job-1",
        "job_id=" + "a" * 23,
        "state=",
        "state=applied",
        "state=Hired",
    ],
)
def test_unknown_repeated_or_malformed_parameters_return_422(monkeypatch, query):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        cursor = seed(db, job_id, 1)[0]
        headers, _ = staff_headers(db, "administrator")
        response = client.get(
            "/v1/applications?" + query.format(job=job_id, cursor=cursor), headers=headers
        )
        assert response.status_code == 422
        assert db.applications.count_documents({"_audit": {"$exists": True}}) == 0


@pytest.mark.parametrize("dual_role", [False, True])
def test_assigned_queue_rechecks_membership_on_every_filtered_page(
    monkeypatch, dual_role
):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        headers, interviewer = staff_headers(db, "interviewer")
        if dual_role:
            db.internal_users.update_one(
                {"_id": interviewer}, {"$addToSet": {"roles": "recruiter"}}
            )
        other_interviewer = ObjectId()
        selected = seed(
            db,
            job_id,
            5,
            state="Technical Interview",
            interviewer_ids=lambda index: (
                [interviewer, other_interviewer] if index in {1, 3, 4} else [other_interviewer]
            ),
        )
        other_state = seed(
            db, job_id, 1, state="Screened", interviewer_ids=lambda _: [interviewer]
        )
        other_job = seed(
            db,
            str(ObjectId()),
            1,
            state="Technical Interview",
            interviewer_ids=lambda _: [interviewer],
        )
        params = {
            "scope": "assigned",
            "state": "Technical Interview",
            "job_id": job_id,
            "limit": 1,
        }
        path = "/v1/applications"
        first = client.get(path, headers=headers, params=params)
        assert first.status_code == 200, first.text
        page = first.json()
        validate_payload(page, "ApplicationList")
        assert [item["id"] for item in page["items"]] == [selected[1]]
        assert page["filters"] == {"job_id": job_id, "state": "Technical Interview"}
        assert page["next_cursor"] == selected[1]

        db.applications.update_one(
            {"_id": ObjectId(selected[3])}, {"$pull": {"interviewer_ids": interviewer}}
        )
        next_page = client.get(
            path, headers=headers, params={**params, "cursor": page["next_cursor"]}
        )
        assert next_page.status_code == 200, next_page.text
        page = next_page.json()
        assert ids([page]) == [selected[4]]
        assert page["next_cursor"] is None

        unfiltered_queue = client.get(path, headers=headers, params={"scope": "assigned"})
        assert unfiltered_queue.status_code == 200
        assigned = [selected[1], selected[4], *other_state, *other_job]
        assert ids([unfiltered_queue.json()]) == assigned

        general_list = client.get(path, headers=headers)
        assert general_list.status_code == 200
        expected = selected + other_state + other_job if dual_role else assigned
        assert ids([general_list.json()]) == expected


@pytest.mark.parametrize(
    "role", ["recruiter", "hiring_manager", "administrator", "service"]
)
def test_assigned_queue_requires_interviewer_role(monkeypatch, role):
    with application_environment(monkeypatch) as (client, db, _, job_id, _):
        headers, user_id = staff_headers(db, role)
        seed(db, job_id, 1, interviewer_ids=lambda _: [user_id])
        path = "/v1/applications?scope=assigned"
        assert client.get(path).status_code == 401
        assert client.get(path, headers=headers).status_code == 403


@pytest.mark.parametrize(
    "query", ["scope=", "scope=all", "scope=assigned&scope=assigned"]
)
def test_assigned_queue_rejects_invalid_or_repeated_scope(monkeypatch, query):
    with application_environment(monkeypatch) as (client, db, _, _, _):
        headers, _ = staff_headers(db, "interviewer")
        assert client.get("/v1/applications?" + query, headers=headers).status_code == 422
