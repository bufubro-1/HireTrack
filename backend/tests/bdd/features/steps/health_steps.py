from behave import when, then


@when("I request the API health status")
def step_request_health(context):
    context.response = context.client.get("/v1/health")


@then("the health endpoint should return HTTP 200")
def step_health_status(context):
    assert context.response.status_code == 200, (
        f"Expected 200, got {context.response.status_code}"
    )


@then("the health response should not expose database credentials")
def step_no_secrets(context):
    body = context.response.json()

    assert "status" in body
    assert "database" in body
    assert "mongodb://" not in context.response.text.lower()
    assert "mongodb+srv://" not in context.response.text.lower()