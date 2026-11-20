"""DEL-03-02 / FR-05, NFR-06: renewable, bounded worker claims (synthetic data only)."""

from datetime import UTC, datetime, timedelta

from app.ai.anomalies import StageStatus
from app.ai.pdf_extraction import ExtractionResult
from app.resume_processing import process_one_resume, renew_lease, renew_lease_until
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import accepted_resume, application_environment

NOW = datetime(2026, 11, 13, 9, 0, tzinfo=UTC)


def claim_and_run_inside(db, store, inside, *, lease_seconds=60):
    """Claim the job at NOW and run `inside(lease_id, application_id)` while it is held."""
    seen = {}

    def extractor(data):
        doc = db.applications.find_one()
        seen["lease_id"] = doc["resume"]["lease_id"]
        seen["application_id"] = doc["_id"]
        seen["result"] = inside(doc["resume"]["lease_id"], doc["_id"])
        return ExtractionResult(StageStatus.COMPLETED, LONG_EN, 1)

    outcome = process_one_resume(
        db,
        store,
        lease_seconds=lease_seconds,
        max_attempts=3,
        clock=lambda: NOW,
        extractor=extractor,
    )
    return outcome, seen


def expiry(db):
    return db.applications.find_one()["resume"].get("lease_expires_at")


def test_renewal_extends_a_live_lease(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            renewed = renew_lease(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=600,
                clock=lambda: NOW + timedelta(seconds=40),
            )
            return renewed, expiry(db)

        outcome, seen = claim_and_run_inside(db, store, inside)
        renewed, extended = seen["result"]
        assert renewed is True
        assert extended.replace(tzinfo=UTC) == NOW + timedelta(seconds=100)
        assert outcome["committed"] is True


def test_renew_lease_until_reports_the_expiry_the_caller_now_holds(monkeypatch):
    """The watchdog anchors its timer to this persisted value (PR #167 review)."""

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def renew_at(seconds, application_id, lease_id, *, ceiling=100):
            return renew_lease_until(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=ceiling,
                clock=lambda: NOW + timedelta(seconds=seconds),
            )

        def inside(lease_id, application_id):
            first = renew_at(40, application_id, lease_id)  # wanted 40 + 60 = 100, the ceiling
            persisted_first = expiry(db).replace(tzinfo=UTC)
            second = renew_at(45, application_id, lease_id)  # 105 would pass the ceiling: nothing to grant
            return first, persisted_first, second, expiry(db).replace(tzinfo=UTC)

        _, seen = claim_and_run_inside(db, store, inside)
        first, persisted_first, second, persisted_second = seen["result"]
        assert first == persisted_first == NOW + timedelta(seconds=100)
        assert second == persisted_second == NOW + timedelta(seconds=100)  # still held, at the ceiling


def test_renew_lease_until_reports_a_longer_expiry_another_renewal_already_granted(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            def renew_at(seconds):
                return renew_lease_until(
                    db, application_id, lease_id,
                    lease_seconds=60, max_lease_seconds=600,
                    clock=lambda: NOW + timedelta(seconds=seconds),
                )

            later = renew_at(50)  # granted until 110
            earlier = renew_at(10)  # a slower renewal that would only reach 70: it must not shorten
            return later, earlier, expiry(db).replace(tzinfo=UTC)

        _, seen = claim_and_run_inside(db, store, inside)
        later, earlier, persisted = seen["result"]
        assert later == earlier == persisted == NOW + timedelta(seconds=110)


def test_renew_lease_until_reports_nothing_once_the_lease_is_lost(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            lost = renew_lease_until(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=600,
                clock=lambda: NOW + timedelta(seconds=61),
            )
            wrong = renew_lease_until(
                db, application_id, "not-the-lease",
                lease_seconds=60, max_lease_seconds=600, clock=lambda: NOW,
            )
            return lost, wrong

        _, seen = claim_and_run_inside(db, store, inside)
        assert seen["result"] == (None, None)


def test_renewal_is_refused_after_the_lease_expired(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            before = expiry(db)
            renewed = renew_lease(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=600,
                clock=lambda: NOW + timedelta(seconds=61),
            )
            return renewed, before, expiry(db)

        _, seen = claim_and_run_inside(db, store, inside)
        renewed, before, after = seen["result"]
        assert renewed is False
        assert after == before  # an expired lease is never revived


def test_renewal_is_bounded_by_the_maximum_total_runtime(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            first = renew_lease(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=100,
                clock=lambda: NOW + timedelta(seconds=50),
            )
            capped = expiry(db)
            second = renew_lease(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=100,
                clock=lambda: NOW + timedelta(seconds=90),
            )
            return first, capped, second, expiry(db)

        _, seen = claim_and_run_inside(db, store, inside)
        first, capped, second, final = seen["result"]
        assert first is True
        assert capped.replace(tzinfo=UTC) == NOW + timedelta(seconds=100)  # not NOW + 110
        assert second is True  # still holds the lease, but nothing more is granted
        assert final == capped
        assert final.replace(tzinfo=UTC) <= NOW + timedelta(seconds=100)


def test_renewal_with_the_wrong_lease_id_changes_nothing(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            before = expiry(db)
            renewed = renew_lease(
                db, application_id, "synthetic-someone-elses-lease",
                lease_seconds=60, max_lease_seconds=600,
                clock=lambda: NOW + timedelta(seconds=10),
            )
            return renewed, before, expiry(db)

        _, seen = claim_and_run_inside(db, store, inside)
        renewed, before, after = seen["result"]
        assert renewed is False and after == before


def test_a_worker_that_lost_its_lease_cannot_renew_it(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        accepted_resume(client, store, job_id, make_pdf([LONG_EN]))

        def inside(lease_id, application_id):
            # Another worker reclaims the expired job and completes it.
            takeover = process_one_resume(
                db, store, lease_seconds=60, max_attempts=3,
                clock=lambda: NOW + timedelta(seconds=61),
            )
            late = renew_lease(
                db, application_id, lease_id,
                lease_seconds=60, max_lease_seconds=600,
                clock=lambda: NOW + timedelta(seconds=62),
            )
            return takeover, late

        outcome, seen = claim_and_run_inside(db, store, inside)
        takeover, late = seen["result"]
        assert takeover["committed"] is True
        assert late is False
        assert outcome["committed"] is False  # fencing still rejects the stale commit
        doc = db.applications.find_one()
        assert doc["resume"]["processing_status"] == "completed"
        assert "lease_id" not in doc["resume"]


def test_renewal_of_a_finished_job_is_refused(monkeypatch):
    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _, _ = accepted_resume(client, store, job_id, make_pdf([LONG_EN]))
        process_one_resume(db, store, lease_seconds=60, max_attempts=3, clock=lambda: NOW)
        assert db.applications.find_one()["resume"]["processing_status"] == "completed"
        assert renew_lease(
            db, app_id, "anything",
            lease_seconds=60, max_lease_seconds=600, clock=lambda: NOW,
        ) is False


def test_renewal_rejects_non_positive_bounds(monkeypatch):
    import pytest

    with application_environment(monkeypatch) as (client, db, store, job_id, _):
        app_id, _, _ = accepted_resume(client, store, job_id, make_pdf([LONG_EN]))
        for lease_seconds, max_lease_seconds in [(0, 600), (60, 0), (-1, 600), (60, 59)]:
            with pytest.raises(ValueError):
                renew_lease(
                    db, app_id, "x",
                    lease_seconds=lease_seconds, max_lease_seconds=max_lease_seconds,
                )


# --- interleavings found in the PR #110 review (deterministic, synthetic, mongomock) ---
# These are mongomock interleavings, not a demonstration against a real MongoDB server.

from types import SimpleNamespace  # noqa: E402

import mongomock  # noqa: E402
from bson import ObjectId  # noqa: E402

LEASE = "synthetic-lease"


def seeded_job():
    collection = mongomock.MongoClient(tz_aware=True).race.applications
    ident = ObjectId()
    collection.insert_one(
        {
            "_id": ident,
            "resume": {
                "processing_status": "processing",
                "lease_id": LEASE,
                "lease_expires_at": NOW + timedelta(seconds=60),
                "started_at": NOW,
                "verified_at": NOW,
                "object_key": "synthetic/object.pdf",
                "attempt": 1,
            },
        }
    )
    return collection, ident


def renew(db, ident, seconds):
    return renew_lease(
        db, ident, LEASE,
        lease_seconds=60, max_lease_seconds=600,
        clock=lambda: NOW + timedelta(seconds=seconds),
    )


class Hooked:
    """Delegates to a collection; `after_find_one` / `after_find` run once after the read."""

    def __init__(self, collection, *, after_find_one=None, after_find=None):
        self.collection = collection
        self.after_find_one = after_find_one
        self.after_find = after_find

    def find_one(self, query):
        snapshot = self.collection.find_one(query)
        hook, self.after_find_one = self.after_find_one, None
        if hook:
            hook()
        return snapshot

    def find(self, query):
        snapshot = list(self.collection.find(query))
        hook, self.after_find = self.after_find, None
        if hook:
            hook()
        return iter(snapshot)

    def __getattr__(self, name):
        return getattr(self.collection, name)


def stored(collection, ident):
    return collection.find_one({"_id": ident})["resume"]


def test_an_older_renewal_never_shortens_a_newer_grant():
    collection, ident = seeded_job()
    plain = SimpleNamespace(applications=collection)
    # A reads at +50 (would grant +110); B extends the same lease to +115 before A writes.
    slow = SimpleNamespace(
        applications=Hooked(collection, after_find_one=lambda: renew(plain, ident, 55))
    )
    assert renew(slow, ident, 50) is True
    expiry = stored(collection, ident)["lease_expires_at"]
    assert expiry.replace(tzinfo=UTC) == NOW + timedelta(seconds=115)


def test_a_renewal_landing_between_stale_scan_and_cleanup_keeps_the_job_processing():
    collection, ident = seeded_job()
    plain = SimpleNamespace(applications=collection)
    outcome = {}
    # The reclaimer scans the expired lease at +61; a delayed heartbeat computed at +59
    # then writes +119 before the reclaimer's conditional cleanup write.
    reclaimer = SimpleNamespace(
        applications=Hooked(collection, after_find=lambda: outcome.update(renewed=renew(plain, ident, 59)))
    )
    assert process_one_resume(
        reclaimer, None, lease_seconds=60, max_attempts=1,
        clock=lambda: NOW + timedelta(seconds=61),
    ) is None
    resume = stored(collection, ident)
    assert outcome["renewed"] is True
    assert resume["processing_status"] == "processing"
    assert resume["lease_id"] == LEASE
    assert resume["lease_expires_at"].replace(tzinfo=UTC) == NOW + timedelta(seconds=119)
    assert "resume.attempts" not in resume and "attempts" not in resume


def test_a_renewal_arriving_after_cleanup_cannot_resurrect_the_job():
    collection, ident = seeded_job()
    plain = SimpleNamespace(applications=collection)
    outcome = {}

    def reclaim():
        process_one_resume(
            plain, None, lease_seconds=60, max_attempts=1,
            clock=lambda: NOW + timedelta(seconds=61),
        )

    delayed = SimpleNamespace(applications=Hooked(collection, after_find_one=reclaim))
    outcome["renewed"] = renew(delayed, ident, 59)
    resume = stored(collection, ident)
    assert outcome["renewed"] is False
    assert resume["processing_status"] == "failed"
    assert resume["anomaly_code"] == "PROCESSING_INTERRUPTED"
    assert "lease_id" not in resume and "lease_expires_at" not in resume
