"""DEL-03-02: the ai_assessments document an attempt stores (option C, DEL-03-02-D01).

The document is written once per attempt and published only by the fenced application
update (the pointer is its `_id`). These tests pin its shape against the reader that
exists on main (`StoredAssessment`, `assessment_view`); synthetic data only.
"""

from datetime import UTC, datetime

import bson
import mongomock
import pytest
from bson import ObjectId

from app.ai.anomalies import AnomalyCode
from app.ai.provider import MockProvider
from app.application_workflow import StoredAssessment, assessment_view
from tests.ai.synthetic_pdf import LONG_EN, make_blank_pdf, make_pdf
from tests.ai.test_pipeline import APPLICATION_ID, FlakyProvider, profile, run

ALLOWED_KEYS = {
    "_id", "application_id", "run_id", "attempt", "processing_status", "advisory_only",
    "stages", "service_name", "created_at", "profile", "criteria", "qualification_gaps",
    "rating_basis", "fit_rating", "uncertainty", "anomaly_code",
    "model_version", "prompt_version", "schema_version", "embedding_model_version",
}

SYNTHETIC_EMAIL = "ayse@example.com"
SYNTHETIC_PHONE = "+90 532 000 00 00"
SAFE_TIMESTAMP = datetime(2026, 11, 13, 9, 0, tzinfo=UTC)
INCIDENT_TIMESTAMP = datetime(2026, 11, 13, 12, 29, 8, 953247, tzinfo=UTC)
SAFE_ID = ObjectId("6720a0e2c9e77b0012ab3412")
COLLISION_ID = ObjectId("6720a0e2c9e7753202ab3411")


def privacy_document(created_at=SAFE_TIMESTAMP, assessment_id=SAFE_ID):
    """Exercise persistence with contact-bearing input and controlled metadata."""
    text = LONG_EN + f" Contact: {SYNTHETIC_EMAIL} {SYNTHETIC_PHONE}"
    result, _ = run(
        pdf=make_pdf([text]), embedder=lambda p: [0.1, 0.2], clock=lambda: created_at,
    )
    assert result.processing_status == "completed"
    return result.to_persistence(assessment_id=assessment_id)


def application_document(resume_run="run-1"):
    return {
        "_id": ObjectId(APPLICATION_ID),
        "job_id": ObjectId(),
        "created_at": datetime(2026, 11, 13, 9, 0, tzinfo=UTC),
        "resume": {"run_id": resume_run, "processing_status": "processing"},
    }


def stored_view(document):
    return assessment_view(application_document(), document)


def completed():
    result, _ = run()
    assert result.processing_status == "completed"
    return result


def test_completed_result_is_readable_by_the_existing_reader():
    result = completed()
    document = result.to_persistence()
    StoredAssessment.model_validate(document)  # the reader's own validation
    view = stored_view(document)
    assert view["processing_status"] == "completed"
    assert view["fit_rating"] == result.fit_rating
    assert view["run_id"] == "run-1" and view["advisory_only"] is True
    assert view["model_version"] == "mock-1"


def test_uncertain_result_stays_uncertain_for_the_reader():
    result, _ = run(provider=MockProvider(profile([])))
    view = stored_view(result.to_persistence())
    assert view["processing_status"] == "uncertain"
    assert view["anomaly_code"] == "LOW_CONFIDENCE"
    assert "fit_rating" not in view


def test_failed_result_exposes_no_rating():
    result, _ = run(pdf=make_blank_pdf())
    assert result.processing_status == "failed"
    document = result.to_persistence()
    assert "fit_rating" not in document and "criteria" not in document
    view = stored_view(document)
    assert view["processing_status"] == "failed"
    assert "fit_rating" not in view and "criteria" not in view


def test_provider_failure_keeps_its_anomaly_code_without_content():
    secret = "candidate@example.test private resume text"
    from app.ai.runner import ProviderError

    provider = FlakyProvider([ProviderError(secret)] * 5)
    result, _ = run(provider=provider)
    document = result.to_persistence()
    assert document["anomaly_code"] == AnomalyCode.PROVIDER_ERROR.value
    assert secret not in repr(document)


def test_identifiers_and_timestamp_use_native_types():
    document = completed().to_persistence()
    assert isinstance(document["_id"], ObjectId)
    assert document["application_id"] == ObjectId(APPLICATION_ID)
    assert isinstance(document["created_at"], datetime)
    assert document["run_id"] == "run-1"


def test_document_is_bson_encodable_and_round_trips():
    document = completed().to_persistence()
    bson.encode(document)
    collection = mongomock.MongoClient(tz_aware=True).db.ai_assessments
    collection.insert_one(document)
    again = collection.find_one({"_id": document["_id"], "application_id": ObjectId(APPLICATION_ID)})
    assert stored_view(again)["processing_status"] == "completed"


def test_each_attempt_gets_its_own_id_and_a_given_id_is_used():
    result = completed()
    first, second = result.to_persistence(), result.to_persistence()
    assert first["_id"] != second["_id"]
    chosen = ObjectId()
    assert result.to_persistence(assessment_id=chosen)["_id"] == chosen


def test_attempt_number_is_recorded_when_given():
    result = completed()
    assert result.to_persistence(attempt=2)["attempt"] == 2
    assert "attempt" not in result.to_persistence()


@pytest.mark.parametrize("attempt", [0, -1, True, 1.5, "2"])
def test_invalid_attempt_numbers_are_rejected(attempt):
    with pytest.raises(ValueError):
        completed().to_persistence(attempt=attempt)


def test_unfinished_results_are_not_persisted():
    result = completed()
    for status in ("pending", "processing"):
        result.processing_status = status
        with pytest.raises(ValueError):
            result.to_persistence()


def test_a_malformed_application_id_is_rejected():
    result = completed()
    result.application_id = "not-an-object-id"
    with pytest.raises(ValueError):
        result.to_persistence()


@pytest.mark.parametrize("version", ["has space", "x" * 201, "semi;colon", ""])
def test_a_version_the_reader_would_reject_is_refused_at_write_time(version):
    result = completed()
    result.versions["model_version"] = version
    with pytest.raises(ValueError):
        result.to_persistence()


def assert_minimized_document(document):
    """Shared privacy contract for clean and deliberately contaminated documents."""
    assert set(document) <= ALLOWED_KEYS
    for forbidden in ("audit_events", "attempts", "embedding", "masked_counts", "prompt", "raw_output", "text"):
        assert forbidden not in document
    dump = repr(document)
    # Short digit fragments can occur in legitimate native timestamps/ObjectIds.
    assert SYNTHETIC_EMAIL not in dump
    assert SYNTHETIC_PHONE not in dump
    assert LONG_EN[:40] not in dump


@pytest.mark.parametrize("created_at", [SAFE_TIMESTAMP, INCIDENT_TIMESTAMP], ids=["safe-time", "incident-time"])
@pytest.mark.parametrize("assessment_id", [SAFE_ID, COLLISION_ID], ids=["safe-id", "collision-id"])
def test_document_carries_only_whitelisted_minimized_fields(created_at, assessment_id):
    document = privacy_document(created_at, assessment_id)
    assert isinstance(document["created_at"], datetime)
    assert isinstance(document["_id"], ObjectId)
    assert isinstance(document["application_id"], ObjectId)
    assert document["created_at"] == created_at
    assert document["_id"] == assessment_id
    # Prove only the deliberately selected metadata contains the old marker.
    assert ("532" in repr(document["created_at"])) == (created_at == INCIDENT_TIMESTAMP)
    assert ("532" in str(document["_id"])) == (assessment_id == COLLISION_ID)
    content = {key: value for key, value in document.items() if key not in ("created_at", "_id")}
    assert "532" not in repr(content)
    assert_minimized_document(document)


@pytest.mark.parametrize(
    ("created_at", "assessment_id"),
    [(INCIDENT_TIMESTAMP, SAFE_ID), (SAFE_TIMESTAMP, COLLISION_ID), (INCIDENT_TIMESTAMP, COLLISION_ID)],
    ids=["timestamp-only", "object-id-only", "both"],
)
def test_original_privacy_assertion_rejects_clean_metadata(created_at, assessment_id):
    document = privacy_document(created_at, assessment_id)
    # Reproduce the incident without depending on the wall clock or random IDs.
    dump = repr(document)
    with pytest.raises(AssertionError):
        assert SYNTHETIC_EMAIL not in dump and "532" not in dump
    assert_minimized_document(document)


@pytest.mark.parametrize("contamination", [SYNTHETIC_EMAIL, SYNTHETIC_PHONE, LONG_EN[:40]], ids=["email", "phone", "resume"])
@pytest.mark.parametrize("location", ["top-level", "nested-list"])
def test_privacy_assertions_reject_contaminated_content(contamination, location):
    document = privacy_document()
    assert_minimized_document(document)
    # Keep allowed top-level keys so rejection must come from the content checks.
    if location == "top-level":
        document["service_name"] = contamination
    else:
        document["profile"]["skills"].append(contamination)
    with pytest.raises(AssertionError):
        assert_minimized_document(document)


def test_building_the_document_does_not_change_the_result():
    result = completed()
    before = repr(result)
    result.to_persistence()
    assert repr(result) == before
