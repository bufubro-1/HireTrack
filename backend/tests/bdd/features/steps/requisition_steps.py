from behave import given, when, then
from fastapi.testclient import TestClient

from app.main import create_app
from app.config import Settings


@given("the HireTrack API is available")
def step_api_available(context):
    context.app = create_app(Settings(mongodb_uri=None))
    context.client_manager = TestClient(context.app)
    context.client = context.client_manager.__enter__()
    context.response = None


@when("an unauthenticated user creates a job requisition")
def step_create_requisition(context):
    context.response = context.client.post(
        "/v1/requisitions",
        json={
            "title": "Backend Engineer",
            "description": "Build secure APIs.",
            "location": "Istanbul",
            "employment_type": "full_time",
            "required_qualifications": ["Python", "FastAPI"],
        },
    )


