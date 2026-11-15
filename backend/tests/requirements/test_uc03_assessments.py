"""Acceptance test for UC-03: advisory AI assessment visibility."""

from datetime import UTC, datetime

from tests.application_support import staff_headers
from tests.workflow_support import workflow_environment


def test_uc03_recruiter_sees_an_advisory_assessment_with_uncertainty(
    monkeypatch,
) -> None:
    with workflow_environment(monkeypatch) as (client, db, application_id):
        db.applications.update_one(
            {"_id": application_id},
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
                "application_id": application_id,
                "run_id": "synthetic-run",
                "processing_status": "uncertain",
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
                        "result": "unknown",
                        "evidence_refs": [],
                    }
                ],
            }
        ).inserted_id
        db.applications.update_one(
            {"_id": application_id}, {"$set": {"resume.assessment_id": assessment_id}}
        )
        headers, _ = staff_headers(db)
        response = client.get(
            f"/v1/applications/{application_id}/assessment",
            headers=headers,
        )

    assert response.status_code == 200
    body = response.json()
    assert body["advisory_only"] is True
    assert "qualification_gaps" in body
    assert "uncertainty" in body
    assert body["processing_status"] == "uncertain"
    assert "fit_rating" not in body
