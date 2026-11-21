"""Synthetic candidate-access fixtures; never sends external email."""

from contextlib import contextmanager
from datetime import UTC, datetime
import os
import re

from bson import ObjectId
from pydantic import SecretStr
import pytest

from tests.application_support import application_environment, synthetic_settings


class CaptureCodeSender:
    def __init__(self):
        self.messages = []
        self.failure = None

    def send_code(self, *, recipient, code, expires_in):
        if self.failure:
            raise self.failure
        self.messages.append((recipient, code, expires_in))
        return "accepted"


def candidate_settings(**overrides):
    values = dict(
        candidate_access_enabled=True,
        candidate_access_hmac_secret=SecretStr(
            "synthetic-candidate-hmac-secret-00000000000000"
        ),
        candidate_access_code_ttl_seconds=600,
        candidate_access_max_attempts=5,
        candidate_access_session_ttl_seconds=900,
        candidate_access_request_window_seconds=900,
        candidate_access_request_limit=3,
        candidate_access_request_cooldown_seconds=60,
        candidate_access_ip_request_limit=20,
    )
    values.update(overrides)
    return synthetic_settings(**values)


@contextmanager
def candidate_environment(monkeypatch, *, settings=None):
    from app import candidate_access
    import mongomock

    # TTL cleanup and endpoint expiry must observe the same injected clock.
    monkeypatch.setattr(
        mongomock, "utcnow", lambda: candidate_access.utcnow().replace(tzinfo=None)
    )
    sender = CaptureCodeSender()
    if settings is None:
        settings = candidate_settings()
    with application_environment(
        monkeypatch, settings=settings, candidate_code_sender=sender
    ) as (client, db, _, job_id, app):
        now = datetime.now(UTC)
        application_id = str(
            db.applications.insert_one(
                {
                    "job_id": ObjectId(job_id),
                    "candidate": {
                        "full_name": "Synthetic Candidate",
                        "email": "synthetic@example.com",
                    },
                    "state": "Applied",
                    "created_at": now,
                    "updated_at": now,
                    "_audit": [{"reason": "Synthetic internal-only reason"}],
                    "scorecards": [
                        {"justification": "Synthetic confidential feedback"}
                    ],
                    "resume": {
                        "processing_status": "failed",
                        "anomaly_code": "PDF_INVALID",
                    },
                }
            ).inserted_id
        )
        yield client, db, sender, application_id, app


def request_code(client, application_id, email="synthetic@example.com", **kwargs):
    return client.post(
        "/v1/candidate-access-requests",
        json={"application_id": application_id, "email": email},
        **kwargs,
    )


def exchange_code(client, application_id, code):
    return client.post(
        "/v1/candidate-access-sessions",
        json={"application_id": application_id, "code": code},
    )


def candidate_headers(token):
    return {"Authorization": "Bearer " + token}


def candidate_view(client, application_id, token):
    return client.get(
        f"/v1/applications/{application_id}/candidate-view",
        headers=candidate_headers(token),
    )


class SyntheticSesClient:
    def __init__(self, *, outcome="accepted", **overrides):
        from types import SimpleNamespace

        config = {
            "connect_timeout": 3,
            "read_timeout": 5,
            "retries": {"total_max_attempts": 1},
        }
        config.update(overrides)
        self.meta = SimpleNamespace(config=SimpleNamespace(**config))
        self.outcome = outcome
        self.payloads = []
        self.closed = False

    def close(self):
        self.closed = True

    def send_email(self, **payload):
        self.payloads.append(payload)
        if self.outcome == "timeout":
            raise TimeoutError("sensitive-provider-text")
        if self.outcome in ("MessageRejected", "Throttling"):
            error = RuntimeError("sensitive-provider-text")
            error.response = {"Error": {"Code": self.outcome}}
            raise error
        return (
            {"MessageId": "synthetic-message-id"} if self.outcome == "accepted" else {}
        )


@contextmanager
def candidate_runtime_environment(
    monkeypatch, *, settings=None, sdk=None, construction_error=None, sender=None
):
    """Exercise actual app composition with only external SES/MongoDB replaced."""
    from app import candidate_access, ses_client
    import mongomock

    monkeypatch.setattr(
        mongomock, "utcnow", lambda: candidate_access.utcnow().replace(tzinfo=None)
    )

    sdk = sdk or SyntheticSesClient()
    constructed = []

    def build(region):
        constructed.append(region)
        if construction_error is not None:
            raise construction_error
        return sdk

    monkeypatch.setattr(ses_client, "build_ses_client", build)
    settings = settings or candidate_settings(
        ses_region="eu-north-1", ses_sender_email="sender@example.com"
    )
    with application_environment(
        monkeypatch, settings=settings, candidate_code_sender=sender
    ) as (client, db, _, job_id, app):
        now = datetime.now(UTC)
        application_id = str(db.applications.insert_one({
            "job_id": ObjectId(job_id),
            "candidate": {"full_name": "Synthetic Candidate", "email": "synthetic@example.com"},
            "state": "Applied", "created_at": now, "updated_at": now,
            "_audit": [{"reason": "Synthetic internal-only reason"}],
        }).inserted_id)
        yield client, db, sdk, application_id, app, constructed


def local_candidate_mongo_uri():
    """Permit exactly one credential-free loopback seed before any client exists."""
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    if not re.fullmatch(r"mongodb://(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?/?", uri):
        pytest.fail("Candidate runtime integration requires one unauthenticated loopback MongoDB seed")
    return uri
