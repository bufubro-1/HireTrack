from behave import then


@then("the API response status should be {expected_status:d}")
def step_verify_http_status(context, expected_status):
    assert context.response is not None, (
        "No API response found. A request step must run first."
    )

    actual_status = context.response.status_code

    assert actual_status == expected_status, (
        f"Expected HTTP {expected_status}, "
        f"received HTTP {actual_status}: "
        f"{context.response.text}"
    )