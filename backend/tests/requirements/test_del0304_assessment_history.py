"""#100 phase A, slice 3: ``latest_run`` and ``last_successful`` in the assessment response (contract section 4).

The existing top-level fields keep describing the latest run exactly as before. The two additions keep a dated
published result visible next to a newer run, separate the three states of that result, represent unknown
provenance explicitly and use the same effective status as the top-level fields. Mongomock, the mock provider
and synthetic data only.
"""

import re
from datetime import timedelta

import pytest
from bson import ObjectId

from tests.application_support import application_environment, staff_headers, submit
from tests.requirements.test_del0302_assessment_worker import Clock as WorkerClock
from tests.requirements.test_del0302_assessment_worker import human_state, resume_of, work
from tests.requirements.test_del0304_reanalysis_admission import (  # noqa: F401 - fixtures and helpers
    close_run,
    doc_of,
    env,
    headers_with_roles,
    post,
)

Z = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
NEW_KEYS = {"latest_run", "last_successful"}
UNAVAILABLE = {"state": "unavailable", "unavailable_reason": "reference_mismatch"}
BODY_KEYS = {"profile", "criteria", "fit_rating"}


def assert_no_body(body):
    """The top level exposes no unverified assessment content."""

    assert not BODY_KEYS & set(body) and body["qualification_gaps"] == []


def assert_mirrors_the_top_level(body):
    """`latest_run` copies the top level's status and anomaly, which is what the #214 client requires."""

    assert body["processing_status"] == body["latest_run"]["processing_status"]
    assert body.get("anomaly_code") == body["latest_run"]["anomaly_code"]


def assert_run_status_intact(body, status="completed", anomaly=None, finished=True):
    """The latest run keeps its own status and anomaly, and the top level agrees with it (the #214 client checks)."""

    assert body["processing_status"] == status == body["latest_run"]["processing_status"]
    assert body.get("anomaly_code") == anomaly == body["latest_run"]["anomaly_code"]
    assert (body["latest_run"]["finished_at"] is not None) is finished


def z(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def read(env, headers=None):
    response = env.client.get(f"/v1/applications/{env.app_id}/assessment", headers=headers or env.headers)
    assert response.status_code == 200, response.text
    return response.json()


def top_level(body):
    return {key: value for key, value in body.items() if key not in NEW_KEYS}


def reanalyze(env, key="key-1"):
    response = post(env, key)
    assert response.status_code == 202, response.text
    return response.json()


def old_result(env):
    """The reference of the result published by the initial run (before any reanalysis)."""

    resume = resume_of(env.db)
    return env.db.ai_assessments.find_one({"_id": resume["assessment_id"]}), resume


# --- the published latest run -------------------------------------------------------------------------------------


def test_a_published_initial_run_is_both_the_latest_run_and_the_last_successful_result(env):
    body = read(env)
    record, resume = old_result(env)
    assert body["latest_run"] == {
        "run_id": resume["run_id"], "run_kind": "initial", "processing_status": "completed", "anomaly_code": None,
        "requested_at": z(resume["verified_at"]), "finished_at": z(resume["finished_at"]),
    }
    last = body["last_successful"]
    assert last["state"] == "available" and last["unavailable_reason"] is None
    assert (last["run_id"], last["is_latest"], last["processing_status"]) == (resume["run_id"], True, "completed")
    assert last["result_date"] == z(resume["finished_at"])
    assert last["provenance"] == {
        "resume_version_is_current": True, "job_criteria_is_current": True,
        "model_version": record["model_version"], "prompt_version": record["prompt_version"], "schema_version": record["schema_version"],
    }
    assert last["assessment"] == top_level(body)  # the same serializer, nothing added


def test_the_top_level_fields_are_exactly_what_they_were(env):
    before = read(env)
    assert set(before) - NEW_KEYS == {
        "application_id", "job_id", "advisory_only", "run_id", "created_at", "processing_status", "qualification_gaps",
        "uncertainty", "profile", "criteria", "fit_rating", "rating_basis", "model_version", "prompt_version", "schema_version",
    }


def test_all_dates_are_utc_rfc_3339_with_a_z(env):
    reanalyze(env)
    body = read(env)
    for text in (body["latest_run"]["requested_at"], body["last_successful"]["result_date"]):
        assert Z.fullmatch(text)
    close_run(env)
    assert Z.fullmatch(read(env)["latest_run"]["finished_at"])


# --- a newer run next to the older result --------------------------------------------------------------------------


@pytest.mark.parametrize("status", ["pending", "processing"])
def test_a_newer_pending_or_processing_run_keeps_the_dated_result_visible(env, status):
    old, old_resume = old_result(env)
    run = reanalyze(env)
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.processing_status": status}})
    body = read(env)
    assert body["run_id"] == run["run_id"] and body["processing_status"] == status
    assert not {"profile", "criteria", "fit_rating"} & set(body)  # the newer run exposes only its own metadata
    assert body["latest_run"]["run_id"] == run["run_id"] and body["latest_run"]["run_kind"] == "reanalysis"
    assert body["latest_run"]["processing_status"] == status and body["latest_run"]["finished_at"] is None
    assert body["latest_run"]["requested_at"] == z(env.clock.now)
    last = body["last_successful"]
    assert (last["state"], last["is_latest"], last["run_id"]) == ("available", False, old_resume["run_id"])
    assert last["result_date"] == z(old_resume["finished_at"])
    assert last["assessment"]["run_id"] == old_resume["run_id"] and last["assessment"]["fit_rating"] == 65


def test_a_failed_reanalysis_keeps_the_previous_result_and_its_date(env):
    _, old_resume = old_result(env)
    reanalyze(env)
    close_run(env, anomaly="PROVIDER_ERROR")
    body = read(env)
    assert body["processing_status"] == "failed" and body["latest_run"]["processing_status"] == "failed"
    assert body["latest_run"]["anomaly_code"] == "PROVIDER_ERROR" == body["anomaly_code"]
    last = body["last_successful"]
    assert last["state"] == "available" and last["is_latest"] is False and last["run_id"] == old_resume["run_id"]
    assert last["result_date"] == z(old_resume["finished_at"])


def test_a_newly_published_uncertain_result_is_selected_with_its_own_date_and_no_rating(env):
    reanalyze(env)
    env.db.job_requisitions.update_one({}, {"$unset": {"qualifications": ""}})  # no criteria: the worker publishes an uncertain result
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "uncertain"
    resume = resume_of(env.db)
    body = read(env)
    assert body["latest_run"]["processing_status"] == "uncertain" == body["processing_status"]
    last = body["last_successful"]
    assert (last["run_id"], last["is_latest"], last["processing_status"]) == (resume["run_id"], True, "uncertain")
    assert last["result_date"] == z(resume["finished_at"])
    assert "fit_rating" not in last["assessment"] and last["assessment"]["uncertainty"]
    assert last["provenance"]["job_criteria_is_current"] is True


def test_the_last_result_survives_an_emptied_display_history(env):
    _, old_resume = old_result(env)
    reanalyze(env)
    close_run(env)
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"ai_history": []}})
    last = read(env)["last_successful"]
    assert last["state"] == "available" and last["run_id"] == old_resume["run_id"]


def test_the_active_published_run_wins_over_an_older_last_result(env):
    reanalyze(env)
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "completed"
    resume = resume_of(env.db)
    last = read(env)["last_successful"]
    assert last["run_id"] == resume["run_id"] and last["is_latest"] is True
    assert doc_of(env)["ai_last_result"]["run_id"] != resume["run_id"]


# --- the effective status is one status --------------------------------------------------------------------------


def test_every_status_field_carries_the_same_effective_status(env):
    record, _ = old_result(env)
    # Stored as completed, but every criterion is unknown: the serializer shows uncertain / LOW_CONFIDENCE.
    unknown = [{**criterion, "result": "unknown", "evidence_refs": []} for criterion in record["criteria"]]
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"criteria": unknown}})
    body = read(env)
    assert body["processing_status"] == "uncertain" and body["anomaly_code"] == "LOW_CONFIDENCE"
    assert body["latest_run"]["processing_status"] == "uncertain" and body["latest_run"]["anomaly_code"] == "LOW_CONFIDENCE"
    last = body["last_successful"]
    assert last["processing_status"] == "uncertain" == last["assessment"]["processing_status"]
    assert last["is_latest"] is True


# --- provenance ---------------------------------------------------------------------------------------------------------


def test_a_result_without_any_recorded_input_has_unknown_provenance(env):
    record, _ = old_result(env)
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$unset": {"input": ""}})
    env.db.applications.update_one({"_id": env.app_id}, {"$unset": {"resume.assessment_input": ""}})
    last = read(env)["last_successful"]
    assert last["state"] == "available"
    assert last["provenance"]["resume_version_is_current"] is None and last["provenance"]["job_criteria_is_current"] is None


def test_the_flags_follow_the_current_resume_and_criteria_not_the_stored_input(env):
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.object_version": "a-newer-object-version"}})
    last = read(env)["last_successful"]
    assert (last["provenance"]["resume_version_is_current"], last["provenance"]["job_criteria_is_current"]) == (False, True)
    env.db.job_requisitions.update_one({}, {"$set": {"qualifications": {"required": ["Changed"], "preferred": []}}})
    last = read(env)["last_successful"]
    assert last["state"] == "available"  # a verified older input stays available
    assert (last["provenance"]["resume_version_is_current"], last["provenance"]["job_criteria_is_current"]) == (False, False)


def test_an_unresolvable_current_criteria_make_only_that_flag_unknown(env):
    env.db.job_requisitions.delete_many({})
    last = read(env)["last_successful"]
    assert last["state"] == "available"
    assert (last["provenance"]["resume_version_is_current"], last["provenance"]["job_criteria_is_current"]) == (True, None)


# --- an input that does not match its reference ----------------------------------------------------------------


def input_of(env):
    record, resume = old_result(env)
    return record, dict(resume["assessment_input"])


@pytest.mark.parametrize(
    "change",
    [
        ("record", {"object_version": "other"}),
        ("record", {"job_criteria_version": "jc1-ffffffffffffffff"}),
        ("reference", {"object_version": "other"}),
        ("reference", {"job_criteria_version": "jc1-ffffffffffffffff"}),
        ("record-drop", None),
        ("reference-drop", None),
        ("record-shape", {"object_version": "v"}),
        ("record-shape", "text"),
        ("reference-shape", {"job_criteria_version": "jc1-ffffffffffffffff"}),
        ("record-extra", {"surprise": 1}),
        ("reference-extra", {"surprise": 1}),
    ],
    ids=repr,
)
def test_an_input_that_differs_is_missing_on_one_side_or_malformed_makes_the_result_unavailable(env, change):
    kind, value = change
    record, expected = input_of(env)
    latest_before = read(env)["latest_run"]
    if kind == "record":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"input": {**expected, **value}}})
    elif kind == "reference":
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.assessment_input": {**expected, **value}}})
    elif kind == "record-drop":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$unset": {"input": ""}})
    elif kind == "reference-drop":
        env.db.applications.update_one({"_id": env.app_id}, {"$unset": {"resume.assessment_input": ""}})
    elif kind == "record-shape":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"input": value}})
    elif kind == "reference-shape":
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.assessment_input": value}})
    elif kind == "record-extra":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"input": {**expected, **value}}})
    else:
        env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.assessment_input": {**expected, **value}}})
    body = read(env)
    assert body["last_successful"] == UNAVAILABLE  # no body, no flags
    assert body["latest_run"] == latest_before  # the run's own status is untouched
    assert_no_body(body)  # the unverified content is not exposed at the top level either
    assert_run_status_intact(body)


def test_the_archived_reference_input_is_checked_for_the_previous_result_too(env):
    reanalyze(env)
    assert doc_of(env)["ai_last_result"]["input"]
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"ai_last_result.input.object_version": "other"}})
    body = read(env)
    assert body["last_successful"] == UNAVAILABLE
    assert body["latest_run"]["processing_status"] == "pending"


# --- no result and an unusable result ---------------------------------------------------------------------------


def test_no_published_result_is_none_not_unavailable(env):
    env.db.applications.update_one(
        {"_id": env.app_id},
        {"$set": {"resume.processing_status": "failed", "resume.anomaly_code": "PDF_CORRUPT"},
         "$unset": {"resume.assessment_id": "", "resume.assessment_input": ""}},
    )
    body = read(env)
    assert body["last_successful"] == {"state": "none", "unavailable_reason": None}
    assert body["latest_run"]["processing_status"] == "failed" and body["latest_run"]["anomaly_code"] == "PDF_CORRUPT"


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("missing", "reference_missing"),
        ("other-run", "reference_mismatch"),
        ("other-application", "reference_mismatch"),
        ("not-published-status", "reference_mismatch"),
        ("no-publication-date", "reference_mismatch"),
        ("schema", "schema_mismatch"),
    ],
)
def test_an_unusable_reference_names_its_reason_and_never_falls_back(env, change, reason):
    record, _ = old_result(env)
    if change == "missing":
        env.db.ai_assessments.delete_one({"_id": record["_id"]})
    elif change == "other-run":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"run_id": "f" * 32}})
    elif change == "other-application":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"application_id": ObjectId()}})
    elif change == "not-published-status":
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"processing_status": "failed"}})
    elif change == "no-publication-date":
        env.db.applications.update_one({"_id": env.app_id}, {"$unset": {"resume.finished_at": ""}})
    else:
        env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$unset": {"created_at": ""}})
    if change not in {"missing", "no-publication-date"}:
        # A newer, valid document for the same application must never be picked up instead.
        env.db.ai_assessments.insert_one({**record, "_id": ObjectId(), "created_at": env.clock.now + timedelta(hours=1)})
    body = read(env)
    assert body["last_successful"] == {"state": "unavailable", "unavailable_reason": reason}
    assert "assessment" not in body["last_successful"] and "provenance" not in body["last_successful"]
    assert_mirrors_the_top_level(body)
    if change == "no-publication-date":
        # Only the date for `result_date` is missing: the verified top-level content is still shown.
        assert BODY_KEYS <= set(body) and body["latest_run"]["finished_at"] is None
    else:
        assert_no_body(body)


def test_an_invalid_previous_result_does_not_change_the_status_of_a_newer_run(env):
    record, _ = old_result(env)
    reanalyze(env)
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.processing_status": "processing"}})
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$unset": {"created_at": ""}})
    body = read(env)
    assert body["last_successful"] == {"state": "unavailable", "unavailable_reason": "schema_mismatch"}
    assert body["latest_run"]["processing_status"] == "processing" and body["processing_status"] == "processing"
    assert body["latest_run"]["anomaly_code"] is None  # the previous result's problem is not the run's anomaly


def test_a_malformed_last_result_reference_is_unavailable_not_none(env):
    reanalyze(env)
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"ai_last_result": "text"}})
    assert read(env)["last_successful"] == UNAVAILABLE


# --- reads, roles and the audit ------------------------------------------------------------------------------------


def test_every_read_is_audited_once_and_changes_no_human_state(env):
    before = human_state(env.db)

    def views():
        return [e for e in doc_of(env).get("_audit", []) if e["action"] == "ai.assessment.viewed"]

    read(env)
    assert len(views()) == 1
    read(env)
    assert len(views()) == 2
    assert human_state(env.db) == before


def test_the_other_staff_readers_get_the_same_additions(env):
    for roles in (["hiring_manager"], ["administrator"]):
        response = env.client.get(f"/v1/applications/{env.app_id}/assessment", headers=headers_with_roles(env.db, roles))
        assert response.status_code == 200 and NEW_KEYS <= set(response.json())


# --- the OpenAPI contract ------------------------------------------------------------------------------------------


def test_the_response_matches_the_openapi_schema_in_every_state(env):
    from tests.test_schema_validation import validate_payload

    validate_payload(read(env), "Assessment")
    reanalyze(env)
    validate_payload(read(env), "Assessment")
    close_run(env)
    validate_payload(read(env), "Assessment")
    env.db.ai_assessments.update_one({}, {"$set": {"input": {"object_version": "x"}}})
    validate_payload(read(env), "Assessment")  # the unavailable shape


def test_an_application_before_resume_verification_has_no_run_and_no_result_in_the_response(env):
    headers, _ = staff_headers(env.db)
    created = submit(env.client, env.db.job_requisitions.find_one()["_id"].__str__()).json()
    application_id = created["application"]["id"]
    body = env.client.get(f"/v1/applications/{application_id}/assessment", headers=headers).json()
    assert body["run_id"] == "not-started" and body["processing_status"] == "pending"
    assert body["latest_run"] is None
    assert body["last_successful"] == {"state": "none", "unavailable_reason": None}
    from tests.test_schema_validation import validate_payload

    validate_payload(body, "Assessment")


# --- the selector ignores a pointer that does not belong to a published run ------------------------------------


def test_a_leftover_pointer_on_an_unpublished_active_run_is_not_selected(env):
    _, old_resume = old_result(env)
    reanalyze(env)
    # An inconsistent record: the new run is failed yet still names a document. Only a published run's pointer counts.
    env.db.applications.update_one(
        {"_id": env.app_id}, {"$set": {"resume.processing_status": "failed", "resume.assessment_id": ObjectId()}}
    )
    last = read(env)["last_successful"]
    assert last["state"] == "available" and last["run_id"] == old_resume["run_id"]  # the archived result, not the leftover


@pytest.mark.parametrize("pointer", ["text", 5, None, ["x"]], ids=repr)
def test_a_malformed_pointer_on_a_published_run_is_unavailable_not_none(env, pointer):
    env.db.applications.update_one({"_id": env.app_id}, {"$set": {"resume.assessment_id": pointer}})
    body = read(env)
    assert body["last_successful"] == UNAVAILABLE
    assert_no_body(body)
    assert_mirrors_the_top_level(body)  # an invalid pointer keeps the existing top level (unpublished: pending)
    assert body["processing_status"] == "pending" and body["uncertainty"] == "Assessment is not yet available."


@pytest.mark.parametrize("status", ["failed", "pending", "processing"])
def test_a_published_document_whose_stored_status_is_not_completed_or_uncertain_is_unavailable(env, status):
    record, _ = old_result(env)
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"processing_status": status}})
    assert read(env)["last_successful"] == UNAVAILABLE


# --- the active run's own published result is unavailable (review of #217) ---------------------------------------------


def test_a_published_active_run_whose_document_is_gone_keeps_the_existing_top_level_and_latest_run_mirrors_it(env):
    record, _ = old_result(env)
    env.db.ai_assessments.delete_one({"_id": record["_id"]})
    body = read(env)
    assert_no_body(body)
    assert body["last_successful"] == {"state": "unavailable", "unavailable_reason": "reference_missing"}
    assert_mirrors_the_top_level(body)
    assert body["processing_status"] == "pending"  # the pointer-only rule: no readable document, no published result


def test_an_invalid_active_document_keeps_the_existing_schema_failure_and_latest_run_mirrors_it(env):
    record, _ = old_result(env)
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$unset": {"created_at": ""}})
    body = read(env)
    assert_no_body(body)
    assert body["last_successful"] == {"state": "unavailable", "unavailable_reason": "schema_mismatch"}
    assert_mirrors_the_top_level(body)
    assert (body["processing_status"], body["anomaly_code"]) == ("failed", "SCHEMA_MISMATCH")


def test_an_active_input_mismatch_on_an_uncertain_run_keeps_its_status_and_its_own_anomaly(env):
    reanalyze(env)
    env.db.job_requisitions.update_one({}, {"$unset": {"qualifications": ""}})
    assert work(env.db, env.store, clock=WorkerClock())["processing_status"] == "uncertain"
    resume = resume_of(env.db)
    assert resume["anomaly_code"] == "LOW_CONFIDENCE"
    env.db.ai_assessments.update_one({"_id": resume["assessment_id"]}, {"$set": {"input.object_version": "other"}})
    body = read(env)
    assert_no_body(body)
    assert_run_status_intact(body, status="uncertain", anomaly="LOW_CONFIDENCE")
    assert body["last_successful"] == UNAVAILABLE


def test_an_active_input_mismatch_exposes_no_content_at_the_top_level(env):
    record, expected = input_of(env)
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"input.object_version": "someone-else"}})
    body = read(env)
    assert_no_body(body)
    assert "FastAPI" not in repr(body) and "python" not in repr(body["last_successful"])
    assert_run_status_intact(body)
    assert body["uncertainty"] == "The published assessment could not be verified."  # a fixed sentence, no content


def test_a_verified_active_run_still_exposes_its_content_at_the_top_level(env):
    body = read(env)
    assert BODY_KEYS <= set(body) and body["fit_rating"] == 65
    assert_run_status_intact(body)


def test_a_legacy_active_run_without_recorded_input_still_exposes_its_content(env):
    record, _ = old_result(env)
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$unset": {"input": ""}})
    env.db.applications.update_one({"_id": env.app_id}, {"$unset": {"resume.assessment_input": ""}})
    body = read(env)
    assert BODY_KEYS <= set(body)
    assert_run_status_intact(body)


def test_the_previous_results_problem_never_changes_a_newer_runs_top_level(env):
    record, _ = old_result(env)
    reanalyze(env)
    env.db.ai_assessments.delete_one({"_id": record["_id"]})
    body = read(env)
    assert body["last_successful"]["unavailable_reason"] == "reference_missing"
    assert body["processing_status"] == "pending" == body["latest_run"]["processing_status"]
    assert body["latest_run"]["finished_at"] is None


def test_a_document_of_another_run_keeps_the_existing_top_level_even_when_its_input_differs(env):
    record, _ = old_result(env)
    env.db.ai_assessments.update_one({"_id": record["_id"]}, {"$set": {"run_id": "f" * 32, "input.object_version": "other"}})
    body = read(env)
    assert_no_body(body)
    assert body["processing_status"] == "pending" and body["uncertainty"] == "Assessment is not yet available."
    assert_mirrors_the_top_level(body)
    assert body["last_successful"] == UNAVAILABLE
