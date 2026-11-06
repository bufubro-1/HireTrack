"""Acceptance test for NFR-02: protected API inputs are validated."""

from tests.test_recruitment_read import PASSWORD, make_client


def test_nfr02_invalid_requisition_input_returns_a_meaningful_422_response(monkeypatch) -> None:
    client, _, _ = make_client(monkeypatch)

    with client:
        login = client.post("/v1/auth/login", json={"email": "staff@example.com", "password": PASSWORD})
        assert login.status_code == 200
        response = client.post(
            "/v1/requisitions",
            json={"title": ""},
            headers={"Authorization": f"Bearer {login.json()['access_token']}"},
        )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] in {"title", "description"}
