"""Acceptance test for UC-04: human-controlled pipeline transitions."""

from tests.application_support import staff_headers
from tests.workflow_support import operation, workflow_environment


def test_uc04_ai_identity_cannot_reject_an_application(monkeypatch) -> None:
    with workflow_environment(monkeypatch) as (client, db, application_id):
        headers, actor_id = staff_headers(db, "recruiter")
        db.internal_users.update_one(
            {"_id": actor_id}, {"$set": {"actor_type": "service"}}
        )
        response = client.post(
            f"/v1/applications/{application_id}/transitions",
            json=operation(
                expected_state="Applied",
                target_state="Rejected",
                reason="AI recommendation",
            ),
            headers=headers,
        )
        assert db.applications.find_one()["state"] == "Applied"
        assert "_notification_events" not in db.applications.find_one()

    assert response.status_code == 403
    assert (
        response.json()["detail"]
        == "Only authorized human users may make this transition."
    )
