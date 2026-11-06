"""Acceptance test for UC-07: administrator role management."""

from tests.test_recruitment_read import PASSWORD, make_client


def test_uc07_administrator_can_assign_a_role_with_an_audit_record(monkeypatch) -> None:
    client, db, admin_id = make_client(monkeypatch, "administrator")
    target_id = db.internal_users.insert_one({
        "email": "synthetic-target@example.test", "roles": ["interviewer"], "active": True,
    }).inserted_id
    path = f"/v1/users/{target_id}/roles"

    with client:
        assert client.put(path, json={"roles": ["recruiter"]}).status_code == 401
        assert db.internal_users.find_one({"_id": target_id})["roles"] == ["interviewer"]
        login = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert login.status_code == 200
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        response = client.put(
            path,
            json={"roles": ["recruiter"]},
            headers=headers,
        )

        assert response.status_code == 200
        assert response.json()["roles"] == ["recruiter"]
        stored = db.internal_users.find_one({"_id": target_id})
        assert stored["roles"] == ["recruiter"]
        assert stored["_audit"][-1]["action"] == "user.roles_updated"
        assert stored["_audit"][-1]["actor_id"] == str(admin_id)

        db.internal_users.update_one({"_id": admin_id}, {"$set": {"roles": ["recruiter"]}})
        assert client.put(path, json={"roles": ["interviewer"]}, headers=headers).status_code == 403
        assert db.internal_users.find_one({"_id": target_id}) == stored
