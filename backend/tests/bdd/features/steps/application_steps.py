"""UC-02 uses the same isolated storage boundary as HTTP acceptance tests."""

from unittest.mock import patch

import mongomock
from behave import given, then, when
from fastapi.testclient import TestClient

from app.main import create_app
from app.resume_processing import process_one_resume
from app.runtime_indexes import prepare_application_indexes
from tests.application_support import (
    MemoryResumeStore,
    complete,
    initiate,
    submit,
)
from tests.bdd_support import bdd_settings


def application_api(context, *, published=True):
    context.db = mongomock.MongoClient(tz_aware=True).hiretrack_applications_test
    prepare_application_indexes(context.db.applications)
    context.store = MemoryResumeStore()
    context.mongo_patcher = patch(
        "app.main.MongoClient", return_value=context.db.client
    )
    context.mongo_patcher.start()
    context.client_manager = TestClient(
        create_app(bdd_settings(), resume_store=context.store)
    )
    context.client = context.client_manager.__enter__()
    context.job_id = str(
        context.db.job_requisitions.insert_one(
            {
                "status": "published" if published else "draft",
                "title": "Synthetic opening",
            }
        ).inserted_id
    )


@given("a published job requisition exists")
def published_job(context):
    application_api(context)


@given("an unpublished job requisition exists")
def unpublished_job(context):
    application_api(context, published=False)


@when("a candidate submits valid contact details and a PDF resume")
def submit_with_resume(context):
    context.grant = submit(context.client, context.job_id).json()
    target = initiate(context.client, context.grant).json()
    context.store.put(target["object_key"])
    context.response = complete(context.client, context.grant, target)
    assert context.response.status_code == 202


@then("the application should be created in Applied state")
def applied(context):
    assert context.grant["application"]["state"] == "Applied"


@then("the PDF should be linked to the application")
def linked(context):
    assert context.db.applications.find_one()["resume"]["object_version"]


@when("a candidate attempts to apply to that job")
def attempt_apply(context):
    context.response = submit(context.client, context.job_id)


@then("the application should be rejected with HTTP {status:d}")
def rejected(context, status):
    assert context.response.status_code == status


@when("a candidate uploads a non-PDF resume")
def non_pdf(context):
    grant = submit(context.client, context.job_id).json()
    context.response = initiate(context.client, grant, content_type="text/plain")


@when("a candidate uploads a PDF exceeding the configured size limit")
def oversized(context):
    grant = submit(context.client, context.job_id).json()
    context.response = initiate(context.client, grant, size_bytes=5_000_001)


@given("an application with an accepted PDF resume exists")
def accepted(context):
    application_api(context)
    submit_with_resume(context)


@when("resume text extraction fails")
def failed_extraction(context):
    process_one_resume(context.db, context.store, lease_seconds=60, max_attempts=3)


@then("the application and resume reference should be preserved")
def preserved(context):
    doc = context.db.applications.find_one()
    assert doc["state"] == "Applied" and doc["resume"]["object_version"]


@then("a processing anomaly should be recorded")
def anomaly(context):
    doc = context.db.applications.find_one()
    assert doc["resume"]["anomaly_code"] == "PDF_CORRUPT"
    assert doc["_audit"][0]["anomaly_code"] == "PDF_CORRUPT"
