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
  the server never answers waits forever.
- ``timeoutMS`` (the driver's client-side operation timeout): a total deadline for one driver
  operation that covers server selection, opening a connection and its handshake, every send and
  receive, and the retry of a retryable read. The three options above only bound single phases,
  so their sum is not a bound: a retry after a stalled command opens a new connection whose
  handshake is not covered by the socket timeout. Measured against a local-only fake server
  (selection 100 ms, connect 1000 ms, socket 300 ms, handshakes delayed by 250 ms), a read
  stalled on both attempts took 0.86 s without ``timeoutMS`` and 0.70 s with ``timeoutMS=700``.
  With ``timeoutMS`` set the driver also uses it, instead of ``serverSelectionTimeoutMS`` and
  ``socketTimeoutMS``, for the operations themselves (measured: an unreachable server ends at
  ``timeoutMS``, not at the selection timeout, and a stalled command is not cut at the socket
  timeout). The other three options stay as the driver's own fallbacks, and the operation bound
  is what the lease check relies on.

The bounds are per driver operation; one attempt makes several operations, and the attempt as a
whole is bounded by the lease and, as the last resort, by the attempt watchdog. The initial values
are proposals for the owners to confirm (they are not measured performance figures).

Two lookups are not covered by ``timeoutMS``, and the attempt watchdog is the hard stop for the
first: on a new application connection PyMongo 4.19.0 resolves the host name with a synchronous
``getaddrinfo`` before it checks the remaining operation budget (measured: a lookup of 1.5 s ended
an operation with ``timeoutMS=400`` after 1.5 s); and a ``mongodb+srv://`` URI makes the
constructor itself resolve its SRV and TXT records synchronously. The constructor runs at start-up,
before any attempt is claimed, so no watchdog is armed there: a stalled resolver at start-up is for
the supervisor (restart policy) to handle.

This module reads no settings. The URI must start with a MongoDB scheme and is otherwise passed
to the driver as given; explicit options here take precedence over any timeout in the URI.
Construction never raises a connection error and does not wait for the server, but PyMongo
starts monitoring the deployment in background threads as soon as the client exists (its default
``connect=True``), so a client built here may already be talking to the server. A malformed
configuration, including one the driver only warns about, fails closed with one fixed message
that never carries the URI or any part of it.
"""

from __future__ import annotations

import warnings
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import SecretStr
from pymongo import MongoClient

from app.worker_policy import WorkerPolicy

_SCHEMES = ("mongodb://", "mongodb+srv://")
_INVALID = "invalid MongoDB configuration"

MIN_TIMEOUT_MS = 100
MAX_TIMEOUT_MS = 120_000
# Minimum database operations across a 4-stage attempt:
# 4 stage renewals x 2 ops (find_one + update_one) + requisition read + assessment insert + embedding insert + fenced update.
ATTEMPT_MONGO_OPERATIONS = 4 * 2 + 1 + 1 + 1 + 1


@dataclass(frozen=True)
class MongoTimeouts:
    server_selection_ms: int = 5_000
    connect_ms: int = 5_000
    socket_ms: int = 10_000
    operation_ms: int = 15_000  # the total deadline for one driver operation (``timeoutMS``)

    def __post_init__(self) -> None:
        for name in ("server_selection_ms", "connect_ms", "socket_ms", "operation_ms"):
            value = getattr(self, name)
            if type(value) is not int or not MIN_TIMEOUT_MS <= value <= MAX_TIMEOUT_MS:
                raise ValueError(f"{name} must be an integer from {MIN_TIMEOUT_MS} to {MAX_TIMEOUT_MS} ms")

    @property
    def worst_case_operation_seconds(self) -> float:
        """One driver operation, enforced by the driver as a single deadline (``timeoutMS``).

        Except for a stalled host-name lookup on a new connection, which can outlast it (see the
        module docstring); the attempt watchdog is the hard stop for that case.
        """

        return self.operation_ms / 1000

    def check_against(self, policy: WorkerPolicy) -> None:
        """Database operations must fit both the per-stage lease slack and the cumulative ceiling.

        Renewal happens between stages; a database operation started right after a stage that used
        its whole budget (``stage_call_budget_seconds``) must still be able to end inside the lease.
        Across all three provider stages (profile, assessment, optional embedding), the cumulative
        ceiling (``max_lease_seconds``) must also outlast ``attempt_call_budget_seconds`` plus the
        12 required database operations (4 renewals x 2 ops, requisition read, assessment insert,
        optional ``ai_embeddings`` insert, and fenced publication update). The 3-op non-matching
        renewal fallback and S3 read / PDF extraction time remain outside this check.
        """

        if not isinstance(policy, WorkerPolicy):
            raise TypeError("policy must be a WorkerPolicy")
        if self.worst_case_operation_seconds >= policy.lease_seconds - policy.stage_call_budget_seconds:
            raise ValueError("one database operation must be shorter than the lease time left after a provider stage")
        if (
            ATTEMPT_MONGO_OPERATIONS * self.worst_case_operation_seconds
            >= policy.max_lease_seconds - policy.attempt_call_budget_seconds
        ):
            raise ValueError(
                "max_lease_seconds must exceed all provider stages plus required database operations"
            )

    def client_options(self) -> dict[str, int]:
        return {
            "serverSelectionTimeoutMS": self.server_selection_ms,
            "connectTimeoutMS": self.connect_ms,
            "socketTimeoutMS": self.socket_ms,
            "timeoutMS": self.operation_ms,
        }


INITIAL_WORKER_MONGO_TIMEOUTS = MongoTimeouts()


def build_worker_mongo_client(
    uri: SecretStr | str,
    timeouts: MongoTimeouts = INITIAL_WORKER_MONGO_TIMEOUTS,
    *,
    client_factory: Callable[..., Any] = MongoClient,
):
    """Create the worker's client with the explicit bounds.

    Construction does not wait for the server; the driver starts background monitoring at once
    (a ``mongodb+srv://`` URI is the exception: its DNS records are resolved inside the constructor).
    Anything wrong with the configuration (no MongoDB scheme, a malformed URI, an invalid option,
    a driver warning or error) raises ``ValueError`` with a fixed message and no cause, so no part
    of the URI can reach logs or diagnostics.
    """

    if not isinstance(timeouts, MongoTimeouts):
        raise TypeError("timeouts must be MongoTimeouts")
    if isinstance(uri, SecretStr):
        uri = uri.get_secret_value()
    if not isinstance(uri, str) or not uri.startswith(_SCHEMES):
        raise ValueError(_INVALID)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # the driver only warns about some invalid options
            return client_factory(uri, **timeouts.client_options())
    except Exception:  # noqa: BLE001 - the message of a driver error may quote the URI
        raise ValueError(_INVALID) from None
