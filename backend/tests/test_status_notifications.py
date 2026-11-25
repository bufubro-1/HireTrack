import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Lock
from types import SimpleNamespace

import mongomock
import pytest
from bson import ObjectId
from pydantic import SecretStr
from pymongo.errors import ConfigurationError, OperationFailure
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern


NOW = datetime(2026, 11, 19, 12, tzinfo=UTC)


def application(db, *, status="pending"):
    application_id, event_id = ObjectId(), ObjectId()
    db.applications.insert_one({
        "_id": application_id,
        "candidate": {"email": "synthetic@example.com"},
        "state": "Screened",
        "_transitions": [{"reason": "Private synthetic reason"}],
        "_notification_events": [{
            "id": event_id, "application_id": application_id,
            "recipient_application_id": application_id, "transition": "Screened",
            "delivery_status": status, "created_at": NOW,
        }],
    })
    return application_id, event_id


class Ses:
    meta = SimpleNamespace(config=SimpleNamespace(
        retries={"total_max_attempts": 1}, connect_timeout=3, read_timeout=5,
    ))

    def __init__(self, outcomes):
        self.outcomes = iter(outcomes)
        self.lock = Lock()
        self.calls = []
        self.before_send = lambda: None

    def send_email(self, **payload):
        self.before_send()
        with self.lock:
            self.calls.append(payload)
            outcome = next(self.outcomes)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


class SesError(Exception):
    def __init__(self, code):
        super().__init__("Private synthetic SES detail")
        self.response = {"Error": {"Code": code}}


class ProcessEnded(BaseException):
    pass


def test_concurrent_dispatch_has_one_durable_attempt_and_one_safe_message():
    from app.status_notifications import SesStatusSender, dispatch_one, materialize

    db = mongomock.MongoClient().hiretrack
    application_id, event_id = application(db)
    original = db.applications.find_one()
    assert materialize(db, max_batch=5).inserted == 1
    assert materialize(db, max_batch=5).replayed == 1
    ses = Ses([{"MessageId": "synthetic-message-1"}])

    def check_attempt():
        current = db.notification_events.find_one({"_id": event_id})
        assert current["delivery_status"] == "sending"
        assert len(current["attempts"]) == 1

    ses.before_send = check_attempt
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: dispatch_one(db, sender, clock=lambda: NOW), range(4)))
    assert results.count("accepted") == 1
    assert len(ses.calls) == 1
    body = ses.calls[0]["Message"]["Body"]["Text"]["Data"]
    assert "Screened" in body and str(application_id) in body
    assert "Private synthetic reason" not in body
    assert db.applications.find_one() == original
    assert db.notification_events.find_one()["delivery_status"] == "accepted"
    assert "synthetic@example.com" not in repr(db.notification_events.find_one())


def test_known_non_acceptance_uses_three_attempts_and_stops():
    from app.status_notifications import SesStatusSender, dispatch_one, materialize

    db = mongomock.MongoClient().hiretrack
    _, event_id = application(db)
    materialize(db, max_batch=5)
    ses = Ses([SesError("Throttling")] * 3)
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    assert dispatch_one(db, sender, clock=lambda: NOW) == "pending"
    assert dispatch_one(db, sender, clock=lambda: NOW + timedelta(seconds=59)) is None
    assert dispatch_one(db, sender, clock=lambda: NOW + timedelta(seconds=60)) == "pending"
    assert dispatch_one(db, sender, clock=lambda: NOW + timedelta(seconds=360)) == "failed"
    assert dispatch_one(db, sender, clock=lambda: NOW + timedelta(hours=1)) is None
    canonical = db.notification_events.find_one({"_id": event_id})
    assert len(ses.calls) == len(canonical["attempts"]) == 3
    assert "Private synthetic SES detail" not in repr(canonical)


@pytest.mark.parametrize("failure", [TimeoutError("Private synthetic timeout"), ProcessEnded()])
def test_uncertain_or_interrupted_attempt_stays_held_until_authorized_resolution(failure):
    from app.status_notifications import SesStatusSender, dispatch_one, materialize, reconcile

    db = mongomock.MongoClient().hiretrack
    _, event_id = application(db)
    materialize(db, max_batch=5)
    ses = Ses([failure])
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    if isinstance(failure, ProcessEnded):
        with pytest.raises(ProcessEnded):
            dispatch_one(db, sender, clock=lambda: NOW)
        assert dispatch_one(db, sender, clock=lambda: NOW + timedelta(minutes=1)) == "unknown"
    else:
        assert dispatch_one(db, sender, clock=lambda: NOW) == "unknown"
    assert dispatch_one(db, sender, clock=lambda: NOW + timedelta(hours=1)) is None
    assert len(ses.calls) == 1
    event = db.notification_events.find_one({"_id": event_id})
    attempt_id = event["attempts"][-1]["id"]
    auth = {
        "authenticatedUsers": [{"user": "operator-1", "db": "admin"}],
        "authenticatedUserRoles": [{"role": "hiretrack_notification_operator", "db": db.name}],
    }
    kwargs = dict(
        event_id=event_id, attempt_id=attempt_id, disposition="accepted",
        evidence_reference="ticket-1", message_id="synthetic-message-2", now=NOW,
    )
    with pytest.raises(PermissionError):
        reconcile(db, auth={**auth, "authenticatedUserRoles": []}, **kwargs)
    assert reconcile(db, auth=auth, **kwargs)
    assert not reconcile(db, auth=auth, **kwargs)
    event = db.notification_events.find_one({"_id": event_id})
    assert event["delivery_status"] == "accepted"
    assert len(event["attempts"]) == len(event["reconciliations"]) == 1
    assert event["reconciliations"][0]["operator_id"] == "operator-1"


def test_discovery_preserves_legacy_sent_and_refuses_wrong_recipient():
    from app.status_notifications import materialize

    db = mongomock.MongoClient().hiretrack
    _, old_id = application(db, status="sent")
    app_id, bad_id = application(db)
    db.applications.update_one({"_id": app_id}, {"$set": {
        "_notification_events.0.recipient_application_id": ObjectId(),
    }})
    result = materialize(db, max_batch=5)
    assert db.notification_events.count_documents({}) == 0
    assert result.failures == [(str(app_id), 0, "invalid_intent")]
    assert old_id != bad_id


def test_dispatch_cli_is_disabled_before_constructing_service_clients(monkeypatch, capsys):
    from app import notification_dispatch as cli
    from tests.application_support import synthetic_settings

    def forbidden(*args, **kwargs):
        raise AssertionError("client constructed")

    monkeypatch.setattr(cli, "MongoClient", forbidden)
    monkeypatch.setattr(cli, "build_ses_client", forbidden)
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    assert cli.main(["dispatch", "--max-batch", "2"]) == 0
    assert "disabled" in capsys.readouterr().out.lower()
    monkeypatch.setattr(
        cli, "Settings", lambda: synthetic_settings(notification_dispatch_enabled=True),
    )
    assert cli.main(["dispatch", "--max-batch", "2"]) == 2
    assert "mongodb://" not in capsys.readouterr().err


def test_staff_feed_reads_canonical_status_with_no_recipient_or_provider_details(monkeypatch):
    from app.status_notifications import SesStatusSender, dispatch_one, materialize
    from tests.application_support import application_environment, staff_headers, synthetic_settings

    settings = synthetic_settings(notification_dispatch_enabled=True)
    with application_environment(monkeypatch, settings=settings) as (client, db, _, _, _):
        application_id, _ = application(db)
        materialize(db, max_batch=5)
        sender = SesStatusSender(Ses([{"MessageId": "synthetic-message-1"}]), "sender@example.com", allowed_recipients=["synthetic@example.com"])
        assert dispatch_one(db, sender, clock=lambda: NOW) == "accepted"
        headers, _ = staff_headers(db)
        url = f"/v1/applications/{application_id}/notification-events"
        assert client.get(url).status_code == 401
        response = client.get(url, headers=headers)
        assert response.status_code == 200
        item, = response.json()
        assert item["delivery_status"] == "accepted"
        assert set(item) == {"id", "application_id", "transition", "delivery_status", "created_at"}
        db.notification_events.update_one({}, {"$set": {"delivery_status": "synthetic-private-invalid"}})
        unavailable = client.get(url, headers=headers)
        assert unavailable.status_code == 503
        assert "synthetic-private-invalid" not in unavailable.text


def test_late_acceptance_cannot_replace_a_reconciled_attempt():
    from app.status_notifications import SesStatusSender, dispatch_one, materialize, reconcile

    db = mongomock.MongoClient().hiretrack
    _, event_id = application(db)
    materialize(db, max_batch=5)
    ses = Ses([{"MessageId": "synthetic-late-acceptance"}])
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    now = NOW
    reconciled = None

    def reconcile_in_flight():
        nonlocal now, reconciled
        now += timedelta(minutes=1)
        assert dispatch_one(db, sender, clock=lambda: now) == "unknown"
        event = db.notification_events.find_one({"_id": event_id})
        auth = {
            "authenticatedUsers": [{"user": "operator-1", "db": "admin"}],
            "authenticatedUserRoles": [{"role": "hiretrack_notification_operator", "db": db.name}],
        }
        assert reconcile(
            db, auth=auth, event_id=event_id, attempt_id=event["attempts"][-1]["id"],
            disposition="accepted", evidence_reference="ticket-1",
            message_id="synthetic-late-acceptance", now=now,
        )
        reconciled = db.notification_events.find_one({"_id": event_id})

    ses.before_send = reconcile_in_flight
    assert dispatch_one(db, sender, clock=lambda: now) == "superseded"
    assert len(ses.calls) == 1
    assert db.notification_events.find_one({"_id": event_id}) == reconciled


def test_response_after_lease_expiry_goes_to_unknown_without_a_reaper():
    from app.status_notifications import SesStatusSender, dispatch_one, materialize

    db = mongomock.MongoClient().hiretrack
    _, event_id = application(db)
    materialize(db, max_batch=5)
    now = NOW
    ses = Ses([SesError("Throttling")])

    def expire():
        nonlocal now
        now += timedelta(minutes=1)

    ses.before_send = expire
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    assert dispatch_one(db, sender, clock=lambda: now) == "unknown"
    assert dispatch_one(db, sender, clock=lambda: now + timedelta(hours=1)) is None
    assert db.notification_events.find_one({"_id": event_id})["delivery_status"] == "unknown"
    assert len(ses.calls) == 1


def test_dispatch_requests_majority_source_reads_and_journaled_majority_claims(monkeypatch):
    from app.status_notifications import dispatch_one, materialize, SesStatusSender

    db = mongomock.MongoClient().hiretrack
    application(db)
    options = []
    original = mongomock.Collection.with_options

    def capture(collection, **kwargs):
        options.append((collection.name, kwargs))
        return original(collection, **kwargs)

    monkeypatch.setattr(mongomock.Collection, "with_options", capture)
    materialize(db, max_batch=5)
    ses = Ses([{"MessageId": "synthetic"}])
    dispatch_one(db, SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"]), clock=lambda: NOW)
    assert [name for name, opts in options if opts.get("read_concern") == ReadConcern("majority")].count("applications") == 2
    assert [name for name, opts in options if opts.get("write_concern") == WriteConcern(w="majority", j=True)] == [
        "notification_events", "notification_events",
    ]


def test_operator_cli_requires_authenticated_role_and_records_actual_identity(monkeypatch, capsys):
    from app import notification_dispatch as cli
    from app.status_notifications import SesStatusSender, dispatch_one, materialize
    from tests.application_support import synthetic_settings

    mongo = mongomock.MongoClient()
    db = mongo.hiretrack_applications_test
    _, event_id = application(db)
    materialize(db, max_batch=5)
    sender = SesStatusSender(Ses([TimeoutError()]), "sender@example.com", allowed_recipients=["synthetic@example.com"])
    assert dispatch_one(db, sender, clock=lambda: NOW) == "unknown"
    attempt_id = db.notification_events.find_one()["attempts"][0]["id"]
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    monkeypatch.setattr(cli, "MongoClient", lambda *args, **kwargs: mongo)
    auth = {
        "authenticatedUsers": [{"user": "synthetic-operator", "db": "admin"}],
        "authenticatedUserRoles": [],
    }
    monkeypatch.setattr(type(db), "command", lambda self, command: {"authInfo": auth})
    assert cli.main(["inspect", "--event-id", str(event_id)]) == 2
    auth["authenticatedUserRoles"] = [{"role": "hiretrack_notification_operator", "db": "admin"}]
    assert cli.main(["inspect", "--event-id", str(event_id)]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "event_id": str(event_id), "attempt_id": str(attempt_id), "delivery_status": "unknown",
    }
    assert cli.main([
        "reconcile", "--event-id", str(event_id), "--attempt-id", str(attempt_id),
        "--disposition", "failed", "--evidence-reference", "ticket-2",
    ]) == 0
    event = db.notification_events.find_one()
    assert event["delivery_status"] == "failed"
    assert event["reconciliations"][0]["operator_id"] == "synthetic-operator"


def test_sender_holds_unapproved_recipient_before_ses_side_effect():
    from app.status_notifications import SesStatusSender, dispatch_one, materialize

    db = mongomock.MongoClient().hiretrack
    application(db)
    materialize(db, max_batch=5)
    ses = Ses([])
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["approved@example.com"])
    assert dispatch_one(db, sender, clock=lambda: NOW) == "failed"
    assert not ses.calls


@pytest.mark.parametrize("recovered", [False, True])
def test_acceptance_after_lease_expiry_exposes_message_id_only_to_operator(monkeypatch, capsys, recovered):
    from app import notification_dispatch as cli
    from app.status_notifications import SesStatusSender, dispatch_one, materialize
    from tests.application_support import synthetic_settings

    mongo = mongomock.MongoClient()
    db = mongo[synthetic_settings().mongodb_database]
    _, event_id = application(db)
    materialize(db, max_batch=5)
    now = NOW
    ses = Ses([{"MessageId": "synthetic-late-message"}])

    def expire():
        nonlocal now
        now += timedelta(minutes=1)
        if recovered:
            assert dispatch_one(db, sender, clock=lambda: now) == "unknown"

    ses.before_send = expire
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    assert dispatch_one(db, sender, clock=lambda: now) == "unknown"
    event = db.notification_events.find_one({"_id": event_id})
    assert event["delivery_status"] == "unknown"
    assert len(ses.calls) == 1
    assert event["attempts"][-1]["outcome"] == "unknown"
    assert event["attempts"][-1]["message_id"] == "synthetic-late-message"

    auth = {
        "authenticatedUsers": [{"user": "synthetic-operator", "db": "admin"}],
        "authenticatedUserRoles": [],
    }
    monkeypatch.setattr(cli, "Settings", synthetic_settings)
    monkeypatch.setattr(cli, "MongoClient", lambda *args, **kwargs: mongo)
    monkeypatch.setattr(type(db), "command", lambda self, command: {"authInfo": auth})
    arguments = ["inspect", "--event-id", str(event_id)]
    assert cli.main(arguments) == 2
    denied = capsys.readouterr()
    assert not denied.out
    assert "synthetic-late-message" not in denied.err

    auth["authenticatedUserRoles"] = [{"role": "hiretrack_notification_operator", "db": "admin"}]
    assert cli.main(arguments) == 0
    assert json.loads(capsys.readouterr().out) == {
        "event_id": str(event_id),
        "attempt_id": str(event["attempts"][-1]["id"]),
        "delivery_status": "unknown",
        "message_id": "synthetic-late-message",
    }


@pytest.mark.parametrize("lease_state", ["active", "expired", "recovered"])
def test_database_error_before_send_is_retryable_without_an_ses_call(monkeypatch, lease_state):
    from pymongo.errors import AutoReconnect

    from app.status_notifications import SesStatusSender, dispatch_one, materialize

    db = mongomock.MongoClient().hiretrack
    _, event_id = application(db)
    materialize(db, max_batch=5)
    ses = Ses([{"MessageId": "synthetic-message-1"}])
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    collection = type(db.applications)
    original = collection.find_one
    failures = iter([AutoReconnect("synthetic private detail")])
    now = NOW

    def flaky_find_one(self, *args, **kwargs):
        nonlocal now
        if self.name == "applications":
            failure = next(failures, None)
            if failure is not None:
                if lease_state != "active":
                    now += timedelta(minutes=1)
                if lease_state == "recovered":
                    assert dispatch_one(db, sender, clock=lambda: now) == "unknown"
                raise failure
        return original(self, *args, **kwargs)

    monkeypatch.setattr(collection, "find_one", flaky_find_one)
    assert dispatch_one(db, sender, clock=lambda: now) == "pending"
    event = db.notification_events.find_one({"_id": event_id})
    assert event["attempts"][-1]["outcome"] == "retryable"
    assert ses.calls == []
    assert dispatch_one(db, sender, clock=lambda: now + timedelta(seconds=59)) is None
    assert dispatch_one(db, sender, clock=lambda: now + timedelta(seconds=60)) == "accepted"
    assert len(ses.calls) == 1


@pytest.fixture(params=["mock", "mongodb"])
def reconciliation_db(request):
    if request.param == "mock":
        yield mongomock.MongoClient().hiretrack
        return

    from pymongo import MongoClient

    from tests.candidate_access_support import local_candidate_mongo_uri

    with MongoClient(local_candidate_mongo_uri(), serverSelectionTimeoutMS=3000) as mongo:
        db = mongo[f"hiretrack_synthetic_reconciliation_{ObjectId()}"]
        try:
            yield db
        finally:
            mongo.drop_database(db.name)


@pytest.mark.parametrize("racing", [False, True])
def test_reconciliation_cannot_retry_an_attempt_with_late_acceptance(monkeypatch, reconciliation_db, racing):
    from app.status_notifications import SesStatusSender, dispatch_one, materialize, reconcile

    db = reconciliation_db
    _, event_id = application(db)
    materialize(db, max_batch=5)
    ses = Ses([TimeoutError("Synthetic timeout")])
    sender = SesStatusSender(ses, "sender@example.com", allowed_recipients=["synthetic@example.com"])
    assert dispatch_one(db, sender, clock=lambda: NOW) == "unknown"
    collection = db.notification_events
    attempt = collection.find_one({"_id": event_id})["attempts"][-1]
    message_id = "synthetic-late-message"
    auth = {
        "authenticatedUsers": [{"user": "operator-1", "db": "admin"}],
        "authenticatedUserRoles": [{"role": "hiretrack_notification_operator", "db": db.name}],
    }
    kwargs = dict(
        auth=auth, event_id=event_id, attempt_id=attempt["id"],
        evidence_reference="ticket-1", now=NOW,
    )

    def record_acceptance():
        collection.update_one({"_id": event_id}, {"$set": {"attempts.0.message_id": message_id}})

    if racing:
        original = type(collection).find_one

        def find_before_acceptance(self, *args, **kwargs):
            event = original(self, *args, **kwargs)
            if self.name == collection.name:
                record_acceptance()
            return event

        with monkeypatch.context() as patch:
            patch.setattr(type(collection), "find_one", find_before_acceptance)
            assert not reconcile(db, disposition="retryable", **kwargs)
    else:
        record_acceptance()
        assert not reconcile(db, disposition="retryable", **kwargs)

    assert not reconcile(db, disposition="accepted", message_id="different-message", **kwargs)
    assert reconcile(db, disposition="accepted", message_id=message_id, **kwargs)
    assert len(ses.calls) == 1


SYNTHETIC_URI = "mongodb://synthetic-user:synthetic-password@db.example.invalid/hiretrack"
SYNTHETIC_DETAIL = "synthetic internal detail"


@pytest.mark.parametrize(
    "stage, failure, error, code",
    [
        ("config", None, "ValueError", None),
        ("client", ConfigurationError(f"{SYNTHETIC_DETAIL} {SYNTHETIC_URI}"), "ConfigurationError", None),
        ("materialize", OperationFailure(f"{SYNTHETIC_DETAIL} synthetic@example.com", code=8000), "OperationFailure", 8000),
        ("dispatch", OperationFailure(f"{SYNTHETIC_DETAIL} synthetic@example.com", code=13), "OperationFailure", 13),
    ],
)
def test_dispatch_cli_failure_names_the_stage_and_error_without_details(
    monkeypatch, capsys, stage, failure, error, code,
):
    from app import notification_dispatch as cli
    from tests.application_support import synthetic_settings

    ses = {"ses_region": "eu-north-1", "ses_sender_email": "sender@example.com",
           "notification_synthetic_recipients": "synthetic@example.com"}
    if stage == "config":
        ses = {}
    monkeypatch.setattr(cli, "Settings", lambda: synthetic_settings(
        notification_dispatch_enabled=True, mongodb_uri=SecretStr(SYNTHETIC_URI), **ses,
    ))
    monkeypatch.setattr(cli, "build_ses_client", lambda region: Ses([]))

    def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(cli, "MongoClient", fail if stage == "client" else lambda *a, **k: mongomock.MongoClient())
    monkeypatch.setattr(cli, "materialize", fail if stage == "materialize" else (
        lambda db, **kwargs: SimpleNamespace(inserted=0, replayed=0, failures=0, next_cursor=None)))
    monkeypatch.setattr(cli, "dispatch_one", fail)

    assert cli.main(["dispatch", "--max-batch", "1"]) == 2
    captured = capsys.readouterr()
    assert not captured.out
    line = captured.err.strip()
    assert line.startswith("Status notification command unavailable; verify inputs and privileges.")
    assert f"stage={stage}" in line and f"error={error}" in line
    assert (f"code={code}" in line) if code is not None else ("code=" not in line)
    for secret in (SYNTHETIC_URI, "mongodb://", "synthetic-password", "synthetic@example.com", SYNTHETIC_DETAIL):
        assert secret not in line
