"""#142 / KAA-02 (design item 4): the worker's MongoDB client has explicit, bounded timeouts.

Offline. The behavior tests talk only to a fake server on 127.0.0.1 that answers the driver's
handshake and then deliberately never answers a chosen command.
"""

import socket
import struct
import sys
import threading
import time

import bson
import pytest
from pydantic import SecretStr
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app.worker_mongo import (
    ATTEMPT_MONGO_OPERATIONS,
    INITIAL_WORKER_MONGO_TIMEOUTS,
    MongoTimeouts,
    build_worker_mongo_client,
)
from app.worker_policy import INITIAL_MVP_POLICY, WorkerPolicy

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
    # 15 s fits the 35 s single-stage slack and 11 x 15 s = 165 s fits the 180 s three-stage ceiling slack
    INITIAL_WORKER_MONGO_TIMEOUTS.check_against(INITIAL_MVP_POLICY)


def test_an_operation_that_could_outlast_the_lease_slack_is_refused():
    assert INITIAL_MVP_POLICY.lease_seconds - INITIAL_MVP_POLICY.stage_call_budget_seconds == 35.0
    wide_ceiling = WorkerPolicy(
        lease_seconds=INITIAL_MVP_POLICY.lease_seconds,
        max_lease_seconds=1300,
        max_attempts=INITIAL_MVP_POLICY.max_attempts,
        provider_timeout_seconds=INITIAL_MVP_POLICY.provider_timeout_seconds,
    )
    with pytest.raises(ValueError):
        MongoTimeouts(operation_ms=35_000).check_against(wide_ceiling)  # exactly the single-stage slack
    with pytest.raises(ValueError):
        MongoTimeouts(operation_ms=120_000).check_against(wide_ceiling)
    MongoTimeouts(operation_ms=34_999).check_against(wide_ceiling)


def test_a_ceiling_too_tight_for_three_provider_stages_and_mongo_ops_is_refused():
    assert ATTEMPT_MONGO_OPERATIONS == 11
    # 3 x 280 s = 840 s provider budget; 900 s leaves only 60 s < 11 x 15 s = 165 s
    tight_900 = WorkerPolicy(lease_seconds=315, max_lease_seconds=900, max_attempts=3, provider_timeout_seconds=90.0)
    with pytest.raises(ValueError):
        INITIAL_WORKER_MONGO_TIMEOUTS.check_against(tight_900)
    at_boundary = WorkerPolicy(lease_seconds=315, max_lease_seconds=1005, max_attempts=3, provider_timeout_seconds=90.0)
    with pytest.raises(ValueError):
        INITIAL_WORKER_MONGO_TIMEOUTS.check_against(at_boundary)  # 165 s slack == 11 x 15 s
    above_boundary = WorkerPolicy(
        lease_seconds=315, max_lease_seconds=1006, max_attempts=3, provider_timeout_seconds=90.0
    )
    INITIAL_WORKER_MONGO_TIMEOUTS.check_against(above_boundary)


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
    captured = capfd.readouterr()  # once: a second call would return nothing for the stream read first
    for place in (repr(error), str(error), caplog.text, captured.out, captured.err):
        assert SECRET not in place
    assert not [w for w in recwarn.list if SECRET in str(w.message)]  # nothing escaped as a warning


def test_the_diagnostics_check_would_notice_a_value_written_to_stderr(capfd):
    """The capture used above reads both streams from one call, so a leak on stderr is visible."""

    def noisy(uri, **options):
        sys.stderr.write(SECRET + "\n")
        raise RuntimeError

    with pytest.raises(ValueError):
        build_worker_mongo_client(URI, client_factory=noisy)
    captured = capfd.readouterr()
    assert SECRET in captured.err and SECRET not in captured.out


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

    def __init__(self, stall, *, delay_later_connections=0.0, drop_first=(), delay_after_drop=0.0):
        self.stall = set(stall)
        self.stalled = 0
        self.connections = 0
        self.delay_later_connections = delay_later_connections
        self.drop_first = set(drop_first)  # close the connection, unanswered, on the first such command
        self.delay_after_drop = delay_after_drop  # every connection opened after a drop handshakes slowly
        self.dropped = 0
        self.commands = []  # (name, monotonic time) of every command received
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
        if self.dropped and self.delay_after_drop:
            time.sleep(self.delay_after_drop)  # the monitor reconnects and the replacement connection, both slow
        try:
            while True:
                length, request_id, _, opcode = struct.unpack("<iiii", self._read(conn, 16))
                payload = self._read(conn, length - 16)
                command = next(iter(bson.decode(payload[5:])), None) if opcode == 2013 else None
                self.commands.append((command, time.monotonic()))
                if command in self.drop_first:
                    self.drop_first.discard(command)
                    self.dropped += 1
                    return  # closed without a reply: a retryable connection error for the driver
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


def test_a_retry_after_a_dropped_connection_shares_the_operation_deadline():
    """The first `find` fails at once, so a retry does start; the replacement connections are slow.

    The retry reaches the server late and then stalls, and the operation still ends at the one
    deadline, not at a second deadline measured from the retry (PR #168 review).
    """

    timeouts = MongoTimeouts(100, 1_000, 1_200, 2_500)  # 2.5 s for the whole operation
    server = FakeServer(stall={"find"}, drop_first={"find"}, delay_after_drop=0.4)
    client = build_worker_mongo_client(server.uri, timeouts)
    try:
        elapsed, error = timed(client, lambda c: c.db.coll.find_one({}))
        finds = [at for name, at in server.commands if name == "find"]
        assert error == "NetworkTimeout"
        assert server.dropped == 1 and len(finds) == 2, server.commands  # the second find reached the server
        assert server.stalled == 1  # ... and it was the retry that stalled
        assert 0.5 < finds[1] - finds[0] < 2.3  # it arrived late (slow connections) but before the deadline
        assert 2.4 <= elapsed < 2.9, elapsed  # one deadline; two independent budgets would take about 3.8 s
    finally:
        client.close()
        server.close()


def test_a_stalled_host_name_lookup_on_a_new_connection_can_outlast_the_operation_deadline(monkeypatch):
    """Documents the limit stated next to worst_case_operation_seconds (PR #168 review).

    PyMongo resolves the host name on the operation's own thread before it checks the remaining
    budget, so the attempt watchdog, not timeoutMS, is the hard stop for a stalled resolver. If a
    later PyMongo bounds the lookup, this test fails and the documentation should be revised.
    """

    real = socket.getaddrinfo

    def slow_on_the_operation_thread(*args, **kwargs):
        if threading.current_thread() is threading.main_thread():  # not the monitor threads
            time.sleep(1.0)
        return real(*args, **kwargs)

    server = FakeServer(stall={"find"})
    port = server.uri.rsplit(":", 1)[1]
    monkeypatch.setattr(socket, "getaddrinfo", slow_on_the_operation_thread)
    client = build_worker_mongo_client(f"mongodb://localhost:{port}", MongoTimeouts(100, 5_000, 5_000, 300))
    try:
        time.sleep(0.5)  # the monitors find the server first, so only the operation's lookup is slow
        elapsed, error = timed(client, lambda c: c.db.coll.find_one({}))
        assert error in {"NetworkTimeout", "ExecutionTimeout"}
        assert elapsed >= 0.9  # the 0.3 s deadline did not cut the 1.0 s lookup short
    finally:
        client.close()
        server.close()


def test_without_the_operation_deadline_the_sum_of_phases_is_not_a_bound():
    """The contrast that justifies the deadline: the same phases overrun what they seem to allow.

    Every `find` stalls and each new connection handshakes slowly, with the same single-phase bounds
    but no timeoutMS.
    """

    timeouts = MongoTimeouts(100, 1_000, 300, 700)
    server = FakeServer(stall={"find"}, delay_later_connections=0.4)
    options = {k: v for k, v in timeouts.client_options().items() if k != "timeoutMS"}
    client = MongoClient(server.uri, **options)
    try:
        elapsed, error = timed(client, lambda c: c.db.coll.find_one({}))
    finally:
        client.close()
        server.close()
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
