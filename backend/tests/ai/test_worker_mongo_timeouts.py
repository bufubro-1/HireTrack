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
    assert INITIAL_WORKER_MONGO_TIMEOUTS == MongoTimeouts(5_000, 5_000, 10_000)
    assert INITIAL_WORKER_MONGO_TIMEOUTS.client_options() == {
        "serverSelectionTimeoutMS": 5_000,
        "connectTimeoutMS": 5_000,
        "socketTimeoutMS": 10_000,
    }


def test_the_worst_case_of_one_call_counts_a_retried_read():
    assert INITIAL_WORKER_MONGO_TIMEOUTS.worst_case_operation_seconds == 25.0  # 5 s + 2 x 10 s
    assert MongoTimeouts(1_000, 1_000, 2_000).worst_case_operation_seconds == 5.0


def test_the_initial_values_fit_inside_the_initial_policy():
    INITIAL_WORKER_MONGO_TIMEOUTS.check_against(INITIAL_MVP_POLICY)  # 25 s against a 180 s lease


def test_a_call_that_could_outlast_the_lease_is_refused():
    slow = MongoTimeouts(20_000, 20_000, 80_000)  # 180 s worst case
    with pytest.raises(ValueError):
        slow.check_against(INITIAL_MVP_POLICY)
    just_inside = MongoTimeouts(10_000, 10_000, 84_000)  # 178 s
    just_inside.check_against(INITIAL_MVP_POLICY)


def test_a_dictionary_is_not_a_policy():
    with pytest.raises(TypeError):
        INITIAL_WORKER_MONGO_TIMEOUTS.check_against({"lease_seconds": 180})


@pytest.mark.parametrize("bad", [0, -1, 99, 120_001, 1.5, True, "5000", None])
@pytest.mark.parametrize("field", ["server_selection_ms", "connect_ms", "socket_ms"])
def test_invalid_values_are_refused(field, bad):
    with pytest.raises(ValueError):
        MongoTimeouts(**{field: bad})


def test_the_bounds_themselves_are_accepted():
    assert MongoTimeouts(100, 100, 100).socket_ms == 100
    assert MongoTimeouts(120_000, 120_000, 120_000).socket_ms == 120_000


# --- how the client is built ---------------------------------------------------------------------


class Spy:
    def __init__(self):
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return object()


def test_the_factory_receives_the_uri_and_exactly_the_three_options():
    spy = Spy()
    build_worker_mongo_client(URI, client_factory=spy)
    assert spy.calls == [
        (
            (URI,),
            {"serverSelectionTimeoutMS": 5_000, "connectTimeoutMS": 5_000, "socketTimeoutMS": 10_000},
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
    build_worker_mongo_client(URI, MongoTimeouts(300, 400, 500), client_factory=spy)
    assert spy.calls[0][1] == {"serverSelectionTimeoutMS": 300, "connectTimeoutMS": 400, "socketTimeoutMS": 500}


@pytest.mark.parametrize("uri", ["", None, 5, b"mongodb://x"])
def test_a_missing_or_malformed_uri_is_refused_without_echoing_it(uri):
    spy = Spy()
    with pytest.raises(ValueError):
        build_worker_mongo_client(uri, client_factory=spy)
    assert spy.calls == []


def test_timeouts_must_be_a_timeouts_object():
    with pytest.raises(TypeError):
        build_worker_mongo_client(URI, {"socketTimeoutMS": 1}, client_factory=Spy())


def test_the_real_driver_applies_the_options_and_overrides_the_uri():
    client = build_worker_mongo_client(URI + "/?socketTimeoutMS=999000&connectTimeoutMS=999000")
    try:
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

    def __init__(self, stall):
        self.stall = set(stall)
        self.stalled = 0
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


def test_a_command_the_server_never_answers_ends_at_the_socket_timeout():
    server = FakeServer(stall={"ping"})
    client = build_worker_mongo_client(server.uri, MongoTimeouts(1_000, 1_000, 300))
    try:
        elapsed, error = timed(client, lambda c: c.admin.command("ping"))
        assert error == "NetworkTimeout" and server.stalled == 1
        assert 0.25 <= elapsed < 1.5
    finally:
        client.close()
        server.close()


def test_a_read_that_is_retried_takes_at_most_twice_the_socket_timeout():
    server = FakeServer(stall={"find"})
    timeouts = MongoTimeouts(1_000, 1_000, 300)
    client = build_worker_mongo_client(server.uri, timeouts)
    try:
        elapsed, error = timed(client, lambda c: c.db.coll.find_one({}))
        assert error == "NetworkTimeout" and server.stalled == 2  # the retry was stalled too
        assert 0.5 <= elapsed < 2.0
        assert elapsed < timeouts.worst_case_operation_seconds
    finally:
        client.close()
        server.close()


def test_a_server_that_never_answers_the_handshake_ends_at_the_selection_timeout():
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)  # accepts connections at the OS level, never replies
    client = build_worker_mongo_client(
        f"mongodb://127.0.0.1:{listener.getsockname()[1]}", MongoTimeouts(500, 200, 300)
    )
    try:
        elapsed, error = timed(client, lambda c: c.admin.command("ping"))
        assert error == "ServerSelectionTimeoutError"
        assert 0.4 <= elapsed < 2.0
    finally:
        client.close()
        listener.close()


def test_an_unreachable_server_ends_at_the_selection_timeout():
    client = build_worker_mongo_client(URI, MongoTimeouts(500, 200, 300))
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
