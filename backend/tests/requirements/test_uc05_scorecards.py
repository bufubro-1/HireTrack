"""Acceptance test for UC-05: assigned interviewer scorecards."""

from tests.application_support import staff_headers
from tests.workflow_support import operation, ratings, workflow_environment


def test_uc05_assigned_interviewer_can_submit_a_structured_scorecard(
    monkeypatch,
) -> None:
    with workflow_environment(monkeypatch) as (client, db, application_id):
        headers, interviewer_id = staff_headers(db, "interviewer")
        db.applications.update_one(
            {"_id": application_id},
            {
                "$set": {
                    "state": "Technical Interview",
                    "interviewer_ids": [interviewer_id],
                }
            },
        )
        response = client.post(
            f"/v1/applications/{application_id}/scorecards",
            json=operation(criteria=ratings()),
            headers=headers,
        )

        assert response.status_code == 201
        submitted = client.post(
            f"/v1/applications/{application_id}/scorecards/{response.json()['id']}/submit",
            json=operation(1),
            headers=headers,
        )
        assert submitted.status_code == 200
        own = client.get(
            f"/v1/applications/{application_id}/scorecards", headers=headers
        ).json()["items"][0]
        assert own["interviewer_id"] == str(interviewer_id)
        assert own["status"] == "submitted" and own["criteria"] == ratings()
