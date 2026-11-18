"""Attempt watchdog: a hard stop for a worker attempt that outlives its lease (#142, KAA-02).

The worker policy bounds what can be bounded (provider calls, S3 reads, lease renewal, fenced
publication, database operations), but some work cannot be cancelled from inside Python: a
blocking C call in the PDF parser, a runaway regular expression or a stalled read. A claimed
attempt that keeps running past its lease can no longer publish anything (the fenced update
refuses it), yet it would hold the worker for good. This watchdog lets the kernel end the process
and relies on the runtime restart policy to bring the worker back.

How: ``signal.setitimer(signal.ITIMER_REAL, remaining)`` with ``SIGALRM`` left at its default
action. No Python handler, thread or write is involved, so a thread that cannot get the GIL, a
blocked stderr or a held lock cannot delay it. The process ends by signal 14 (a container runtime
reports exit status 142); no line is written. The evidence of an overrun is the exit status plus
the next claim closing the expired lease as PROCESSING_INTERRUPTED.

- Armed when a claim starts, disarmed when the attempt ends.
- Deadline: ``min(last renewal + lease_seconds, claim start + max_lease_seconds) + grace``, so it
  never fires while the lease is live and never later than the ceiling plus the grace. Every
  successful renewal postpones it, never beyond the ceiling and never earlier than before. All
  deadlines are ``time.monotonic()`` deltas, never wall-clock time.
- Ending the process is safe for the data: nothing is published after the lease ends, so a killed
  attempt leaves at most an orphan document that nothing points to (#146). The next claim closes
  the expired lease and reclaims it under the same logical run; the three-claim limit bounds a
  job that hangs every time.

Constraints, enforced at ``arm``: POSIX only, the main thread only (the worker runs its attempts
there), and ``SIGALRM`` must be at its default action (a handler or an ignore would defeat it).
Arm it only in the worker process, never in the API process. Nothing else may use ``ITIMER_REAL``.

This module does not start a worker, does not enable anything and has no effect unless a caller
passes a watchdog to ``process_one_assessment``.
"""

from __future__ import annotations

import math
import signal
import threading
import time
from collections.abc import Callable
from typing import Any

from app.worker_policy import WorkerPolicy

DEFAULT_GRACE_SECONDS = 5.0
MAX_GRACE_SECONDS = 60.0
_MIN_REMAINING = 0.001  # setitimer(0) would disarm, so an overdue deadline fires at once instead


def _real_timer(seconds: float) -> None:
    signal.setitimer(signal.ITIMER_REAL, seconds)


class AttemptWatchdog:
    def __init__(
        self,
        lease_seconds: int,
        max_lease_seconds: int,
        *,
        grace_seconds: float = DEFAULT_GRACE_SECONDS,
        monotonic: Callable[[], float] = time.monotonic,
        set_timer: Callable[[float], None] | None = None,
    ) -> None:
        for name, value in (("lease_seconds", lease_seconds), ("max_lease_seconds", max_lease_seconds)):
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if max_lease_seconds < lease_seconds:
            raise ValueError("max_lease_seconds must be at least lease_seconds")
        if (
            isinstance(grace_seconds, bool)
            or not isinstance(grace_seconds, int | float)
            or not math.isfinite(grace_seconds)
            or not 0 < grace_seconds <= MAX_GRACE_SECONDS
        ):
            raise ValueError(f"grace_seconds must be a finite number in (0, {MAX_GRACE_SECONDS:g}]")
        if set_timer is None:
            if not hasattr(signal, "setitimer"):
                raise RuntimeError("the attempt watchdog needs a POSIX system")
            set_timer = _real_timer
        self.lease_seconds = lease_seconds
        self.max_lease_seconds = max_lease_seconds
        self.grace_seconds = float(grace_seconds)
        self._monotonic = monotonic
        self._set_timer = set_timer
        self._started: float | None = None
        self._deadline: float | None = None

    @classmethod
    def for_policy(cls, policy: WorkerPolicy, **options: Any) -> AttemptWatchdog:
        if not isinstance(policy, WorkerPolicy):
            raise TypeError("policy must be a WorkerPolicy")
        return cls(policy.lease_seconds, policy.max_lease_seconds, **options)

    @property
    def armed(self) -> bool:
        return self._deadline is not None

    def arm(self, **identity: Any) -> None:
        """Start watching a claimed attempt. ``identity`` is accepted for the hook and not used:
        the kernel kill writes no line."""

        if threading.current_thread() is not threading.main_thread():
            raise RuntimeError("the attempt watchdog must be armed on the main thread")
        if hasattr(signal, "SIGALRM") and signal.getsignal(signal.SIGALRM) is not signal.SIG_DFL:
            raise RuntimeError("SIGALRM must keep its default action for the attempt watchdog")
        now = self._monotonic()
        self._started = now
        self._deadline = self._deadline_after(now)
        self._set_timer(self._remaining(now))

    def extend(self) -> None:
        """Call after a renewal succeeded; a no-op when nothing is armed."""

        if self._deadline is None:
            return
        now = self._monotonic()
        self._deadline = max(self._deadline, self._deadline_after(now))
        self._set_timer(self._remaining(now))

    def disarm(self) -> None:
        """The attempt ended; safe to call at any time and more than once."""

        self._started = self._deadline = None
        self._set_timer(0)

    def _deadline_after(self, renewed_at: float) -> float:
        assert self._started is not None
        granted = min(renewed_at + self.lease_seconds, self._started + self.max_lease_seconds)
        return granted + self.grace_seconds

    def _remaining(self, now: float) -> float:
        assert self._deadline is not None
        return max(self._deadline - now, _MIN_REMAINING)
