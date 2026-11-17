
from unittest.mock import patch

import bcrypt
import mongomock
from behave import given, then, when
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from tests.bdd_support import bdd_settings
from tests.fixture_data import make_job_payload


@given("the HireTrack API is available")
def step_api_available(context):
    context.app = create_app(bdd_settings(mongodb_uri=None))
    context.client_manager = TestClient(context.app)
    context.client = context.client_manager.__enter__()
    context.response = None


@when("an unauthenticated user creates a job requisition")
def step_create_requisition(context):
    context.response = context.client.post(
        "/v1/requisitions",
        json=make_job_payload(),
    )


def authenticated_user(context, role):
    mongo = mongomock.MongoClient()
    password = "synthetic-password-123"
    context.db = mongo.hiretrack_test
    context.actor_id = context.db.internal_users.insert_one({
        "email": "recruiter@example.com", "active": True, "roles": [role],
        "password_hash": bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds=4)).decode(),
    }).inserted_id
    context.mongo_patcher = patch("app.main.MongoClient", return_value=mongo)
    context.mongo_patcher.start()
    settings = bdd_settings(mongodb_uri=SecretStr("mongodb://localhost"), mongodb_database="hiretrack_test", jwt_secret=SecretStr("synthetic-only-signing-key-for-bdd-tests"))
    context.client_manager = TestClient(create_app(settings))
    context.client = context.client_manager.__enter__()
    login = context.client.post("/v1/auth/login", json={"email": "recruiter@example.com", "password": password})
    assert login.status_code == 200
    context.headers = {"Authorization": "Bearer " + login.json()["access_token"]}


@given("an authenticated recruiter exists")
def step_recruiter(context):
    if getattr(context, "acceptance_workflow", False):
        return
    authenticated_user(context, "recruiter")


@given("an authenticated user without recruiter permission exists")
def step_unauthorized_user(context):
    authenticated_user(context, "interviewer")


@when("the recruiter submits valid job requisition details")
@when("the user attempts to create a requisition")
def step_submit_valid(context):
    context.response = context.client.post("/v1/requisitions", json=make_job_payload(), headers=context.headers)


@when("the recruiter submits a requisition with a missing title")
def step_submit_invalid(context):
    payload = make_job_payload()
    del payload["title"]
    context.response = context.client.post("/v1/requisitions", json=payload, headers=context.headers)


@then("a draft requisition should be created")
def step_created(context):
    assert context.response.status_code == 201
    assert context.response.json()["status"] == "draft"


@then("the response should include the required qualifications")
def step_qualifications(context):
    assert context.response.json()["qualifications"]["required"] == ["Python", "FastAPI"]


@given("a recruiter has created a valid draft requisition")
def step_draft(context):
    authenticated_user(context, "recruiter")
    response = context.client.post("/v1/requisitions", json=make_job_payload(), headers=context.headers)
    assert response.status_code == 201
    context.job_id = response.json()["id"]


@when("the recruiter publishes the requisition")
def step_publish(context):
    context.response = context.client.post(f"/v1/requisitions/{context.job_id}/publish", headers=context.headers)
    assert context.response.status_code == 200


@then("the requisition should appear in the published jobs list")
def step_visible(context):
    response = context.client.get("/v1/jobs")
    assert response.status_code == 200
    assert context.job_id in {job["id"] for job in response.json()["items"]}
