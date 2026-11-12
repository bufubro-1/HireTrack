"""DEL-03-02 / FR-05, NFR-06: renewable, bounded worker claims (synthetic data only)."""

from datetime import UTC, datetime, timedelta

from app.ai.anomalies import StageStatus
from app.ai.pdf_extraction import ExtractionResult
from app.resume_processing import process_one_resume, renew_lease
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
