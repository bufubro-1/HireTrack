"""Opt-in worker evidence against an isolated localhost MongoDB (DEL-03-02 gate).

The mongomock suites prove the logic with deterministic interleavings; this file runs the same
worker, renewal and publication paths against a real MongoDB server with real threads, so the
atomicity of the claim, the fenced publication and the stale-cleanup revalidation are exercised by
the database itself. It is skipped unless HIRETRACK_TEST_MONGO_URI points to an unauthenticated
localhost-only server. Each test uses its own randomly named database and drops it afterwards.
Synthetic data and the mock provider only.

What this is not: evidence from the deployment target. It says nothing about Atlas, network
latency, the EC2 host clock, the operator's index or privileges, or a live provider.
"""

import os
import secrets
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from threading import Barrier
from types import SimpleNamespace

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from pydantic import SecretStr
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from pymongo.uri_parser import parse_uri

from app.applications import utcnow
from app.assessment_worker import process_one_assessment
from app.main import create_app
from app.resume_processing import claim_resume_job, renew_lease
from app.runtime_indexes import prepare_application_indexes, verify_application_indexes
from tests.ai.synthetic_pdf import LONG_EN, make_pdf
from tests.application_support import MemoryResumeStore, accepted_resume, staff_headers, synthetic_settings
from tests.requirements.test_del0302_lease_renewal import Hooked
from tests.requirements.test_del0302_assessment_worker import (
    NOW,
    POLICY,
    PREFERRED,
    REQUIRED,
    Clock,
    Crash,
    HookedProvider,
    candidate_profile,
    crash_on_publication,
    human_state,
    wrapped,
)
from app.ai.provider import MockProvider

WORKERS = 8


LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}


def _require_one_loopback_seed(uri):
    """Validate what PyMongo will connect to, not what urlsplit() reports first.

    urlsplit() sees only the first host of a seed list, while PyMongo treats every host as a
    connection seed. The URI is therefore parsed the way PyMongo parses it, and exactly one plain
    loopback seed is allowed: no seed list, credentials, database path or options. The offline
    parser makes no connection, and the messages never echo the value.
    """

    try:
        if not uri.startswith("mongodb://"):
            raise ValueError
        parsed = parse_uri(uri, warn=False)
    except Exception:  # noqa: BLE001 - any parse failure means the value is not acceptable
        pytest.fail("Worker integration requires one unauthenticated localhost-only MongoDB seed")
    nodes = parsed["nodelist"]
    if (
        len(nodes) != 1
        or nodes[0][0] not in LOOPBACK_HOSTS
        or parsed["username"]
        or parsed["password"]
        or parsed["database"]
        or parsed["collection"]
        or parsed["options"]
    ):
        pytest.fail("Worker integration requires one unauthenticated localhost-only MongoDB seed")


def _uri():
    uri = os.environ.get("HIRETRACK_TEST_MONGO_URI")
    if not uri:
        pytest.skip("Set HIRETRACK_TEST_MONGO_URI to an isolated local MongoDB")
    _require_one_loopback_seed(uri)
    return uri


# --- the localhost-only guard (connection-free; runs without MongoDB) ----------------


def test_the_guard_skips_when_the_variable_is_absent(monkeypatch):
    monkeypatch.delenv("HIRETRACK_TEST_MONGO_URI", raising=False)
    with pytest.raises(pytest.skip.Exception):
        _uri()


@pytest.mark.parametrize(
    "uri",
    [
        "mongodb://127.0.0.1:27017",
        "mongodb://127.0.0.1",
        "mongodb://localhost:28417/",
        "mongodb://[::1]:27017",
        "mongodb://LOCALHOST:27017",
    ],
)
def test_the_guard_accepts_one_loopback_seed(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    assert _uri() == uri


@pytest.mark.parametrize(
    "uri",
    [
        # urlsplit() reports only the first host; PyMongo treats every host as a connection seed.
        "mongodb://127.0.0.1:27017,remote.example.test:27017",
        "mongodb://localhost:27017,remote.example.test:27017",
        "mongodb://remote.example.test:27017,127.0.0.1:27017",
        "mongodb://127.0.0.1:27017,127.0.0.1:27018",  # a seed list at all is refused
        "mongodb://127.0.0.1:27017,",
        "mongodb://remote.example.test:27017",
        "mongodb://0.0.0.0:27017",
        "mongodb://127.0.0.2:27017",
        "mongodb://user:secret@127.0.0.1:27017",
        "mongodb://user@127.0.0.1:27017",
        "mongodb://127.0.0.1:27017/synthetic_db",
        "mongodb://127.0.0.1:27017/?directConnection=true",
        "mongodb://127.0.0.1:27017/?replicaSet=rs0",
        "mongodb://127.0.0.1:99999",
        "mongodb+srv://localhost",
        "http://127.0.0.1:27017",
        "127.0.0.1:27017",
        "mongodb://",
    ],
)
def test_the_guard_refuses_anything_but_one_plain_loopback_seed(monkeypatch, uri):
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", uri)
    with pytest.raises(pytest.fail.Exception) as caught:
        _uri()
    assert "secret" not in str(caught.value) and "remote.example.test" not in str(caught.value)


def test_a_refused_uri_never_reaches_a_client(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("a MongoClient must not be built for a refused URI")

    monkeypatch.setattr(sys.modules[__name__], "MongoClient", forbidden)
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", "mongodb://127.0.0.1:27017,remote.example.test:27017")
    with pytest.raises(pytest.fail.Exception):
        with real_environment():
            pass


SEED = "mongodb://127.0.0.1:27017"


STANDALONE = {"isWritablePrimary": True, "maxWireVersion": 21, "ok": 1.0}  # what mongod answers to hello


def _fixture_with_fakes(monkeypatch, *, prepare=None, create=None, hello=None, real_app=False):
    """Run real_environment() against recording stand-ins, so nothing connects anywhere.

    With real_app=True the real create_app() and its startup run on top of a fake driver client, to
    show what the application would build from the fixture's settings.
    """

    from unittest.mock import MagicMock

    client = MagicMock()
    client.admin.command.return_value = STANDALONE if hello is None else hello
    factory = MagicMock(return_value=client)
    monkeypatch.setattr(sys.modules[__name__], "MongoClient", factory)
    monkeypatch.setattr(sys.modules[__name__], "prepare_application_indexes", prepare or (lambda collection: None))
    if real_app:
        monkeypatch.setattr("app.main.MongoClient", MagicMock())
    else:
        monkeypatch.setattr(sys.modules[__name__], "create_app", create or (lambda settings, **options: object()))
    monkeypatch.setenv("HIRETRACK_TEST_MONGO_URI", SEED)
    return client, factory


class _Stop(Exception):
    pass


def test_both_clients_are_pinned_to_the_validated_seed(monkeypatch):
    """A replica-set member could advertise other hosts; direct connection keeps PyMongo on the seed."""

    seen = {}

    def stop_at_the_api(settings, **options):
        seen["api"] = settings.mongodb_uri.get_secret_value()
        raise _Stop

    client, factory = _fixture_with_fakes(monkeypatch, create=stop_at_the_api)
    with pytest.raises(_Stop):
        with real_environment():
            pass
    (call,) = factory.call_args_list
    fixture_uri = call.args[0]
    assert seen["api"] == fixture_uri  # the API client is built from the same pinned URI
    parsed = parse_uri(fixture_uri, warn=False)
    assert parsed["nodelist"] == [("127.0.0.1", 27017)]
    assert parsed["options"] == {"directConnection": True}
    assert call.kwargs["tz_aware"] is True


def test_the_pinned_uri_makes_the_driver_ignore_advertised_peers():
    from pymongo import MongoClient as RealClient

    pinned = _pinned(SEED)
    plain = RealClient(SEED, connect=False)
    direct = RealClient(pinned, connect=False)
    try:
        assert plain.options.direct_connection is None  # discovery would follow advertised members
        assert direct.options.direct_connection is True
    finally:
        plain.close()
        direct.close()


@pytest.mark.parametrize("uri", [SEED, SEED + "/"])
def test_pinning_adds_only_the_direct_connection_option(uri):
    assert _pinned(uri) == SEED + "/?directConnection=true"


def test_a_failure_in_the_setup_writes_still_drops_the_database_and_closes_the_client(monkeypatch):
    def fail_after_the_index(collection):
        raise RuntimeError("synthetic setup failure")

    client, _ = _fixture_with_fakes(monkeypatch, prepare=fail_after_the_index)
    with pytest.raises(RuntimeError, match="synthetic setup failure"):
        with real_environment():
            pass
    (dropped,) = client.drop_database.call_args_list
    assert dropped.args[0].startswith("hiretrack_synthetic_worker_")
    client.__getitem__.assert_called_once_with(dropped.args[0])  # the database that was written to
    client.close.assert_called_once_with()


def test_the_client_closes_even_when_dropping_the_database_fails(monkeypatch):
    def fail_after_the_index(collection):
        raise RuntimeError("synthetic setup failure")

    client, _ = _fixture_with_fakes(monkeypatch, prepare=fail_after_the_index)
    client.drop_database.side_effect = OSError("synthetic drop failure")
    with pytest.raises(OSError):
        with real_environment():
            pass
    client.close.assert_called_once_with()


def test_a_failure_while_building_the_api_also_cleans_up(monkeypatch):
    def broken_app(settings, **options):
        raise _Stop

    client, _ = _fixture_with_fakes(monkeypatch, create=broken_app)
    with pytest.raises(_Stop):
        with real_environment():
            pass
    client.drop_database.assert_called_once()
    client.close.assert_called_once_with()


def _pinned(uri):
    """The validated seed with direct connection, so PyMongo never follows advertised members.

    The guard validates only the seed the user supplied; a replica-set member could advertise
    non-loopback peers that default discovery would then register and contact.
    """

    return uri.rstrip("/") + "/?directConnection=true"


# --- the server must be a writable standalone, checked before anything is written ----------------------

REJECTED_TOPOLOGIES = {
    "replica set primary": {"isWritablePrimary": True, "setName": "rs0", "hosts": ["a:27017"]},
    "replica set flag": {"isWritablePrimary": True, "isreplicaset": True},
    "sharded router": {"isWritablePrimary": True, "msg": "isdbgrid"},
    "load balanced": {"isWritablePrimary": True, "serviceId": "000000000000000000000000"},
    "secondary": {"isWritablePrimary": False, "secondary": True},
    "not writable": {"isWritablePrimary": False},
    "no writable flag": {"ok": 1.0},
    "writable flag not true": {"isWritablePrimary": "yes"},
}


@pytest.mark.parametrize("topology", sorted(REJECTED_TOPOLOGIES))
def test_a_topology_that_is_not_a_writable_standalone_is_refused_before_any_write(monkeypatch, topology):
    """A replica-set primary replicates the fixture's writes and a mongos routes them to shards."""

    def never(*args, **kwargs):
        raise AssertionError("a setup write happened on a rejected topology")

    client, factory = _fixture_with_fakes(monkeypatch, hello=REJECTED_TOPOLOGIES[topology], prepare=never, create=never)
    with pytest.raises(pytest.fail.Exception, match="standalone"):
        with real_environment():
            pass
    client.admin.command.assert_called_once_with("hello")  # the only thing asked of the server
    client.__getitem__.assert_not_called()  # no database or collection was touched
    client.drop_database.assert_not_called()  # not even the cleanup, which is itself a write
    client.close.assert_called_once_with()


def test_the_refusal_names_no_server_detail(monkeypatch):
    client, _ = _fixture_with_fakes(monkeypatch, hello={"isWritablePrimary": True, "setName": "synthetic-set-name"})
    with pytest.raises(pytest.fail.Exception) as caught:
        with real_environment():
            pass
    assert "synthetic-set-name" not in str(caught.value) and "27017" not in str(caught.value)


def test_a_standalone_proceeds_and_is_cleaned_up_after_setup_begins(monkeypatch):
    def fail_after_the_index(collection):
        raise RuntimeError("synthetic setup failure")

    client, _ = _fixture_with_fakes(monkeypatch, prepare=fail_after_the_index)
    with pytest.raises(RuntimeError, match="synthetic setup failure"):
        with real_environment():
            pass
    client.admin.command.assert_called_once_with("hello")
    client.drop_database.assert_called_once()
    client.close.assert_called_once_with()


def test_an_unreachable_server_is_not_dropped_from_and_the_client_still_closes(monkeypatch):
    client, _ = _fixture_with_fakes(monkeypatch)
    client.admin.command.side_effect = OSError("synthetic unreachable")
    with pytest.raises(OSError):
        with real_environment():
            pass
    client.drop_database.assert_not_called()
    client.close.assert_called_once_with()


# --- the fixture ignores the process environment's AWS settings ------------------------------------

def _partial_s3_environment(monkeypatch):
    monkeypatch.setenv("S3_REGION", "eu-north-1")  # without the bucket: create_app() would abort


def _complete_aws_environment(monkeypatch):
    from app import candidate_access as policy

    for name, value in {
        "S3_REGION": "eu-north-1",
        "S3_RESUME_BUCKET": "synthetic-resume-bucket",
        "SES_REGION": "eu-north-1",
        "SES_SENDER_EMAIL": "synthetic-sender@example.com",
        "CANDIDATE_ACCESS_ENABLED": "true",
        "CANDIDATE_ACCESS_HMAC_SECRET": "synthetic-candidate-access-secret-0123456789",
        "CANDIDATE_ACCESS_CODE_TTL_SECONDS": policy.CODE_TTL,
        "CANDIDATE_ACCESS_MAX_ATTEMPTS": policy.MAX_ATTEMPTS,
        "CANDIDATE_ACCESS_SESSION_TTL_SECONDS": policy.SESSION_TTL,
        "CANDIDATE_ACCESS_REQUEST_WINDOW_SECONDS": policy.WINDOW,
        "CANDIDATE_ACCESS_REQUEST_LIMIT": policy.REQUEST_LIMIT,
        "CANDIDATE_ACCESS_REQUEST_COOLDOWN_SECONDS": policy.COOLDOWN,
        "CANDIDATE_ACCESS_IP_REQUEST_LIMIT": policy.IP_LIMIT,
    }.items():
        monkeypatch.setenv(name, str(value))


def test_a_region_only_s3_setting_in_the_environment_does_not_abort_the_fixture(monkeypatch):
    _partial_s3_environment(monkeypatch)
    _fixture_with_fakes(monkeypatch, real_app=True)
    with real_environment() as (client, db, store, job_id):
        assert store is not None  # the in-memory store, not an S3 adapter


def test_complete_aws_settings_in_the_environment_never_reach_an_aws_factory(monkeypatch):
    _complete_aws_environment(monkeypatch)
    _fixture_with_fakes(monkeypatch, real_app=True)

    def forbidden(*args, **kwargs):
        raise AssertionError("an AWS factory was reached from the fixture")

    for name in ("configured_resume_store", "configured_candidate_code_sender", "close_candidate_ses_client"):
        monkeypatch.setattr(f"app.main.{name}", forbidden)
    with real_environment():
        pass


def test_the_fixture_settings_carry_no_aws_configuration_whatever_the_environment_holds(monkeypatch):
    _complete_aws_environment(monkeypatch)
    settings = _fixture_settings(SEED, "hiretrack_synthetic_worker_0123456789abcdef")
    assert (settings.s3_region, settings.s3_resume_bucket) == (None, None)
    assert (settings.ses_region, settings.ses_sender_email) == (None, None)
    assert settings.candidate_access_enabled is False
    assert settings.mongodb_uri.get_secret_value() == SEED and settings.mongodb_database.endswith("0123456789abcdef")


def _require_writable_standalone(mongo):
    """Refuse anything but a writable standalone server, asking it only `hello` (no write).

    Direct connection keeps the client on the seed, but a replica-set primary would still replicate
    the fixture's writes and a local mongos would route them to shards. The message names no server
    detail.
    """

    hello = mongo.admin.command("hello")
    if (
        hello.get("isWritablePrimary") is not True
        or "setName" in hello
        or hello.get("isreplicaset")
        or hello.get("msg") == "isdbgrid"
        or "serviceId" in hello
    ):
        pytest.fail("Worker integration requires a writable standalone MongoDB server")


def _fixture_settings(uri, name):
    """Application settings for the fixture that ignore any AWS configuration in the environment.

    Explicit values win over environment variables, so a region-only S3 setting cannot abort startup
    and a complete S3, candidate-access or SES setting cannot make the application build an AWS client.
    """

    return synthetic_settings(
        mongodb_uri=SecretStr(uri),
        mongodb_database=name,
        s3_region=None,
        s3_resume_bucket=None,
        ses_region=None,
        ses_sender_email=None,
        candidate_access_enabled=False,
    )


@contextmanager
def real_environment():
    uri = _pinned(_uri())
    mongo = MongoClient(uri, serverSelectionTimeoutMS=3000, tz_aware=True)
    try:  # the client always closes
        _require_writable_standalone(mongo)  # before anything is written, or dropped
        name = "hiretrack_synthetic_worker_" + secrets.token_hex(8)
        try:  # from here on, whatever fails, the synthetic database is dropped
            db = mongo[name]
            # Current intake verifies the approved application indexes and refuses (503) without them;
            # prepare them in this randomly named synthetic database only.
            prepare_application_indexes(db.applications)
            store = MemoryResumeStore()
            job_id = db.job_requisitions.insert_one(
                {
                    "status": "published",
                    "title": "Synthetic opening",
                    "qualifications": {"required": REQUIRED, "preferred": PREFERRED},
                }
            ).inserted_id
            app = create_app(_fixture_settings(uri, name), resume_store=store)
            with TestClient(app) as client:
                yield client, db, store, str(job_id)
        finally:
            mongo.drop_database(name)
    finally:
        mongo.close()


def accepted(client, store, job_id):
    return accepted_resume(client, store, job_id, make_pdf([LONG_EN]))[0]


def work(db, store, provider=None, clock=None):
    return process_one_assessment(
        db,
        store,
        provider or MockProvider(candidate_profile()),
        policy=POLICY,
        real_data=False,
        clock=clock or utcnow,
        sleep=lambda seconds: None,
    )


def assert_native_types(db, app_id):
    """The identifiers the reader and the cleanup rely on round-trip as BSON ObjectIds."""
    resume = db.applications.find_one({"_id": app_id})["resume"]
    assert isinstance(resume["assessment_id"], ObjectId)
    document = db.ai_assessments.find_one({"_id": resume["assessment_id"]})
    assert isinstance(document["_id"], ObjectId) and document["application_id"] == app_id
    assert isinstance(document["application_id"], ObjectId) and isinstance(document["run_id"], str)
    assert isinstance(document["created_at"], datetime) and document["created_at"].tzinfo is not None


def test_the_isolated_database_carries_the_approved_application_indexes_and_intake_accepts():
    """Intake is fail-closed without them, so the fixture prepares them in its own database only."""

    with real_environment() as (client, db, store, job_id):
        verify_application_indexes(db.applications)  # raises when an approved index is missing
        assert accepted(client, store, job_id)  # the actual intake path, not a bypass


# --- competition for the claim -------------------------------------------------


def test_many_workers_race_for_one_job_and_exactly_one_publishes():
    with real_environment() as (client, db, store, job_id):
        app_id = accepted(client, store, job_id)
        barrier = Barrier(WORKERS)

        def run(_):
            barrier.wait(timeout=10)
            return work(db, store)

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            results = list(pool.map(run, range(WORKERS)))
        finished = [r for r in results if r is not None]
        assert len(finished) == 1 and finished[0]["committed"] is True
        resume = db.applications.find_one({"_id": app_id})["resume"]
        assert resume["attempt"] == 1 and resume["processing_status"] == "completed"
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1
        assert_native_types(db, app_id)


def test_many_jobs_and_many_workers_process_each_job_exactly_once():
    with real_environment() as (client, db, store, job_id):
        app_ids = [accepted(client, store, job_id) for _ in range(WORKERS)]
        barrier = Barrier(WORKERS)

        def drain(_):
            barrier.wait(timeout=10)
            done = []
            while (result := work(db, store)) is not None:
                done.append(result)
            return done

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            results = [r for batch in pool.map(drain, range(WORKERS)) for r in batch]
        assert len(results) == len(app_ids) and all(r["committed"] for r in results)
        assert len({r["application_id"] for r in results}) == len(app_ids)
        for app_id in app_ids:
            assert db.applications.find_one({"_id": app_id})["resume"]["attempt"] == 1
            assert db.ai_assessments.count_documents({"application_id": app_id}) == 1
            assert_native_types(db, app_id)


def test_workers_racing_to_recover_one_expired_claim_produce_a_single_result():
    with real_environment() as (client, db, store, job_id):
        app_id = accepted(client, store, job_id)
        # A worker claims the job and disappears; its lease is then expired for everyone else.
        abandoned = claim_resume_job(db, lease_seconds=60, max_attempts=3, clock=lambda: NOW)
        assert abandoned is not None
        late = Clock()
        late.advance(61)
        barrier = Barrier(WORKERS)

        def run(_):
            barrier.wait(timeout=10)
            return work(db, store, clock=late)

        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            results = list(pool.map(run, range(WORKERS)))
        finished = [r for r in results if r is not None]
        assert len(finished) == 1 and finished[0]["committed"] is True
        doc = db.applications.find_one({"_id": app_id})
        assert doc["resume"]["attempt"] == 2 and doc["resume"]["processing_status"] == "completed"
        assert [a["status"] for a in doc["resume"]["attempts"]] == ["failed", "completed"]
        interruptions = [e for e in doc["_audit"] if e["action"] == "ai.text_extraction.failed"]
        assert len(interruptions) == 1  # the expired claim was closed once, not once per racer
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1
        assert_native_types(db, app_id)


# --- stale and interrupted attempts ---------------------------------------------


def test_a_stale_worker_cannot_replace_the_published_assessment():
    with real_environment() as (client, db, store, job_id):
        app_id = accepted(client, store, job_id)
        before, clock, winner = human_state(db), Clock(), {}

        def take_over():
            clock.advance(61)  # the first worker's lease has expired without it noticing
            winner["result"] = work(db, store, clock=clock)

        stale = work(db, store, HookedProvider(on_assess=take_over), clock)
        assert stale["committed"] is False and winner["result"]["committed"] is True
        resume = db.applications.find_one({"_id": app_id})["resume"]
        documents = list(db.ai_assessments.find({"application_id": app_id}))
        assert sorted(d["attempt"] for d in documents) == [1, 2]  # the stale one is an orphan
        assert db.ai_assessments.find_one({"_id": resume["assessment_id"]})["attempt"] == 2
        assert [a["status"] for a in resume["attempts"]] == ["failed", "completed"]
        assert human_state(db) == before
        assert_native_types(db, app_id)


def test_a_stale_worker_cannot_publish_while_the_new_owner_is_still_running():
    # Run, status and expiry would all pass; only the lease id tells the two owners apart.
    with real_environment() as (client, db, store, job_id):
        app_id = accepted(client, store, job_id)
        before, clock, owner = human_state(db), Clock(), {}

        def new_owner_claims():
            clock.advance(61)
            owner["claim"] = claim_resume_job(db, lease_seconds=60, max_attempts=3, clock=clock)

        stale = work(db, store, HookedProvider(on_assess=new_owner_claims), clock)
        assert stale["committed"] is False
        resume = db.applications.find_one({"_id": app_id})["resume"]
        assert resume["processing_status"] == "processing"
        assert resume["lease_id"] == owner["claim"][1] and "assessment_id" not in resume
        assert [a["status"] for a in resume["attempts"]] == ["failed"]  # the cleanup record only
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1  # the orphan
        assert human_state(db) == before


def test_a_crash_before_publication_is_invisible_through_the_reader_and_recovers():
    with real_environment() as (client, db, store, job_id):
        app_id = accepted(client, store, job_id)
        before, clock = human_state(db), Clock()
        with pytest.raises(Crash):
            process_one_assessment(
                wrapped(db, on_update=crash_on_publication),
                store,
                MockProvider(candidate_profile()),
                policy=POLICY,
                real_data=False,
                clock=clock,
                sleep=lambda seconds: None,
            )
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 1  # orphan
        headers, _ = staff_headers(db)
        path = f"/v1/applications/{app_id}/assessment"
        hidden = client.get(path, headers=headers)
        assert hidden.status_code == 200
        assert hidden.json()["processing_status"] == "processing"
        assert not {"profile", "criteria", "fit_rating"} & hidden.json().keys()
        clock.advance(61)
        recovered = work(db, store, clock=clock)
        assert recovered["committed"] is True and recovered["run_id"] == hidden.json()["run_id"]
        shown = client.get(path, headers=headers)
        assert shown.json()["processing_status"] == "completed" and shown.json()["fit_rating"] == 65
        assert human_state(db) == before
        assert_native_types(db, app_id)


# --- renewal against stale cleanup, with real threads ---------------------------


def seeded(db):
    ident = ObjectId()
    db.applications.insert_one(
        {
            "_id": ident,
            "resume": {
                "processing_status": "processing",
                "lease_id": "synthetic-lease",
                "lease_expires_at": NOW + timedelta(seconds=60),
                "started_at": NOW,
                "verified_at": NOW,
                "object_key": "synthetic/object.pdf",
                "run_id": "synthetic-run",
                "attempt": 1,
            },
        }
    )
    return ident


def test_a_heartbeat_racing_the_stale_cleanup_never_leaves_a_split_state():
    with real_environment() as (client, db, store, job_id):
        renewed_outcomes = 0
        for _ in range(60):
            ident = seeded(db)
            barrier = Barrier(2)

            def renew():
                barrier.wait(timeout=10)
                return renew_lease(
                    db, ident, "synthetic-lease",
                    lease_seconds=60, max_lease_seconds=600, clock=lambda: NOW + timedelta(seconds=59),
                )

            def clean():
                barrier.wait(timeout=10)
                return claim_resume_job(
                    db, lease_seconds=60, max_attempts=1, application_id=ident,
                    clock=lambda: NOW + timedelta(seconds=61),
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                renewal, cleanup = pool.submit(renew), pool.submit(clean)
                renewed, claimed = renewal.result(), cleanup.result()
            resume = db.applications.find_one({"_id": ident})["resume"]
            assert claimed is None  # the attempt limit keeps the cleaned job from being claimed again
            if renewed:
                renewed_outcomes += 1
                assert resume["processing_status"] == "processing" and resume["lease_id"] == "synthetic-lease"
                assert resume["lease_expires_at"].replace(tzinfo=UTC) == NOW + timedelta(seconds=119)
            else:
                assert resume["processing_status"] == "failed"
                assert resume["anomaly_code"] == "PROCESSING_INTERRUPTED"
                assert "lease_id" not in resume and "lease_expires_at" not in resume
        assert 0 <= renewed_outcomes <= 60  # either winner is valid; a mixed state is not


def test_a_renewal_between_the_stale_scan_and_its_cleanup_write_keeps_the_job_processing():
    # The interleaving is forced, the database operations are real: the scan reads the expired
    # lease, a delayed heartbeat then extends it, and only afterwards the cleanup write arrives.
    with real_environment() as (client, db, store, job_id):
        ident = seeded(db)
        plain = SimpleNamespace(applications=db.applications)
        outcome = {}
        racer = SimpleNamespace(
            applications=Hooked(
                db.applications,
                after_find=lambda: outcome.update(
                    renewed=renew_lease(
                        plain, ident, "synthetic-lease",
                        lease_seconds=60, max_lease_seconds=600, clock=lambda: NOW + timedelta(seconds=59),
                    )
                ),
            )
        )
        claimed = claim_resume_job(
            racer, lease_seconds=60, max_attempts=1, application_id=ident,
            clock=lambda: NOW + timedelta(seconds=61),
        )
        resume = db.applications.find_one({"_id": ident})["resume"]
        assert outcome["renewed"] is True and claimed is None
        assert resume["processing_status"] == "processing" and resume["lease_id"] == "synthetic-lease"
        assert resume["lease_expires_at"].replace(tzinfo=UTC) == NOW + timedelta(seconds=119)
        assert "attempts" not in resume  # no cleanup record was written


# --- what the index must allow ----------------------------------------------------


def test_the_application_index_has_to_be_non_unique_because_orphans_share_an_application():
    with real_environment() as (client, db, store, job_id):
        db.ai_assessments.create_index("application_id", name="synthetic_application_id")
        assert db.ai_assessments.index_information()["synthetic_application_id"].get("unique") is not True
        app_id = ObjectId()
        db.ai_assessments.insert_one({"application_id": app_id, "run_id": "r", "attempt": 1})
        db.ai_assessments.insert_one({"application_id": app_id, "run_id": "r", "attempt": 2})  # an orphan
        assert db.ai_assessments.count_documents({"application_id": app_id}) == 2
        # A unique index would turn the second attempt's document into an error.
        probe = db.index_probe
        probe.create_index("application_id", unique=True)
        probe.insert_one({"application_id": app_id})
        with pytest.raises(DuplicateKeyError):
            probe.insert_one({"application_id": app_id})
