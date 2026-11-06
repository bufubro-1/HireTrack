"""Acceptance test for UC-01: job requisition creation and publication."""

from tests.test_recruitment_read import PASSWORD, make_client


def test_uc01_recruiter_can_create_and_publish_a_qualified_job(monkeypatch) -> None:
    client, _, _ = make_client(monkeypatch)
    payload = {
        "title": "Backend Engineer",
        "description": "Build secure APIs for a synthetic product.",
        "location": "Istanbul",
        "employment_type": "full_time",
        "qualifications": {"required": ["Python", "FastAPI"], "preferred": ["MongoDB"]},
    }

    with client:
        login = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        created = client.post(
            "/v1/requisitions", json=payload, headers=headers
        )
        assert created.status_code == 201
        assert created.json()["status"] == "draft"
        assert created.json()["qualifications"]["required"] == ["Python", "FastAPI"]
        job_id = created.json()["id"]
        published = client.post(f"/v1/requisitions/{job_id}/publish", headers=headers)
        assert published.status_code == 200
        assert published.json()["status"] == "published"
        assert job_id in [item["id"] for item in client.get("/v1/jobs").json()["items"]]
