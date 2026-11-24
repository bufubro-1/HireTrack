"""KAA-05 / #146: the read-only inventory of stored AI assessments, on scenarios the worker really leaves.

Mongomock and the mock provider; synthetic data only. The scenarios are built through the real worker
(tests/ai/orphan_fixtures.py), so the classes are checked against what a crash, a stale worker, a slow
insert or a lost reply actually leaves behind, not against hand-written documents.
"""

import re
from datetime import timedelta

import pytest
from bson import ObjectId
from bson.errors import InvalidId

from app.ai.assessment_inventory import (
    DEFAULT_SETTLE_SECONDS,
    KNOWN_HISTORY_FIELDS,
    KNOWN_LAST_RESULT_FIELDS,
    KNOWN_RESUME_FIELDS,
    ORPHANS,
    Classification as C,
    UnreadableReferences,
    classify_assessment,
    inventory_assessments,
)
from tests.ai import orphan_fixtures as fixtures
from tests.application_support import application_environment
from tests.requirements.test_del0302_assessment_worker import NOW


def classes(report, application_id):
    return {item.attempt: item.classification for item in report.items if item.application_id == str(application_id)}


# --- every scenario the worker can leave behind ---------------------------------------------------


@pytest.mark.parametrize("build", fixtures.ALL, ids=lambda build: build.__name__)
def test_each_scenario_is_classified_as_expected(monkeypatch, build):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = build(client, db, store, job_id)
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert classes(report, scenario.application_id) == scenario.expected, scenario.name


def test_several_applications_do_not_bleed_into_each_other(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        built = [
            build(client, db, store, job_id)
            for build in (
                fixtures.published,
                fixtures.crashed_then_retried,
                fixtures.stale_worker_overtaken,
                fixtures.application_deleted,
                fixtures.replaced_run_without_history,
            )
        ]
        report = inventory_assessments(db, now=NOW + timedelta(seconds=500), settle_seconds=0)
        for scenario in built:
            assert classes(report, scenario.application_id) == scenario.expected, scenario.name
        assert sum(report.counts().values()) == len(report.items) == 1 + 2 + 2 + 1 + 1
        assert report.counts() == {
            "referenced": 3, "orphan_superseded": 2, "orphan_application_missing": 1, "orphan_replaced_run": 1,
        }


def test_only_unreferenced_documents_that_are_not_in_flight_are_candidates(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        for build in (fixtures.published, fixtures.crashed_while_the_lease_is_live, fixtures.crashed_then_retried,
                      fixtures.legacy_document_without_an_attempt):
            build(client, db, store, job_id)
        report = inventory_assessments(db, now=NOW, settle_seconds=0)
        assert {item.classification for item in report.candidates()} <= ORPHANS
        held = {item.classification for item in report.items} - ORPHANS
        assert {C.REFERENCED, C.IN_FLIGHT, C.UNKNOWN} <= held
        assert all(item.classification in ORPHANS for item in report.candidates())


def test_the_report_is_deterministic(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        fixtures.crashed_then_retried(client, db, store, job_id)
        fixtures.stale_worker_overtaken(client, db, store, job_id)
        first = inventory_assessments(db, now=NOW + timedelta(seconds=500), settle_seconds=0)
        second = inventory_assessments(db, now=NOW + timedelta(seconds=500), settle_seconds=0)
        assert first == second
        assert [item.assessment_id for item in first.items] == sorted(item.assessment_id for item in first.items)


# --- it only reads --------------------------------------------------------------------------------


class ReadOnly:
    """Raises on anything that could change a collection."""

    WRITES = {
        "insert_one", "insert_many", "update_one", "update_many", "replace_one", "delete_one", "delete_many",
        "find_one_and_update", "find_one_and_delete", "find_one_and_replace", "bulk_write", "drop",
        "create_index", "create_indexes", "drop_index", "rename", "aggregate",
    }

    def __init__(self, collection):
        self._collection = collection

    def __getattr__(self, name):
        assert name not in self.WRITES, f"the inventory called {name}"
        return getattr(self._collection, name)


def read_only(db):
    from types import SimpleNamespace

    return SimpleNamespace(applications=ReadOnly(db.applications), ai_assessments=ReadOnly(db.ai_assessments))


def test_the_inventory_and_the_recheck_never_write(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_then_retried(client, db, store, job_id)
        before = (list(db.applications.find()), list(db.ai_assessments.find()))
        guarded = read_only(db)
        report = inventory_assessments(guarded, now=scenario.now, settle_seconds=0)
        for item in report.items:
            classify_assessment(guarded, ObjectId(item.assessment_id), now=scenario.now, settle_seconds=0)
        assert (list(db.applications.find()), list(db.ai_assessments.find())) == before


def test_the_report_carries_identifiers_attempts_and_fixed_phrases_only(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.stale_worker_overtaken(client, db, store, job_id)
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        text = repr(report)
        for forbidden in ("synthetic-unpublished", "python", "fastapi", "criteria", "profile", "model_version",
                          "prompt_version", "Synthetic Candidate", "object_key", "sha256"):
            assert forbidden not in text, forbidden
        phrases = {item.reason for item in report.items}
        assert phrases <= {
            "an application pointer names it", "another attempt of this run is published",
        }
        assert {type(getattr(item, name)).__name__ for item in report.items for name in ("attempt",)} == {"int"}


# --- the settle window and the in-flight hold -----------------------------------------------------


def test_a_just_created_document_is_held_until_the_settle_window_has_passed(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)  # created at NOW, now = NOW + 61 s
        assert classes(inventory_assessments(db, now=scenario.now, settle_seconds=DEFAULT_SETTLE_SECONDS),
                       scenario.application_id) == {1: C.ORPHAN_UNPUBLISHED}  # 61 s old: settled
        assert classes(inventory_assessments(db, now=scenario.now, settle_seconds=120),
                       scenario.application_id) == {1: C.RECENT}
        assert classes(inventory_assessments(db, now=scenario.now, settle_seconds=61),
                       scenario.application_id) == {1: C.ORPHAN_UNPUBLISHED}  # exactly 61 s: not newer than the window


def test_a_recent_document_of_a_deleted_application_is_also_held(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.application_deleted(client, db, store, job_id)
        assert classes(inventory_assessments(db, now=scenario.now, settle_seconds=120),
                       scenario.application_id) == {1: C.RECENT}


def test_a_referenced_document_is_never_held_back_as_recent(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        assert classes(inventory_assessments(db, now=scenario.now, settle_seconds=10_000),
                       scenario.application_id) == {1: C.REFERENCED}


def test_a_live_lease_holds_only_the_attempt_that_owns_it(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_while_the_lease_is_live(client, db, store, job_id)
        expired = scenario.now + timedelta(seconds=61)
        assert classes(inventory_assessments(db, now=scenario.now, settle_seconds=0), scenario.application_id) == {1: C.IN_FLIGHT}
        assert classes(inventory_assessments(db, now=expired, settle_seconds=0), scenario.application_id) == {1: C.ORPHAN_UNPUBLISHED}
        exactly_at_expiry = scenario.now + timedelta(seconds=60)
        assert classes(inventory_assessments(db, now=exactly_at_expiry, settle_seconds=0),
                       scenario.application_id) == {1: C.ORPHAN_UNPUBLISHED}  # the lease is over at the instant


# --- shapes it will not judge ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "change",
    [
        {"$unset": {"attempt": ""}},
        {"$set": {"attempt": 0}},
        {"$set": {"attempt": "2"}},
        {"$set": {"attempt": True}},
        {"$set": {"attempt": 1.0}},
        {"$unset": {"run_id": ""}},
        {"$set": {"run_id": ""}},
        {"$set": {"run_id": "x" * 129}},
        {"$set": {"run_id": 12}},
        {"$set": {"application_id": "not-an-object-id"}},
        {"$unset": {"application_id": ""}},
    ],
    ids=lambda change: str(change).replace(" ", ""),
)
def test_a_document_that_does_not_have_the_expected_shape_is_unknown_never_a_candidate(monkeypatch, change):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        db.ai_assessments.update_one({}, change)
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        (item,) = report.items
        assert item.classification is C.UNKNOWN and report.candidates() == ()


@pytest.mark.parametrize(
    "run_id",
    ["Synthetic Person, synthetic note", "F" * 32, "f" * 31, "f" * 33, "f" * 32 + "\n", "f" * 31 + "g"],
)
def test_a_run_id_outside_the_issued_format_never_reaches_the_report(monkeypatch, run_id):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        db.ai_assessments.update_one({}, {"$set": {"run_id": run_id}})
        scan, recheck = both_entry_points(db, scenario)
        for item in (scan, recheck):
            assert item.classification is C.UNKNOWN
            assert item.run_id is None
            assert run_id not in repr(item)


def test_an_application_without_a_run_record_leaves_its_documents_unknown(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        db.applications.update_one({"_id": scenario.application_id}, {"$unset": {"resume": ""}})
        (item,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).items
        assert item.classification is C.UNKNOWN


def test_an_attempt_ahead_of_the_applications_claim_counter_is_unknown(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        db.ai_assessments.update_one({}, {"$set": {"attempt": 5}})
        (item,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).items
        assert item.classification is C.UNKNOWN


# --- it fails closed on references it cannot read ----------------------------------------------------


def test_an_unknown_resume_field_stops_the_scan_and_names_only_the_field(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"resume.previous_assessment_id": ObjectId()}})
        with pytest.raises(UnreadableReferences) as caught:
            inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert str(caught.value) == "unknown resume fields (1)"  # a count, never the data-controlled key


def test_every_known_resume_field_is_one_the_application_code_writes():
    assert {"assessment_id", "run_id", "attempt", "lease_id", "lease_expires_at"} <= KNOWN_RESUME_FIELDS


@pytest.mark.parametrize(
    "history",
    ["not-a-list", [None], [{"assessment_id": ObjectId()}], [{"run_id": "r", "assessment_id": "text"}], [{"run_id": 5}]],
    ids=["not a list", "null entry", "no run id", "text pointer", "numeric run id"],
)
def test_a_malformed_history_stops_the_scan(monkeypatch, history):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"ai_history": history}})
        with pytest.raises(UnreadableReferences, match="malformed ai_history"):
            inventory_assessments(db, now=scenario.now, settle_seconds=0)


def test_a_malformed_pointer_stops_the_scan(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"resume.assessment_id": "text"}})
        with pytest.raises(UnreadableReferences, match="malformed resume.assessment_id"):
            inventory_assessments(db, now=scenario.now, settle_seconds=0)


def test_a_dangling_published_pointer_holds_the_remaining_assessment(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        missing = ObjectId()
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"resume.assessment_id": missing}})
        scan, recheck = both_entry_points(db, scenario)
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert report.dangling == ((str(scenario.application_id), str(missing)),)
        assert scan.classification is recheck.classification is C.UNKNOWN
        assert not report.candidates()


@pytest.mark.parametrize(
    "changes",
    [
        {"$unset": {"resume.assessment_id": ""}},
        {"$set": {"resume.processing_status": "uncertain", "resume.assessment_id": None}},
    ],
)
def test_a_published_run_with_no_pointer_holds_the_assessment(monkeypatch, changes):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        db.applications.update_one({"_id": scenario.application_id}, changes)
        scan, recheck = both_entry_points(db, scenario)
        assert scan.classification is recheck.classification is C.UNKNOWN


@pytest.mark.parametrize(
    "changes",
    [
        {"run_id": "f" * 32},
        {"application_id": ObjectId("000000000000000000000001")},
        {"attempt": 1},
        {"attempt": 3},
        {"attempt": None},
    ],
)
def test_a_published_pointer_must_name_a_matching_later_attempt(monkeypatch, changes):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_then_retried(client, db, store, job_id)
        active = fixtures.resume_of(db, scenario.application_id)
        db.ai_assessments.update_one({"_id": active["assessment_id"]}, {"$set": changes})
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        earlier = next(item for item in report.items if item.assessment_id != str(active["assessment_id"]))
        recheck = classify_assessment(db, ObjectId(earlier.assessment_id), now=scenario.now, settle_seconds=0)
        assert earlier.classification is recheck.classification is C.UNKNOWN
        assert not report.candidates()


@pytest.mark.parametrize(
    "changes",
    [
        {"$set": {"resume.run_id": ""}},
        {"$set": {"resume.run_id": "r" * 129}},
        {"$unset": {"resume.processing_status": ""}},
        {"$set": {"resume.processing_status": "invalid"}},
        {"$set": {"resume.processing_status": ["processing"]}},
    ],
)
def test_unverified_run_or_claim_metadata_holds_the_assessment(monkeypatch, changes):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_while_the_lease_is_live(client, db, store, job_id)
        db.applications.update_one({"_id": scenario.application_id}, changes)
        scan, recheck = both_entry_points(db, scenario)
        assert scan.classification is recheck.classification is C.UNKNOWN


# --- the re-check immediately before an action ----------------------------------------------------------


def test_the_recheck_agrees_with_the_inventory(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_then_retried(client, db, store, job_id)
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        for item in report.items:
            again = classify_assessment(db, item.assessment_id, now=scenario.now, settle_seconds=0)
            assert again == item


def test_the_recheck_rejects_an_invalid_assessment_id(monkeypatch):
    with application_environment(monkeypatch) as (_, db, _, _, _):
        with pytest.raises(InvalidId):
            classify_assessment(db, "not-an-assessment-id", now=NOW)


def test_a_string_document_id_is_not_a_cleanup_candidate(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        document = db.ai_assessments.find_one({"application_id": scenario.application_id})
        db.ai_assessments.insert_one({**document, "_id": str(document["_id"])})
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert {item.classification for item in report.items} == {C.UNKNOWN, C.ORPHAN_UNPUBLISHED}
        assert len(report.candidates()) == 1


def test_an_embedded_document_id_does_not_abort_the_inventory(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        document = db.ai_assessments.find_one({"application_id": scenario.application_id})
        db.ai_assessments.insert_one({**document, "_id": {"legacy": "synthetic private value"}})

        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)

        assert len(report.items) == 2
        (unknown,) = [item for item in report.items if item.classification is C.UNKNOWN]
        assert "synthetic private value" not in repr(unknown)
        (candidate,) = report.candidates()
        assert candidate.assessment_id == str(document["_id"])
        assert classify_assessment(db, candidate.assessment_id, now=scenario.now, settle_seconds=0) == candidate


def test_the_recheck_notices_that_a_candidate_became_referenced(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (candidate,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()
        db.applications.update_one(
            {"_id": scenario.application_id}, {"$set": {"resume.assessment_id": ObjectId(candidate.assessment_id)}}
        )
        again = classify_assessment(db, ObjectId(candidate.assessment_id), now=scenario.now, settle_seconds=0)
        assert again.classification is C.REFERENCED  # a stale candidate list must not delete it


def test_the_recheck_notices_a_new_claim_and_a_gone_document(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (candidate,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()
        ident = ObjectId(candidate.assessment_id)
        db.applications.update_one(  # a worker reclaimed the job meanwhile: attempt 1 is again in flight
            {"_id": scenario.application_id},
            {"$set": {"resume.processing_status": "processing", "resume.lease_expires_at": scenario.now + timedelta(seconds=30)}},
        )
        assert classify_assessment(db, ident, now=scenario.now, settle_seconds=0).classification is C.IN_FLIGHT
        db.ai_assessments.delete_one({"_id": ident})
        assert classify_assessment(db, ident, now=scenario.now, settle_seconds=0) is None


def test_the_recheck_fails_closed_like_the_scan(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (candidate,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"resume.surprise": 1}})
        with pytest.raises(UnreadableReferences):
            classify_assessment(db, ObjectId(candidate.assessment_id), now=scenario.now, settle_seconds=0)


def test_an_unknown_field_on_any_one_application_stops_the_scan_even_if_later_ones_are_clean(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        first = fixtures.published(client, db, store, job_id)
        fixtures.published(client, db, store, job_id)
        fixtures.published(client, db, store, job_id)
        db.applications.update_one({"_id": first.application_id}, {"$set": {"resume.surprise": 1}})
        with pytest.raises(UnreadableReferences, match=r"unknown resume fields \(1\)"):
            inventory_assessments(db, now=NOW, settle_seconds=0)


def test_unknown_fields_on_several_applications_are_all_counted(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        one = fixtures.published(client, db, store, job_id)
        two = fixtures.published(client, db, store, job_id)
        db.applications.update_one({"_id": one.application_id}, {"$set": {"resume.zeta": 1}})
        db.applications.update_one({"_id": two.application_id}, {"$set": {"resume.alpha": 1}})
        with pytest.raises(UnreadableReferences) as caught:
            inventory_assessments(db, now=NOW, settle_seconds=0)
        assert str(caught.value) == "unknown resume fields (2)"


def test_a_dead_attempt_is_an_orphan_even_while_a_newer_claim_holds_a_live_lease(monkeypatch):
    """Attempt 1 crashed; a worker has since claimed attempt 2 and is still running. Only attempt 2 is in flight."""

    from app.resume_processing import claim_resume_job

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)  # attempt 1, lease over
        claimed = claim_resume_job(
            db, lease_seconds=60, max_attempts=3, application_id=scenario.application_id, clock=lambda: scenario.now
        )
        assert claimed is not None and claimed[0]["resume"]["attempt"] == 2  # attempt 2 holds a live lease
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert classes(report, scenario.application_id) == {1: C.ORPHAN_UNPUBLISHED}


# --- review of #187: references held by other applications, unknown history fields, unknown age ----------


def both_entry_points(db, scenario, now=None, settle_seconds=0):
    """The inventory's item and the re-check's item for the single document of a scenario."""

    now = now or scenario.now
    (item,) = [i for i in inventory_assessments(db, now=now, settle_seconds=settle_seconds).items
               if i.application_id == str(scenario.application_id)]
    again = classify_assessment(db, ObjectId(item.assessment_id), now=now, settle_seconds=settle_seconds)
    return item, again


def test_a_pointer_held_by_another_application_protects_the_document_and_is_reported(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        owner = fixtures.crashed_and_never_retried(client, db, store, job_id)
        holder = fixtures.published(client, db, store, job_id)
        (candidate,) = [i for i in inventory_assessments(db, now=owner.now, settle_seconds=0).candidates()
                        if i.application_id == str(owner.application_id)]
        db.applications.update_one(
            {"_id": holder.application_id}, {"$set": {"resume.assessment_id": ObjectId(candidate.assessment_id)}}
        )
        report = inventory_assessments(db, now=owner.now, settle_seconds=0)
        item, again = both_entry_points(db, owner)
        assert item.classification is C.UNKNOWN and again == item
        assert item.classification not in ORPHANS
        assert candidate.assessment_id not in {c.assessment_id for c in report.candidates()}
        assert report.cross_references == ((str(holder.application_id), candidate.assessment_id),)
        assert "points" in item.reason


def test_a_history_entry_of_another_application_protects_the_document_too(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        owner = fixtures.crashed_and_never_retried(client, db, store, job_id)
        holder = fixtures.published(client, db, store, job_id)
        (candidate,) = [i for i in inventory_assessments(db, now=owner.now, settle_seconds=0).candidates()
                        if i.application_id == str(owner.application_id)]
        db.applications.update_one(
            {"_id": holder.application_id},
            {"$set": {"ai_history": [{"run_id": "r-old", "assessment_id": ObjectId(candidate.assessment_id)}]}},
        )
        item, again = both_entry_points(db, owner)
        assert item.classification is C.UNKNOWN and again == item


def test_a_pointer_from_another_application_protects_a_document_whose_own_application_is_gone(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        gone = fixtures.application_deleted(client, db, store, job_id)
        holder = fixtures.published(client, db, store, job_id)
        (candidate,) = [i for i in inventory_assessments(db, now=gone.now, settle_seconds=0).candidates()
                        if i.application_id == str(gone.application_id)]
        db.applications.update_one(
            {"_id": holder.application_id}, {"$set": {"resume.assessment_id": ObjectId(candidate.assessment_id)}}
        )
        item, again = both_entry_points(db, gone)
        assert item.classification is C.UNKNOWN and again == item


def test_the_owners_own_pointer_still_wins_and_nothing_is_reported_for_it(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        report = inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert report.cross_references == ()
        assert {i.classification for i in report.items} == {C.REFERENCED}


def test_a_history_entry_with_an_unknown_field_stops_the_scan_and_names_only_the_field(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (candidate,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()
        db.applications.update_one(
            {"_id": scenario.application_id},
            {"$set": {"ai_history": [{"run_id": "r-old", "previous_assessment": ObjectId(candidate.assessment_id)}]}},
        )
        with pytest.raises(UnreadableReferences) as caught:
            inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert str(caught.value) == "unknown ai_history fields (1)"
        with pytest.raises(UnreadableReferences, match="unknown ai_history fields"):
            classify_assessment(db, ObjectId(candidate.assessment_id), now=scenario.now, settle_seconds=0)


def test_every_documented_history_field_is_accepted_and_its_pointer_is_honoured(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (candidate,) = inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()
        entry = {field: None for field in KNOWN_HISTORY_FIELDS}
        entry.update(run_id="r-old", assessment_id=ObjectId(candidate.assessment_id))
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"ai_history": [entry]}})
        item, again = both_entry_points(db, scenario)
        assert item.classification is C.REFERENCED and again == item
    assert {"run_id", "assessment_id", "run_kind", "processing_status"} <= KNOWN_HISTORY_FIELDS


@pytest.mark.parametrize("age", ["missing", None, "yesterday", 5, 1.5], ids=repr)
@pytest.mark.parametrize("settle_seconds", [0, 60])
def test_a_document_whose_age_cannot_be_determined_is_held_in_both_entry_points(monkeypatch, age, settle_seconds):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        change = {"$unset": {"created_at": ""}} if age == "missing" else {"$set": {"created_at": age}}
        db.ai_assessments.update_one({"application_id": scenario.application_id}, change)
        item, again = both_entry_points(db, scenario, settle_seconds=settle_seconds)
        assert item.classification is C.UNKNOWN and again == item
        assert item.classification not in ORPHANS
        assert item.reason == "the document's age cannot be determined"


def test_a_referenced_document_stays_referenced_even_if_its_age_is_unknown(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.published(client, db, store, job_id)
        db.ai_assessments.update_one({"application_id": scenario.application_id}, {"$unset": {"created_at": ""}})
        item, again = both_entry_points(db, scenario)
        assert item.classification is C.REFERENCED and again == item


# --- second review of #187: unverifiable lease, ai_last_result, settle window ------------------------------


@pytest.mark.parametrize("lease", ["missing", None, "tomorrow", 5], ids=repr)
def test_a_current_claim_whose_lease_cannot_be_verified_holds_the_document_in_both_entry_points(monkeypatch, lease):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)  # lease over, status still processing
        change = {"$unset": {"resume.lease_expires_at": ""}} if lease == "missing" else {"$set": {"resume.lease_expires_at": lease}}
        db.applications.update_one({"_id": scenario.application_id}, change)
        assert db.applications.find_one({"_id": scenario.application_id})["resume"]["processing_status"] == "processing"
        item, again = both_entry_points(db, scenario)
        assert item.classification is C.UNKNOWN and again == item
        assert item.classification not in ORPHANS
        assert item.reason == "the lease of the current claim cannot be verified"


def test_an_unverifiable_lease_holds_only_the_attempt_that_owns_the_claim(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_then_retried(client, db, store, job_id)  # attempt 1 dead, attempt 2 published
        db.applications.update_one(
            {"_id": scenario.application_id},
            {"$set": {"resume.processing_status": "processing"}, "$unset": {"resume.assessment_id": "", "resume.lease_expires_at": ""}},
        )
        found = classes(inventory_assessments(db, now=scenario.now, settle_seconds=0), scenario.application_id)
        assert found[2] is C.UNKNOWN  # the current attempt: its claim cannot be verified
        assert found[1] is C.ORPHAN_UNPUBLISHED  # an earlier attempt is over whatever the current lease says


def _held_only_by_the_last_result(db, scenario):
    (document,) = list(db.ai_assessments.find({"application_id": scenario.application_id}))
    db.applications.update_one(
        {"_id": scenario.application_id},
        {"$set": {"ai_last_result": {
            "run_id": document["run_id"], "assessment_id": document["_id"],
            "processing_status": "completed", "finished_at": scenario.now,
        }}},
    )
    return document


def test_a_result_held_only_by_ai_last_result_is_referenced_in_both_entry_points(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.replaced_run_without_history(client, db, store, job_id)
        assert inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()  # a candidate before
        _held_only_by_the_last_result(db, scenario)
        item, again = both_entry_points(db, scenario)
        assert item.classification is C.REFERENCED and again == item
        assert not inventory_assessments(db, now=scenario.now, settle_seconds=0).candidates()


def test_ai_last_result_of_another_application_protects_the_document_and_is_reported(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        owner = fixtures.replaced_run_without_history(client, db, store, job_id)
        holder = fixtures.published(client, db, store, job_id)
        (document,) = list(db.ai_assessments.find({"application_id": owner.application_id}))
        db.applications.update_one(
            {"_id": holder.application_id},
            {"$set": {"ai_last_result": {"run_id": document["run_id"], "assessment_id": document["_id"]}}},
        )
        item, again = both_entry_points(db, owner)
        assert item.classification is C.UNKNOWN and again == item
        report = inventory_assessments(db, now=owner.now, settle_seconds=0)
        assert (str(holder.application_id), str(document["_id"])) in report.cross_references


@pytest.mark.parametrize(
    ("value", "message"),
    [
        ("text", "malformed ai_last_result"),
        ([], "malformed ai_last_result"),
        ({"run_id": "r", "assessment_id": "text"}, "malformed ai_last_result"),
        ({"run_id": 5, "assessment_id": ObjectId()}, "malformed ai_last_result"),
        ({"run_id": "r", "assessment_id": ObjectId(), "previous": ObjectId()}, "unknown ai_last_result fields (1)"),
    ],
    ids=["text", "list", "text pointer", "numeric run id", "unknown field"],
)
def test_a_malformed_or_unknown_ai_last_result_stops_both_entry_points(monkeypatch, value, message):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.replaced_run_without_history(client, db, store, job_id)
        (document,) = list(db.ai_assessments.find({"application_id": scenario.application_id}))
        db.applications.update_one({"_id": scenario.application_id}, {"$set": {"ai_last_result": value}})
        with pytest.raises(UnreadableReferences) as caught:
            inventory_assessments(db, now=scenario.now, settle_seconds=0)
        assert str(caught.value) == message
        with pytest.raises(UnreadableReferences, match=re.escape(message)):
            classify_assessment(db, document["_id"], now=scenario.now, settle_seconds=0)


def test_every_documented_last_result_field_is_accepted():
    assert KNOWN_LAST_RESULT_FIELDS == {"run_id", "assessment_id", "input", "processing_status", "finished_at"}


@pytest.mark.parametrize("settle", [-1, -0.5, float("nan"), float("inf"), True, "60", None], ids=repr)
def test_an_invalid_settle_window_is_refused_by_both_entry_points(monkeypatch, settle):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (document,) = list(db.ai_assessments.find({"application_id": scenario.application_id}))
        with pytest.raises(ValueError, match="settle_seconds"):
            inventory_assessments(db, now=scenario.now, settle_seconds=settle)
        with pytest.raises(ValueError, match="settle_seconds"):
            classify_assessment(db, document["_id"], now=scenario.now, settle_seconds=settle)


# --- third review of #187: fields written by the merged reanalysis and sanitized operator output -----------------

PRIVATE = "synthetic-private-marker"


def test_the_fields_written_by_the_reanalysis_path_are_known():
    assert {"run_kind", "requested_by", "requested_at", "assessment_input"} <= KNOWN_RESUME_FIELDS
    assert "input" in KNOWN_HISTORY_FIELDS and "input" in KNOWN_LAST_RESULT_FIELDS


def test_a_record_produced_by_the_reanalysis_api_is_readable_by_both_entry_points(monkeypatch):
    from datetime import UTC, datetime

    from tests.application_support import staff_headers
    from tests.requirements.test_del0302_assessment_worker import prepared, work

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        assert work(db, store)["processing_status"] == "completed"
        headers, _ = staff_headers(db)
        response = client.post(
            f"/v1/applications/{app_id}/assessment/reanalysis", headers={**headers, "Idempotency-Key": "synthetic-key"}
        )
        assert response.status_code == 202
        resume = db.applications.find_one({"_id": app_id})["resume"]
        assert {"run_kind", "requested_by", "requested_at"} <= set(resume)  # what the admission writes
        now = datetime.now(UTC)
        report = inventory_assessments(db, now=now, settle_seconds=0)  # must not stop the scan
        (item,) = report.items
        assert item.classification is C.REFERENCED  # kept by ai_last_result and by the history entry
        assert classify_assessment(db, ObjectId(item.assessment_id), now=now, settle_seconds=0) == item


@pytest.mark.parametrize("publish_second", [False, True], ids=["first-result", "replacement-result"])
def test_reanalysis_history_eviction_protects_only_the_latest_published_result(monkeypatch, publish_second):
    from types import SimpleNamespace

    from app import reanalysis
    from tests.application_support import staff_headers
    from tests.requirements.test_del0302_assessment_worker import prepared, work
    from tests.requirements.test_del0304_reanalysis_admission import Clock, close_run, doc_of, post

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared(client, store, db, job_id)
        assert work(db, store)["processing_status"] == "completed"
        first_id = db.applications.find_one({"_id": app_id})["resume"]["assessment_id"]
        headers, _ = staff_headers(db)
        clock = Clock()
        monkeypatch.setattr(reanalysis, "utcnow", clock)
        env = SimpleNamespace(client=client, db=db, app_id=app_id, headers=headers, clock=clock)
        latest_id = first_id
        if publish_second:
            assert post(env, "synthetic-second-published").status_code == 202
            clock.advance(minutes=1)
            assert work(db, store, clock=clock)["processing_status"] == "completed"
            latest_id = doc_of(env)["resume"]["assessment_id"]
            assert latest_id != first_id

        # Span multiple days so every new request fits within the rolling 24-hour limit.
        for index in range(21):
            clock.advance(hours=2)
            assert post(env, f"synthetic-eviction-{index}").status_code == 202
            close_run(env)

        doc = doc_of(env)
        assert len(doc["ai_history"]) == 20
        assert all(it["assessment_id"] not in {first_id, latest_id} for it in doc["ai_history"])
        assert doc["ai_last_result"]["assessment_id"] == latest_id

        response = client.get(f"/v1/applications/{app_id}/assessment", headers=headers)
        assert response.status_code == 200
        body = response.json()
        assert body["latest_run"]["processing_status"] == "failed"
        assert body["last_successful"]["state"] == "available"
        assert body["last_successful"]["run_id"] == doc["ai_last_result"]["run_id"]

        report = inventory_assessments(db, now=clock.now, settle_seconds=0)
        by_id = {item.assessment_id: item for item in report.items}
        assert by_id[str(latest_id)].classification is C.REFERENCED
        assert classify_assessment(db, latest_id, now=clock.now, settle_seconds=0) == by_id[str(latest_id)]
        if publish_second:
            assert by_id[str(first_id)].classification is C.ORPHAN_REPLACED_RUN
            assert classify_assessment(db, first_id, now=clock.now, settle_seconds=0) == by_id[str(first_id)]


@pytest.mark.parametrize(
    ("field", "container"),
    [("resume", "resume"), ("history", "ai_history"), ("last", "ai_last_result")],
    ids=["resume field", "history field", "last result field"],
)
def test_an_unknown_key_never_appears_in_the_diagnostic(monkeypatch, field, container):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        scenario = fixtures.crashed_and_never_retried(client, db, store, job_id)
        (document,) = list(db.ai_assessments.find({"application_id": scenario.application_id}))
        if container == "resume":
            change = {"$set": {f"resume.{PRIVATE}": 1}}
        elif container == "ai_history":
            change = {"$set": {"ai_history": [{"run_id": "r", PRIVATE: 1}]}}
        else:
            change = {"$set": {"ai_last_result": {"run_id": "r", "assessment_id": ObjectId(), PRIVATE: 1}}}
        db.applications.update_one({"_id": scenario.application_id}, change)
        with pytest.raises(UnreadableReferences) as scan:
            inventory_assessments(db, now=scenario.now, settle_seconds=0)
        with pytest.raises(UnreadableReferences) as recheck:
            classify_assessment(db, document["_id"], now=scenario.now, settle_seconds=0)
        for caught in (scan, recheck):
            assert PRIVATE not in str(caught.value) and PRIVATE not in repr(caught.value)


def test_a_malformed_application_id_never_reaches_the_report_lists(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        owner = fixtures.replaced_run_without_history(client, db, store, job_id)
        (document,) = list(db.ai_assessments.find({"application_id": owner.application_id}))
        db.applications.insert_one(  # an application whose own _id is private text
            {
                "_id": PRIVATE,
                "resume": {"assessment_id": document["_id"]},  # names another application's document
                "ai_last_result": {"run_id": "r", "assessment_id": ObjectId()},  # and a document that does not exist
            }
        )
        report = inventory_assessments(db, now=owner.now, settle_seconds=0)
        assert report.cross_references and report.dangling  # both lists are filled
        assert PRIVATE not in repr(report)
        assert {holder for holder, _ in report.cross_references} == {"<invalid application ID>"}
        assert {holder for holder, _ in report.dangling} == {"<invalid application ID>"}


def test_a_well_formed_holder_is_still_reported_by_its_identifier(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        owner = fixtures.crashed_and_never_retried(client, db, store, job_id)
        holder = fixtures.published(client, db, store, job_id)
        (document,) = list(db.ai_assessments.find({"application_id": owner.application_id}))
        db.applications.update_one({"_id": holder.application_id}, {"$set": {"resume.assessment_id": document["_id"]}})
        report = inventory_assessments(db, now=owner.now, settle_seconds=0)
        assert (str(holder.application_id), str(document["_id"])) in report.cross_references


# --- fourth review of #187: an application whose _id is not an ObjectId ---------------------------------------------


@pytest.mark.parametrize(
    "malformed_id",
    [{"private": PRIVATE}, {"nested": {"k": [PRIVATE]}}, PRIVATE, 7, b"synthetic-private-bytes"],
    ids=["embedded document", "deeply embedded document", "text", "integer", "bytes"],
)
def test_an_application_with_a_malformed_id_keeps_its_references_and_never_stops_the_inventory(monkeypatch, malformed_id):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        owner = fixtures.replaced_run_without_history(client, db, store, job_id)  # a candidate before the malformed record
        (document,) = list(db.ai_assessments.find({"application_id": owner.application_id}))
        db.applications.insert_one(
            {
                "_id": malformed_id,
                "resume": {"assessment_id": document["_id"]},  # keeps another application's document alive
                "ai_last_result": {"run_id": "r", "assessment_id": ObjectId()},  # and names a document that is gone
            }
        )
        report = inventory_assessments(db, now=owner.now, settle_seconds=0)  # must not raise
        item, again = both_entry_points(db, owner)
        assert item.classification is C.UNKNOWN and again == item  # protected, never a cleanup candidate
        assert report.candidates() == ()
        assert {holder for holder, _ in report.cross_references} == {"<invalid application ID>"}
        assert {holder for holder, _ in report.dangling} == {"<invalid application ID>"}
        assert PRIVATE not in repr(report) and "synthetic-private-bytes" not in repr(report)


def test_a_malformed_application_id_does_not_hide_the_other_applications(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        fine = fixtures.published(client, db, store, job_id)
        db.applications.insert_one({"_id": {"private": PRIVATE}, "resume": {}})
        report = inventory_assessments(db, now=fine.now, settle_seconds=0)
        assert classes(report, fine.application_id) == fine.expected


def test_several_malformed_application_ids_each_keep_their_own_references(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        fine = fixtures.published(client, db, store, job_id)
        gone = [ObjectId(), ObjectId()]
        for malformed, missing in zip(({"private": PRIVATE}, {"other": PRIVATE}), gone):
            db.applications.insert_one({"_id": malformed, "resume": {"assessment_id": missing}})
        report = inventory_assessments(db, now=fine.now, settle_seconds=0)
        assert sorted(ref for _, ref in report.dangling) == sorted(str(ref) for ref in gone)  # neither record is lost
        assert {holder for holder, _ in report.dangling} == {"<invalid application ID>"}
        assert PRIVATE not in repr(report)
