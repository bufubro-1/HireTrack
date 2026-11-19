"""#142 / DEL-02-02: the worker reads exactly the object version that intake verified.

Intake records the verified object's key, VersionId, size, SHA-256 and content type. The worker must
read that version and nothing else: not the newest version, not "whatever is current" when a version is
missing, and never an object whose bytes or metadata differ from the record. Mongomock, a versioned
in-memory store and the mock provider, synthetic data only; the real storage adapter and a real MongoDB
are separate evidence.
"""

import pytest

from app.ai.anomalies import AnomalyCode
from app.ai.provider import MockProvider
from app.resume_storage import StoredResume
from tests.ai.synthetic_pdf import LONG_TR, make_pdf
from tests.application_support import application_environment
from tests.requirements.test_del0302_assessment_worker import (
    POLICY,
    candidate_profile,
    human_state,
    prepared,
    resume_of,
    work,
)


class Recording(MockProvider):
    """The mock provider, remembering the masked text it was given (synthetic text only)."""

    def __init__(self):
        super().__init__(candidate_profile())
        self.texts = []

    def extract_profile(self, masked_text):
        self.texts.append(masked_text)
        return super().extract_profile(masked_text)


class StrictVersions:
    """A store that refuses to read without a version, where the memory store would fall back to current."""

    def __init__(self, inner):
        self.inner, self.calls = inner, []

    def read(self, key, version=None):
        self.calls.append((key, version))
        assert isinstance(version, str) and version, "the worker read without a version"
        return self.inner.read(key, version)


class Altered:
    """A store that answers the recorded request with a different object description."""

    def __init__(self, inner, **changes):
        self.inner, self.changes = inner, changes

    def read(self, key, version=None):
        stored = self.inner.read(key, version)
        return StoredResume(
            self.changes.get("version", stored.version),
            self.changes.get("content_type", stored.content_type),
            self.changes.get("data", stored.data),
        )


def prepared_for_the_worker(client, store, db, job_id):
    """Intake has finished; forget its own verification read, so only the worker's reads are counted."""

    result = prepared(client, store, db, job_id)
    store.reads.clear()
    return result


def no_publication(db, app_id):
    assert db.ai_assessments.count_documents({"application_id": app_id}) == 0
    assert "assessment_id" not in resume_of(db)


# --- the recorded version is the one read -------------------------------------------------------


def test_the_recorded_version_is_read_once_even_when_newer_versions_exist(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        _, target = prepared_for_the_worker(client, store, db, job_id)
        key, recorded = target["object_key"], resume_of(db)["object_version"]
        store.put(key, b"a newer upload")
        store.put(key, b"the newest upload")
        assert store.current[key] != recorded  # the newest version is not the recorded one
        assert work(db, store)["processing_status"] == "completed"
        assert store.reads == [(key, recorded)]  # one read, of exactly the recorded version


def test_the_content_that_is_assessed_comes_from_the_recorded_version(monkeypatch):
    """A newer version that is a perfectly valid, different PDF must never reach the provider."""

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        _, target = prepared_for_the_worker(client, store, db, job_id)
        key = target["object_key"]
        store.put(key, make_pdf([LONG_TR]))  # a valid Turkish PDF, newer
        provider = Recording()
        outcome = work(db, store, provider)
        assert outcome["processing_status"] == "completed" and outcome["committed"] is True
        assert provider.texts and all("Synthetic Candidate Alpha" in text for text in provider.texts)
        assert not any("Sentetik Aday" in text for text in provider.texts)
        document = db.ai_assessments.find_one({"application_id": db.applications.find_one()["_id"]})
        assert document["run_id"] == resume_of(db)["run_id"]
        assert resume_of(db)["assessment_id"] == document["_id"]  # published through the fenced pointer


def test_the_version_is_always_passed_explicitly(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        _, target = prepared_for_the_worker(client, store, db, job_id)
        recorded = resume_of(db)["object_version"]
        store.put(target["object_key"], b"newer")
        strict = StrictVersions(store)
        assert work(db, strict)["processing_status"] == "completed"
        assert strict.calls == [(target["object_key"], recorded)]


def test_a_reclaim_after_a_storage_interruption_reads_the_same_recorded_version(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        _, target = prepared_for_the_worker(client, store, db, job_id)
        key, recorded = target["object_key"], resume_of(db)["object_version"]
        store.available = False
        first = work(db, store)
        assert first["processing_status"] == "failed"
        assert resume_of(db)["anomaly_code"] == str(AnomalyCode.PROCESSING_INTERRUPTED)
        store.available = True
        store.put(key, b"uploaded while the worker was away")
        assert work(db, store)["processing_status"] == "completed"
        assert resume_of(db)["attempt"] == 2 and store.reads == [(key, recorded)]


# --- a missing or unusable version is refused, never replaced by "current" ----------------------------


@pytest.mark.parametrize("version", [None, "", 7, ["1"], {"id": "1"}])
def test_a_record_without_a_usable_version_is_refused_without_any_read(monkeypatch, version):
    """With a version of None the S3 adapter would look up and read the current version."""

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared_for_the_worker(client, store, db, job_id)
        db.applications.update_one({"_id": app_id}, {"$set": {"resume.object_version": version}})
        strict = StrictVersions(store)
        outcome = work(db, strict)
        assert outcome["processing_status"] == "failed" and outcome["committed"] is True
        assert resume_of(db)["anomaly_code"] == str(AnomalyCode.PDF_CORRUPT)
        assert strict.calls == [] and store.reads == []  # the store was never asked
        no_publication(db, app_id)


def test_a_record_that_lacks_the_version_field_is_refused_without_any_read(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared_for_the_worker(client, store, db, job_id)
        db.applications.update_one({"_id": app_id}, {"$unset": {"resume.object_version": ""}})
        outcome = work(db, store)
        assert outcome["processing_status"] == "failed" and store.reads == []
        no_publication(db, app_id)


def test_a_missing_recorded_version_never_falls_back_to_another_version(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, target = prepared_for_the_worker(client, store, db, job_id)
        key, recorded = target["object_key"], resume_of(db)["object_version"]
        store.put(key, b"another version that exists")
        del store.objects[key, recorded]  # the recorded version is gone
        for expected_attempt in (1, 2, 3):
            outcome = work(db, store)
            assert outcome["processing_status"] == "failed"
            assert resume_of(db)["attempt"] == expected_attempt
            assert resume_of(db)["anomaly_code"] == str(AnomalyCode.PROCESSING_INTERRUPTED)
        assert work(db, store) is None  # the three allowed claims are spent; the failure stays visible
        assert store.reads == [(key, recorded)] * 3  # always the recorded version, nothing else
        no_publication(db, app_id)
        assert POLICY.max_attempts == 3


# --- bytes or metadata that differ from the record are refused --------------------------------------


def test_a_different_version_answer_is_refused(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared_for_the_worker(client, store, db, job_id)
        outcome = work(db, Altered(store, version="not-the-recorded-version"))
        assert outcome["processing_status"] == "failed"
        assert resume_of(db)["anomaly_code"] == str(AnomalyCode.PDF_CORRUPT)
        no_publication(db, app_id)


def test_a_different_content_type_is_refused(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared_for_the_worker(client, store, db, job_id)
        outcome = work(db, Altered(store, content_type="text/plain"))
        assert outcome["processing_status"] == "failed"
        assert resume_of(db)["anomaly_code"] == str(AnomalyCode.PDF_CORRUPT)
        no_publication(db, app_id)


@pytest.mark.parametrize(
    "recorded_change",
    [{"resume.size_bytes": 1}, {"resume.sha256": "0" * 64}],
    ids=["a different recorded size", "a different recorded digest"],
)
def test_bytes_that_do_not_match_the_recorded_size_or_digest_are_refused(monkeypatch, recorded_change):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared_for_the_worker(client, store, db, job_id)
        db.applications.update_one({"_id": app_id}, {"$set": recorded_change})
        outcome = work(db, store)
        assert outcome["processing_status"] == "failed"
        assert resume_of(db)["anomaly_code"] == str(AnomalyCode.PDF_CORRUPT)
        no_publication(db, app_id)


def test_a_refused_object_changes_nothing_a_human_decides(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _ = prepared_for_the_worker(client, store, db, job_id)
        before = human_state(db)
        work(db, Altered(store, version="not-the-recorded-version"))
        assert human_state(db) == before  # state, transitions and notifications are untouched
