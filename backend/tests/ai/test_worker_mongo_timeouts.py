"""#142 / KAA-02 (design item 4): the worker's MongoDB client has explicit, bounded timeouts.

Offline. The behavior tests talk only to a fake server on 127.0.0.1 that answers the driver's
handshake and then deliberately never answers a chosen command.
"""

import socket
import struct
import threading
import time

import bson
import pytest
from pydantic import SecretStr
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.worker_mongo import (
    INITIAL_WORKER_MONGO_TIMEOUTS,
    MongoTimeouts,
    build_worker_mongo_client,
)
from app.worker_policy import INITIAL_MVP_POLICY

URI = "mongodb://127.0.0.1:1"  # nothing listens here; clients built in these tests never connect


# --- the values and their validation -----------------------------------------------------------


def test_the_initial_values():
    assert INITIAL_WORKER_MONGO_TIMEOUTS == MongoTimeouts(5_000, 5_000, 10_000, 15_000)
    assert INITIAL_WORKER_MONGO_TIMEOUTS.client_options() == {
        "serverSelectionTimeoutMS": 5_000,
        "connectTimeoutMS": 5_000,
        "socketTimeoutMS": 10_000,
        "timeoutMS": 15_000,
    }


def test_the_worst_case_of_one_operation_is_the_driver_deadline_not_a_sum_of_phases():
    assert INITIAL_WORKER_MONGO_TIMEOUTS.worst_case_operation_seconds == 15.0
    assert MongoTimeouts(1_000, 1_000, 2_000, 3_500).worst_case_operation_seconds == 3.5
    # the single phases do not add up to the bound; the driver enforces the total
    assert MongoTimeouts(100, 120_000, 120_000, 100).worst_case_operation_seconds == 0.1


def test_the_initial_values_fit_inside_the_initial_policy():
    INITIAL_WORKER_MONGO_TIMEOUTS.check_against(INITIAL_MVP_POLICY)  # 15 s against the 35 s left after a 145 s stage


def test_an_operation_that_could_outlast_the_lease_slack_is_refused():
    assert INITIAL_MVP_POLICY.lease_seconds - INITIAL_MVP_POLICY.stage_call_budget_seconds == 35.0
    with pytest.raises(ValueError):
        MongoTimeouts(operation_ms=35_000).check_against(INITIAL_MVP_POLICY)  # exactly the slack
    with pytest.raises(ValueError):
        MongoTimeouts(operation_ms=120_000).check_against(INITIAL_MVP_POLICY)
    MongoTimeouts(operation_ms=34_999).check_against(INITIAL_MVP_POLICY)


def test_a_dictionary_is_not_a_policy():
    with pytest.raises(TypeError):
        INITIAL_WORKER_MONGO_TIMEOUTS.check_against({"lease_seconds": 180})


@pytest.mark.parametrize("bad", [0, -1, 99, 120_001, 1.5, True, "5000", None])
@pytest.mark.parametrize("field", ["server_selection_ms", "connect_ms", "socket_ms", "operation_ms"])
def test_invalid_values_are_refused(field, bad):
    with pytest.raises(ValueError):
        MongoTimeouts(**{field: bad})


def test_the_bounds_themselves_are_accepted():
    assert MongoTimeouts(100, 100, 100, 100).operation_ms == 100
    assert MongoTimeouts(120_000, 120_000, 120_000, 120_000).operation_ms == 120_000


# --- how the client is built ---------------------------------------------------------------------


class Spy:
    def __init__(self):
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return object()


def test_the_factory_receives_the_uri_and_exactly_the_four_options():
    spy = Spy()
    build_worker_mongo_client(URI, client_factory=spy)
    assert spy.calls == [
        (
            (URI,),
            {
                "serverSelectionTimeoutMS": 5_000,
                "connectTimeoutMS": 5_000,
                "socketTimeoutMS": 10_000,
                "timeoutMS": 15_000,
            },
        )
    ]


def test_a_secret_uri_is_unwrapped_only_for_the_driver():
    spy = Spy()
    secret = SecretStr("mongodb://127.0.0.1:1/?appName=synthetic")
    build_worker_mongo_client(secret, client_factory=spy)
    assert spy.calls[0][0] == ("mongodb://127.0.0.1:1/?appName=synthetic",)
    assert "synthetic" not in repr(secret)


def test_custom_timeouts_are_passed_through():
    spy = Spy()
    build_worker_mongo_client(URI, MongoTimeouts(300, 400, 500, 600), client_factory=spy)
    assert spy.calls[0][1] == {
        "serverSelectionTimeoutMS": 300,
        "connectTimeoutMS": 400,
        "socketTimeoutMS": 500,
        "timeoutMS": 600,
    }


@pytest.mark.parametrize("uri", ["", None, 5, b"mongodb://x"])
def test_a_missing_or_malformed_uri_is_refused_without_echoing_it(uri):
    spy = Spy()
    with pytest.raises(ValueError):
        build_worker_mongo_client(uri, client_factory=spy)
    assert spy.calls == []


def test_timeouts_must_be_a_timeouts_object():
    with pytest.raises(TypeError):
        build_worker_mongo_client(URI, {"socketTimeoutMS": 1}, client_factory=Spy())


SECRET = "synthetic-secret-value"


@pytest.mark.parametrize(
    "uri",
    [
        "db.example.test",  # a bare host name: the driver would take it as a host
        f"{SECRET}.example.test:27017",
        " mongodb://127.0.0.1:1",  # leading space
        "MONGODB://127.0.0.1:1",
        "http://127.0.0.1:1",
        "mongodb:/127.0.0.1:1",
    ],
)
def test_a_uri_without_a_mongodb_scheme_is_refused_without_echoing_it(uri):
    spy = Spy()
    with pytest.raises(ValueError) as caught:
        build_worker_mongo_client(uri, client_factory=spy)
    assert spy.calls == []
    assert str(caught.value) == "invalid MongoDB configuration" and caught.value.__cause__ is None
    assert SECRET not in repr(caught.value)


@pytest.mark.parametrize(
    "uri",
    [
        f"mongodb://127.0.0.1:1/?readPreference={SECRET}",  # the driver warns with the raw value
        f"mongodb://127.0.0.1:1/?bogusOption={SECRET}",
        "mongodb://",
        "mongodb://127.0.0.1:99999",
        f"mongodb://user:{SECRET}@/",
        f"mongodb://127.0.0.1:1/?replicaSet=a&directConnection=true&tls={SECRET}",
    ],
)
def test_a_malformed_configuration_is_one_sanitized_failure_with_the_real_driver(uri, recwarn, capfd, caplog):
    with caplog.at_level("DEBUG"), pytest.raises(ValueError) as caught:
        build_worker_mongo_client(uri)
    error = caught.value
    assert str(error) == "invalid MongoDB configuration" and error.args == ("invalid MongoDB configuration",)
    assert error.__cause__ is None and error.__suppress_context__
    for place in (repr(error), str(error), caplog.text, capfd.readouterr().out, capfd.readouterr().err):
        assert SECRET not in place
    assert not [w for w in recwarn.list if SECRET in str(w.message)]  # nothing escaped as a warning


def test_any_failure_inside_the_factory_is_sanitized():
    def broken(uri, **options):
        raise RuntimeError(f"cannot reach {SECRET}")

    with pytest.raises(ValueError) as caught:
        build_worker_mongo_client(URI, client_factory=broken)
    assert str(caught.value) == "invalid MongoDB configuration" and SECRET not in repr(caught.value)
    assert caught.value.__cause__ is None and caught.value.__suppress_context__


def test_a_driver_warning_becomes_a_failure_and_the_filters_are_restored():
    import warnings

    def warns(uri, **options):
        warnings.warn(f"odd option {SECRET}")
        return object()

    before = list(warnings.filters)
    with pytest.raises(ValueError):
        build_worker_mongo_client(URI, client_factory=warns)
    assert warnings.filters == before  # the stricter filter was local to the construction


@pytest.mark.parametrize("scheme", ["mongodb://", "mongodb+srv://"])
def test_both_mongodb_schemes_are_accepted(scheme):
    spy = Spy()
    build_worker_mongo_client(f"{scheme}127.0.0.1:1", client_factory=spy)
    assert len(spy.calls) == 1


def test_construction_starts_background_monitoring_even_before_any_operation():
    """PyMongo connects in the background by default; the builder neither blocks nor raises for it."""

    server = FakeServer(stall=set())
    began = time.monotonic()
    client = build_worker_mongo_client(server.uri, MongoTimeouts(1_000, 1_000, 1_000, 2_000))
    try:
        assert time.monotonic() - began < 0.5  # construction itself does not wait for the server
        deadline = time.monotonic() + 3
        while server.connections == 0 and time.monotonic() < deadline:
            time.sleep(0.02)
        assert server.connections >= 1  # a monitor connected with no operation issued
    finally:
        client.close()
        server.close()


def test_the_real_driver_applies_the_options_and_overrides_the_uri():
    client = build_worker_mongo_client(URI + "/?socketTimeoutMS=999000&connectTimeoutMS=999000&timeoutMS=999000")
    try:
        assert client.options.timeout == 15.0
        assert client.options.pool_options.socket_timeout == 10.0
        assert client.options.pool_options.connect_timeout == 5.0
        assert client.options.server_selection_timeout == 5.0
    finally:
        client.close()


# --- behavior against a fake server on loopback --------------------------------------------------

HELLO = {
    "ismaster": True,
    "isWritablePrimary": True,
    "ok": 1.0,
    "maxWireVersion": 17,
    "minWireVersion": 0,
    "maxBsonObjectSize": 16777216,
    "maxMessageSizeBytes": 48000000,
    "maxWriteBatchSize": 100000,
}


class FakeServer:
    """Answers the driver's handshake and heartbeats; never answers the commands in `stall`."""

    def __init__(self, stall, *, delay_later_connections=0.0):
        self.stall = set(stall)
        self.stalled = 0
        self.connections = 0
        self.delay_later_connections = delay_later_connections
        self.sock = socket.socket()
        self.sock.bind(("127.0.0.1", 0))
        self.sock.listen(8)
        self.uri = f"mongodb://127.0.0.1:{self.sock.getsockname()[1]}"
        self.release = threading.Event()
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self):
        self.release.set()
        self.sock.close()

    def _accept(self):
        while True:
            try:
                conn, _ = self.sock.accept()
            except OSError:
                return
            threading.Thread(target=self._serve, args=(conn,), daemon=True).start()

    @staticmethod
    def _read(conn, size):
        data = b""
        while len(data) < size:
            chunk = conn.recv(size - len(data))
            if not chunk:
                raise EOFError
            data += chunk
        return data

    def _serve(self, conn):
        index, self.connections = self.connections, self.connections + 1
        if index >= 2 and self.delay_later_connections:  # the two monitor connections come first
            time.sleep(self.delay_later_connections)  # a slow handshake for every application connection
        try:
            while True:
                length, request_id, _, opcode = struct.unpack("<iiii", self._read(conn, 16))
                payload = self._read(conn, length - 16)
                command = next(iter(bson.decode(payload[5:])), None) if opcode == 2013 else None
                if command in self.stall:
                    self.stalled += 1
                    self.release.wait(30)
                    return
                document = bson.encode(HELLO)
                if opcode == 2004:  # legacy handshake
                    body = struct.pack("<iqii", 8, 0, 0, 1) + document
                    conn.sendall(struct.pack("<iiii", 16 + len(body), 1, request_id, 1) + body)
                else:
                    body = struct.pack("<i", 0) + b"\x00" + document
                    conn.sendall(struct.pack("<iiii", 16 + len(body), 1, request_id, 2013) + body)
        except Exception:  # noqa: BLE001 - the client closing its side is expected
            pass
        finally:
            conn.close()


def timed(client, operation):
    began = time.monotonic()
    with pytest.raises(PyMongoError) as caught:
        operation(client)
    return time.monotonic() - began, type(caught.value).__name__


def test_a_command_the_server_never_answers_ends_at_the_operation_deadline():
    server = FakeServer(stall={"ping"})
    client = build_worker_mongo_client(server.uri, MongoTimeouts(1_000, 1_000, 300, 600))
    try:
        elapsed, error = timed(client, lambda c: c.admin.command("ping"))
        assert error == "NetworkTimeout" and server.stalled == 1
        assert 0.25 <= elapsed < 1.5
    finally:
        client.close()
        server.close()


def test_a_read_that_is_retried_stays_inside_the_operation_deadline():
    server = FakeServer(stall={"find"})
    timeouts = MongoTimeouts(1_000, 1_000, 300, 700)
    client = build_worker_mongo_client(server.uri, timeouts)
    try:
        elapsed, error = timed(client, lambda c: c.db.coll.find_one({}))
        assert error == "NetworkTimeout"
        assert 0.5 <= elapsed < timeouts.worst_case_operation_seconds + 0.5
    finally:
        client.close()
        server.close()


def delayed_retry(timeouts, *, bound_by_the_driver):
    """A read stalled on both attempts, each new connection handshaking slowly (the #168 review case)."""

    server = FakeServer(stall={"find"}, delay_later_connections=0.4)
    if bound_by_the_driver:
        client = build_worker_mongo_client(server.uri, timeouts)
    else:  # the same single-phase bounds, without the operation deadline
        options = {k: v for k, v in timeouts.client_options().items() if k != "timeoutMS"}
        client = MongoClient(server.uri, **options)
    try:
        elapsed, error = timed(client, lambda c: c.db.coll.find_one({}))
        return elapsed, error, server.stalled
    finally:
        client.close()
        server.close()


def test_slow_connections_and_a_retry_do_not_break_the_operation_deadline():
    timeouts = MongoTimeouts(100, 1_000, 300, 700)  # the review's values, plus the deadline
    for _ in range(3):
        elapsed, error, _ = delayed_retry(timeouts, bound_by_the_driver=True)
        assert error == "NetworkTimeout"
        assert elapsed < timeouts.worst_case_operation_seconds + 0.3, elapsed


def test_without_the_operation_deadline_the_sum_of_phases_is_not_a_bound():
    """The contrast that justifies the deadline: the same phases overrun what they seem to allow."""

    timeouts = MongoTimeouts(100, 1_000, 300, 700)
    elapsed, error, stalled = delayed_retry(timeouts, bound_by_the_driver=False)
    assert error == "NetworkTimeout"
    assert elapsed > timeouts.worst_case_operation_seconds + 0.15  # about 1.0 s against 0.7 s


def test_a_server_that_never_answers_the_handshake_ends_at_the_operation_deadline():
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)  # accepts connections at the OS level, never replies
    client = build_worker_mongo_client(
        f"mongodb://127.0.0.1:{listener.getsockname()[1]}", MongoTimeouts(500, 200, 300, 600)
    )
    try:
        elapsed, error = timed(client, lambda c: c.admin.command("ping"))
        assert error == "ServerSelectionTimeoutError"
        assert 0.4 <= elapsed < 2.0
    finally:
        client.close()
        listener.close()


def test_an_unreachable_server_ends_at_the_operation_deadline():
    client = build_worker_mongo_client(URI, MongoTimeouts(500, 200, 300, 600))
    try:
        elapsed, error = timed(client, lambda c: c.admin.command("ping"))
        assert error == "ServerSelectionTimeoutError"
        assert elapsed < 2.0
    finally:
        client.close()


def test_the_default_driver_client_is_not_bounded_the_way_this_one_is():
    """The reason for this module: the driver's own default waits far longer."""

    client = MongoClient(URI, connect=False)
    try:
        assert client.options.pool_options.socket_timeout is None  # no limit on a silent server
        assert client.options.server_selection_timeout == 30.0
    finally:
        client.close()
