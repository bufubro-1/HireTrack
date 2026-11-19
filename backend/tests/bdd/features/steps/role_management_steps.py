
from unittest.mock import patch

import bcrypt
import mongomock
from behave import given, when, then
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.main import create_app
from tests.bdd_support import bdd_settings


PASSWORD = "synthetic-password-123"
JWT_SECRET = "synthetic-only-signing-key-for-bdd-tests"


def setup_user(context, role):
    mongo = mongomock.MongoClient()
    db = mongo.hiretrack_test

    admin_id = db.internal_users.insert_one({
        "email": "staff@example.com",
        "active": True,
        "roles": [role],
        "password_hash": bcrypt.hashpw(
            PASSWORD.encode(), bcrypt.gensalt(rounds=4)
        ).decode(),
    }).inserted_id

    context.db = db
    context.actor_id = admin_id

    context.mongo_patcher = patch(
        "app.main.MongoClient", return_value=mongo
    )
    context.mongo_patcher.start()

    settings = bdd_settings(
        mongodb_uri=SecretStr("mongodb://localhost"),
        mongodb_database="hiretrack_test",
        jwt_secret=SecretStr(JWT_SECRET),
    )

    context.client_manager = TestClient(create_app(settings))
    context.client = context.client_manager.__enter__()

    login = context.client.post(
        "/v1/auth/login",
        json={"email": "staff@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200

    context.headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }


def role_path(context):
    return f"/v1/users/{context.target_id}/roles"


@given("an authenticated administrator exists")
def step_admin(context):
    setup_user(context, "administrator")


@given("an authenticated non-admin user exists")
def step_non_admin(context):
    setup_user(context, "recruiter")


@given("a target user exists")
def step_target(context):
    context.target_id = context.db.internal_users.insert_one({
        "email": "target@example.test",
        "active": True,
        "roles": ["interviewer"],
    }).inserted_id


@when("the administrator assigns a valid role to the user")
def step_assign_valid(context):
    context.response = context.client.put(
        role_path(context),
        json={"roles": ["recruiter"]},
        headers=context.headers,
    )


@then("the user's role should be updated")
def step_role_updated(context):
    assert context.response.status_code == 200
    assert context.response.json()["roles"] == ["recruiter"]

    user = context.db.internal_users.find_one(
        {"_id": context.target_id}
    )
    assert user["roles"] == ["recruiter"]


@then("the role change should be recorded in the audit trail")
def step_audit(context):
    user = context.db.internal_users.find_one(
        {"_id": context.target_id}
    )

    audit = user["_audit"][-1]

    assert audit["action"] == "user.roles_updated"
    assert audit["actor_id"] == str(context.actor_id)
    assert audit["actor_type"] == "human_user"
    assert audit["occurred_at"] is not None


@when("the non-admin user attempts to assign a role")
def step_non_admin_assign(context):
    context.response = context.client.put(
        role_path(context),
        json={"roles": ["administrator"]},
        headers=context.headers,
    )


@when("the administrator assigns a role to a nonexistent user")
def step_nonexistent(context):
    context.response = context.client.put(
        f"/v1/users/{ObjectId()}/roles",
        json={"roles": ["recruiter"]},
        headers=context.headers,
    )


@when("the administrator submits an invalid role assignment")
def step_invalid_role(context):
    context.response = context.client.put(
        role_path(context),
        json={"roles": ["invalid_role"]},
        headers=context.headers,
    )


@when("an unauthenticated user attempts to assign a role")
def step_unauthenticated(context):
    context.response = context.client.put(
        f"/v1/users/{ObjectId()}/roles",
        json={"roles": ["recruiter"]},
    )
