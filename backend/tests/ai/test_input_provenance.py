"""#100 phase A, slice 1: every published result records the input it was produced from.

The worker builds ``input = {object_version, job_criteria_version}`` from the verified resume object version
and the qualifications it actually used, stores it on the assessment document, and writes it to
``resume.assessment_input`` in the same fenced update that publishes ``resume.assessment_id``.
Mongomock and the mock provider; synthetic data only.
"""

import hashlib

import pytest

from app.ai.pipeline import PipelineResult
from app.ai.provenance import ASSESSMENT_INPUT_FIELDS, assessment_input, job_criteria_version
from app.ai.provider import MockProvider
from tests.application_support import application_environment
from tests.requirements.test_del0302_assessment_worker import (
    PREFERRED,
    REQUIRED,
    Clock,
    HookedProvider,
    candidate_profile,
    crash_on_publication,
    prepared,
    resume_of,
    work,
    wrapped,
)

# --- the criteria version ---------------------------------------------------------------------------------


def expected_version(required, preferred):
    """An independent restatement of the contract, section 2.2."""

    import json

    compact = json.dumps({"required": required, "preferred": preferred}, separators=(",", ":"), ensure_ascii=False)
    return "jc1-" + hashlib.sha256(compact.encode("utf-8")).hexdigest()[:16]


def test_the_criteria_version_follows_the_documented_encoding():
    assert job_criteria_version(REQUIRED, PREFERRED) == expected_version(REQUIRED, PREFERRED)
    # A pinned value, so the encoding cannot drift unnoticed.
    assert job_criteria_version(["Python experience"], ["FastAPI knowledge"]) == "jc1-" + hashlib.sha256(
        b'{"required":["Python experience"],"preferred":["FastAPI knowledge"]}'
    ).hexdigest()[:16]


def test_the_criteria_version_is_utf8_without_ascii_escaping():
    required = ["Türkçe deneyim"]
    assert job_criteria_version(required, []) == expected_version(required, [])
    escaped = "jc1-" + hashlib.sha256(b'{"required":["T\\u00fcrk\\u00e7e deneyim"],"preferred":[]}').hexdigest()[:16]
    assert job_criteria_version(required, []) != escaped


def test_the_criteria_version_has_a_fixed_shape_and_accepts_empty_lists():
    import re

    for required, preferred in ((REQUIRED, PREFERRED), ([], []), (["a"], [])):
        assert re.fullmatch(r"jc1-[0-9a-f]{16}", job_criteria_version(required, preferred))


@pytest.mark.parametrize(
    ("required", "preferred"),
    [
        (["a", "b"], ["c"]),  # the reference
        (["b", "a"], ["c"]),  # list order is preserved, so reordering changes the version
        (["a"], ["b", "c"]),  # an item moved from required to preferred
        (["c"], ["a", "b"]),  # the lists swapped
        (["a", "b", "x"], ["c"]),
        (["a", "b"], []),
    ],
)
def test_any_change_to_the_criteria_changes_the_version(required, preferred):
    reference = job_criteria_version(["a", "b"], ["c"])
    if (required, preferred) == (["a", "b"], ["c"]):
        assert job_criteria_version(required, preferred) == reference
    else:
        assert job_criteria_version(required, preferred) != reference


@pytest.mark.parametrize(
    ("required", "preferred"),
    [("text", []), ([], "text"), (None, []), ([], None), ([1], []), ([], [None]), ((), []), ([], ("a",))],
    ids=repr,
)
def test_the_criteria_version_refuses_what_is_not_two_lists_of_text(required, preferred):
    with pytest.raises(ValueError):
        job_criteria_version(required, preferred)


def test_the_assessment_input_names_exactly_two_fields():
    value = assessment_input("3HL4kqtJlcpXroDTDmJ.rmSpXd3dIeBj", REQUIRED, PREFERRED)
    assert value == {
        "object_version": "3HL4kqtJlcpXroDTDmJ.rmSpXd3dIeBj",
        "job_criteria_version": expected_version(REQUIRED, PREFERRED),
    }
    assert set(value) == set(ASSESSMENT_INPUT_FIELDS)


@pytest.mark.parametrize("version", [None, "", 5, b"v1", "x" * 1025], ids=repr)
def test_the_assessment_input_refuses_an_unusable_object_version(version):
    with pytest.raises(ValueError):
        assessment_input(version, REQUIRED, PREFERRED)


# --- the assessment document --------------------------------------------------------------------------------


def finished_result():
    return PipelineResult(
        application_id="0123456789abcdef01234567",
        run_id="0123456789abcdef0123456789abcdef",
        processing_status="completed",
        versions={"model_version": "m1", "prompt_version": "p1", "schema_version": "s1"},
    )


def test_to_persistence_stores_a_valid_input_and_omits_it_when_none_is_given():
    value = assessment_input("v1", REQUIRED, PREFERRED)
    assert finished_result().to_persistence(attempt=1, input=value)["input"] == value
    assert "input" not in finished_result().to_persistence(attempt=1)


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"object_version": "v1"},
        {"job_criteria_version": "jc1-0123456789abcdef"},
        {"object_version": "v1", "job_criteria_version": "jc1-0123456789abcdef", "extra": 1},
        {"object_version": "", "job_criteria_version": "jc1-0123456789abcdef"},
        {"object_version": "v1", "job_criteria_version": "jc2-0123456789abcdef"},
        {"object_version": "v1", "job_criteria_version": "jc1-0123456789ABCDEF"},
        {"object_version": "v1", "job_criteria_version": "jc1-0123"},
        {"object_version": 1, "job_criteria_version": "jc1-0123456789abcdef"},
        "text",
        [],
    ],
    ids=repr,
)
def test_to_persistence_refuses_a_malformed_input(bad):
    with pytest.raises(ValueError):
        finished_result().to_persistence(attempt=1, input=bad)


# --- the worker -----------------------------------------------------------------------------------------------


def test_a_published_result_records_its_input_on_the_document_and_on_the_reference(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        assert work(db, store)["committed"] is True
        resume = resume_of(db)
        stored = db.ai_assessments.find_one({"_id": resume["assessment_id"]})
        expected = {"object_version": resume["object_version"], "job_criteria_version": expected_version(REQUIRED, PREFERRED)}
        assert stored["input"] == expected
        assert resume["assessment_input"] == expected  # the application-owned, independent record


def test_the_recorded_object_version_is_the_verified_one_not_the_stores_current_one(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        _, target = prepared(client, store, db, job_id)
        verified = resume_of(db)["object_version"]
        newer = store.put(target["object_key"], b"a different object")
        assert newer != verified
        work(db, store)
        assert resume_of(db)["assessment_input"]["object_version"] == verified


def test_an_uncertain_published_result_records_its_input_too(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id, qualifications=False)
        assert work(db, store)["processing_status"] == "uncertain"
        resume = resume_of(db)
        assert resume["assessment_input"]["job_criteria_version"] == expected_version([], [])
        assert db.ai_assessments.find_one({"_id": resume["assessment_id"]})["input"] == resume["assessment_input"]


def test_the_version_describes_the_criteria_the_provider_was_actually_asked(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        edited_required, edited_preferred = ["Go experience"], ["Rust knowledge", "Docker knowledge"]
        db.job_requisitions.update_one(
            {}, {"$set": {"qualifications": {"required": edited_required, "preferred": edited_preferred}}}
        )
        work(db, store)
        stored = db.ai_assessments.find_one()
        assert stored["input"]["job_criteria_version"] == expected_version(edited_required, edited_preferred)
        asked = {item["criterion"] for item in stored["criteria"]}
        assert asked == set(edited_required + edited_preferred)


def test_criteria_edited_after_publication_never_change_the_stored_input(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        work(db, store)
        recorded = dict(resume_of(db)["assessment_input"])
        db.job_requisitions.update_one({}, {"$set": {"qualifications": {"required": ["Changed"], "preferred": []}}})
        assert resume_of(db)["assessment_input"] == recorded
        assert db.ai_assessments.find_one()["input"] == recorded
        assert recorded["job_criteria_version"] != expected_version(["Changed"], [])


def test_a_failed_run_publishes_no_input(monkeypatch):
    class Failing(MockProvider):
        def extract_profile(self, masked_text):
            raise RuntimeError("synthetic")

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)
        assert work(db, store, Failing(candidate_profile()))["processing_status"] == "failed"
        resume = resume_of(db)
        assert "assessment_id" not in resume and "assessment_input" not in resume


def test_a_crash_before_the_pointer_commit_leaves_the_input_on_the_orphan_only(monkeypatch):
    from tests.requirements.test_del0302_assessment_worker import Crash

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        with pytest.raises(Crash):
            work(wrapped(db, on_update=crash_on_publication), store, clock=Clock())
        resume = resume_of(db)
        assert "assessment_id" not in resume and "assessment_input" not in resume
        (orphan,) = list(db.ai_assessments.find({"application_id": app_id}))
        assert orphan["input"]["object_version"] == resume["object_version"]  # identifiable, still unpublished


def test_a_stale_worker_publishes_neither_the_pointer_nor_the_input_and_the_winner_does(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        clock, winner = Clock(), {}

        def take_over():
            clock.advance(61)
            winner["result"] = work(db, store, clock=clock)

        stale = work(db, store, HookedProvider(on_assess=take_over), clock)
        assert stale["committed"] is False and winner["result"]["committed"] is True
        resume = resume_of(db)
        published = db.ai_assessments.find_one({"_id": resume["assessment_id"]})
        assert published["attempt"] == 2
        assert resume["assessment_input"] == published["input"]
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 2


def test_a_run_replaced_mid_flight_publishes_no_input(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        prepared(client, store, db, job_id)

        def replace_the_run():
            db.applications.update_one({}, {"$set": {"resume.run_id": "f" * 32}})

        outcome = work(db, store, HookedProvider(on_assess=replace_the_run))
        assert outcome["committed"] is False
        resume = resume_of(db)
        assert "assessment_id" not in resume and "assessment_input" not in resume
