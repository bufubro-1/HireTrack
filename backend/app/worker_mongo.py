"""Bounded MongoDB client for the durable worker (#142, KAA-02; design item 4).

The worker policy bounds provider calls, S3 reads and lease renewal, but a database read or
write on a client created without a socket timeout waits for as long as the server stays
silent. This module is the one place that builds the worker's client with explicit bounds, so
a stalled operation ends with a driver error (which the worker already turns into
PROCESSING_INTERRUPTED) instead of holding the attempt until the watchdog has to end the process.

What the options do (PyMongo 4.x, measured against a local-only fake server):

- ``serverSelectionTimeoutMS``: how long an operation waits to find a usable server.
- ``connectTimeoutMS``: opening a connection and its handshake.
- ``socketTimeoutMS``: every later send or receive on a connection. Without it a command that
  the server never answers waits forever. A retryable read is tried a second time, so one
  logical read can take twice this value.

The bounds are per driver call; one attempt makes several calls, and the attempt as a whole is
bounded by the lease and, as the last resort, by the attempt watchdog. The initial values are
proposals for the owners to confirm (they are not measured performance figures).

This module neither connects nor reads settings, and it uses no operation-level
``timeoutMS``. The URI is passed to the driver as given; explicit options here take
precedence over any timeout in the URI.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import SecretStr
from pymongo import MongoClient

from app.worker_policy import WorkerPolicy

MIN_TIMEOUT_MS = 100
MAX_TIMEOUT_MS = 120_000


@dataclass(frozen=True)
class MongoTimeouts:
    server_selection_ms: int = 5_000
    connect_ms: int = 5_000
    socket_ms: int = 10_000

    def __post_init__(self) -> None:
        for name in ("server_selection_ms", "connect_ms", "socket_ms"):
            value = getattr(self, name)
            if type(value) is not int or not MIN_TIMEOUT_MS <= value <= MAX_TIMEOUT_MS:
                raise ValueError(f"{name} must be an integer from {MIN_TIMEOUT_MS} to {MAX_TIMEOUT_MS} ms")

    @property
    def worst_case_operation_seconds(self) -> float:
        """One driver call: wait for a server, then two socket waits (a retryable read is retried)."""

        return (self.server_selection_ms + 2 * self.socket_ms) / 1000

    def check_against(self, policy: WorkerPolicy) -> None:
        """A single driver call must fit well inside the lease, or renewal could not protect it."""

        if not isinstance(policy, WorkerPolicy):
            raise TypeError("policy must be a WorkerPolicy")
        if self.worst_case_operation_seconds >= policy.lease_seconds:
            raise ValueError("the worst case of one database call must be shorter than the lease")

    def client_options(self) -> dict[str, int]:
        return {
            "serverSelectionTimeoutMS": self.server_selection_ms,
            "connectTimeoutMS": self.connect_ms,
            "socketTimeoutMS": self.socket_ms,
        }


INITIAL_WORKER_MONGO_TIMEOUTS = MongoTimeouts()


def build_worker_mongo_client(
    uri: SecretStr | str,
    timeouts: MongoTimeouts = INITIAL_WORKER_MONGO_TIMEOUTS,
    *,
    client_factory: Callable[..., Any] = MongoClient,
):
    """Create the worker's client with the explicit bounds; it does not connect yet."""

    if not isinstance(timeouts, MongoTimeouts):
        raise TypeError("timeouts must be MongoTimeouts")
    if isinstance(uri, SecretStr):
        uri = uri.get_secret_value()
    if not isinstance(uri, str) or not uri:
        raise ValueError("a MongoDB URI is required")
    return client_factory(uri, **timeouts.client_options())
