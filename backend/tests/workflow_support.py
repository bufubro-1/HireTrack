"""HTTP workflow fixtures with real signed identities and synthetic records."""

from contextlib import contextmanager
from uuid import uuid4

from bson import ObjectId

from tests.application_support import application_environment, staff_headers, submit


@contextmanager
def workflow_environment(monkeypatch, *, settings=None):
    with application_environment(monkeypatch, settings=settings) as (client, db, _, job_id, _):
        response = submit(client, job_id)
        assert response.status_code == 201
        yield client, db, ObjectId(response.json()["application"]["id"])


def operation(revision=0, **fields):
    return {"operation_id": str(uuid4()), "expected_revision": revision, **fields}


def ratings():
    return {
        "technical_knowledge": {
            "rating": 4,
            "justification": "Synthetic technical evidence",
        },
        "problem_solving": {"rating": 3, "justification": "Synthetic problem evidence"},
        "solution_reasoning": {
            "rating": 4,
            "justification": "Synthetic reasoning evidence",
        },
        "technical_communication": {
            "rating": 5,
            "justification": "Synthetic communication evidence",
        },
    }


def interview(db, app_id):
    db.applications.update_one(
        {"_id": app_id}, {"$set": {"state": "Technical Interview"}}
    )


def assign(client, db, app_id):
    interview(db, app_id)
    recruiter, _ = staff_headers(db)
    interviewer, interviewer_id = staff_headers(db, "interviewer")
    response = client.put(
        f"/v1/applications/{app_id}/interviewers",
        headers=recruiter,
        json=operation(interviewer_ids=[str(interviewer_id)]),
    )
    assert response.status_code == 200, response.text
    return recruiter, interviewer, interviewer_id


def draft(client, db, app_id, *, criteria=None):
    recruiter, interviewer, interviewer_id = assign(client, db, app_id)
    body = operation(1, criteria=criteria if criteria is not None else ratings())
    response = client.post(
        f"/v1/applications/{app_id}/scorecards", headers=interviewer, json=body
    )
    assert response.status_code == 201, response.text
    return recruiter, interviewer, interviewer_id, response.json()
