"""Acceptance test for UC-08: candidate-safe status notifications."""

from tests.application_support import staff_headers
from tests.test_schema_validation import validate_payload
from tests.workflow_support import operation, workflow_environment


def test_uc08_status_change_creates_a_candidate_safe_notification_event(
    monkeypatch,
) -> None:
    with workflow_environment(monkeypatch) as (client, db, application_id):
        headers, _ = staff_headers(db)
        transition = client.post(
            f"/v1/applications/{application_id}/transitions",
            json=operation(
                expected_state="Applied",
                target_state="Screened",
                reason="Synthetic private rationale",
            ),
            headers=headers,
        )
        assert transition.status_code == 200
        response = client.get(
            f"/v1/applications/{application_id}/notification-events",
            headers=headers,
        )

    assert response.status_code == 200
    event = response.json()[0]
    validate_payload(event, "NotificationEvent")
    assert event["transition"] == "Screened"
    assert event["delivery_status"] in {"pending", "sent", "failed"}
    assert "raw_ai_output" not in event
    assert len(response.json()) == 1
    assert event["delivery_status"] == "pending"
    assert "Synthetic private rationale" not in response.text
