"""Synthetic HTTP coverage with captured mail; not live SES acceptance."""

import pytest
from behave import given, then, when

from tests.bdd_support import BddSettings
from tests.candidate_access_support import (
    candidate_environment,
    candidate_settings,
    candidate_view,
    exchange_code,
    request_code,
)


@given("a synthetic candidate has requested private status access")
def requested_status_access(context):
    patcher = pytest.MonkeyPatch()
    context.add_cleanup(patcher.undo)
    settings = candidate_settings(settings_class=BddSettings)
    manager = candidate_environment(patcher, settings=settings)
    client, _, sender, application_id, _ = manager.__enter__()
    context.add_cleanup(manager.__exit__, None, None, None)
    context.candidate_client = client
    context.candidate_application_id = application_id
    assert request_code(client, application_id).status_code == 202
    context.candidate_code = sender.messages[-1][1]


@when("the candidate exchanges the captured email code")
def exchange_candidate_code(context):
    response = exchange_code(
        context.candidate_client,
        context.candidate_application_id,
        context.candidate_code,
    )
    assert response.status_code == 200
    context.candidate_token = response.json()["access_token"]


@then("the candidate can read only the contracted own-status fields")
def own_status_fields(context):
    response = candidate_view(
        context.candidate_client,
        context.candidate_application_id,
        context.candidate_token,
    )
    assert response.status_code == 200
    assert set(response.json()) == {"id", "job_id", "state", "created_at", "updated_at"}
    assert response.json()["state"] == "Applied"


@then("the email code cannot be exchanged again")
def reject_code_replay(context):
    response = exchange_code(
        context.candidate_client,
        context.candidate_application_id,
        context.candidate_code,
    )
    assert response.status_code == 401


@then("the candidate token cannot read another application")
def reject_cross_application(context):
    assert (
        candidate_view(
            context.candidate_client, "0" * 24, context.candidate_token
        ).status_code
        == 404
    )


@when("the candidate submits five incorrect codes")
def exhaust_candidate_code(context):
    for _ in range(5):
        assert (
            exchange_code(
                context.candidate_client, context.candidate_application_id, "incorrect"
            ).status_code
            == 401
        )


@then("the correct email code no longer grants access")
def reject_exhausted_code(context):
    assert (
        exchange_code(
            context.candidate_client,
            context.candidate_application_id,
            context.candidate_code,
        ).status_code
        == 401
    )
