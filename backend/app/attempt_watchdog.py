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
- Anchored to the persisted lease: the caller passes the ``lease_expires_at`` the database holds
  (from the claim, and the one a renewal granted, which already stops at the claim start plus the
  attempt ceiling) and the current time, and the timer is set to ``lease_expires_at - now + grace``
  on a monotonic clock. A slow database response therefore shortens the timer instead of
  delaying the deadline, so it never fires while the lease is live and never later than the
  persisted expiry plus the grace. A renewal postpones it, never earlier than before.
- Ending the process is safe for the data: nothing is published after the lease ends, so a killed
  attempt leaves at most an orphan document that nothing points to (#146). The next claim closes
  the expired lease and reclaims it under the same logical run; the three-claim limit bounds a
  job that hangs every time.

Prerequisites, checked by ``ensure_ready`` before any work is claimed (a rejected one must not
consume a claim): POSIX only; the main thread only (the worker runs its attempts there);
``SIGALRM`` at its default action (a handler or an ignore would defeat it); ``SIGALRM`` not blocked
in the main thread's signal mask (a blocked signal only stays pending; the check is conservative,
since the process would still die if another thread left it unblocked); and not process id 1 of a
PID namespace (the kernel never delivers a signal without a handler to it, so run the worker under
an init, for example Compose ``init: true``). Arm it only in the worker process, never in the API
process. Nothing else may use ``ITIMER_REAL``.

This module does not start a worker, does not enable anything and has no effect unless a caller
passes a watchdog to ``process_one_assessment``.
"""

from __future__ import annotations

import math
import os
import signal
import threading
import time
from collections.abc import Callable
from datetime import UTC, datetime

DEFAULT_GRACE_SECONDS = 5.0
MAX_GRACE_SECONDS = 60.0
_MIN_REMAINING = 0.001  # setitimer(0) would disarm, so an overdue deadline fires at once instead


def _real_timer(seconds: float) -> None:
    signal.setitimer(signal.ITIMER_REAL, seconds)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


class AttemptWatchdog:
    def __init__(
        self,
        *,
        grace_seconds: float = DEFAULT_GRACE_SECONDS,
        monotonic: Callable[[], float] = time.monotonic,
        set_timer: Callable[[float], None] | None = None,
    ) -> None:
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
        self.grace_seconds = float(grace_seconds)
        self._monotonic = monotonic
        self._set_timer = set_timer
        self._deadline: float | None = None

    @property
    def armed(self) -> bool:
        return self._deadline is not None

    def ensure_ready(self) -> None:
        """Raise RuntimeError when the process cannot be ended by the timer; call before claiming."""

        self._check()

    def _check(self) -> None:
        if threading.current_thread() is not threading.main_thread():
            raise RuntimeError("the attempt watchdog must be used on the main thread")
        if hasattr(signal, "SIGALRM") and signal.getsignal(signal.SIGALRM) is not signal.SIG_DFL:
            raise RuntimeError("SIGALRM must keep its default action for the attempt watchdog")
        if (
            hasattr(signal, "pthread_sigmask")
            and hasattr(signal, "SIGALRM")
            and signal.SIGALRM in signal.pthread_sigmask(signal.SIG_BLOCK, [])  # reads the mask, changes nothing
        ):
            raise RuntimeError("SIGALRM is blocked in the signal mask; the attempt watchdog could not end the process")
        if os.getpid() == 1:
            raise RuntimeError("the attempt watchdog cannot work as process id 1; run the worker under an init")

    def arm(self, *, lease_expires_at: datetime, now: datetime) -> None:
        """Start watching a claimed attempt. Both times come from the worker's clock: the lease
        expiry the claim persisted, and the time after the claim response arrived."""

        self._check()  # again, so arming alone is never unsafe
        self._deadline = None
        self._schedule(lease_expires_at, now)

    def extend(self, *, lease_expires_at: datetime, now: datetime) -> None:
        """Call after a renewal succeeded, with the expiry it holds; a no-op when nothing is armed."""

        if self._deadline is not None:
            self._schedule(lease_expires_at, now)

    def disarm(self) -> None:
        """The attempt ended; safe to call at any time and more than once."""

        self._deadline = None
        self._set_timer(0)

    def _schedule(self, lease_expires_at: datetime, now: datetime) -> None:
        mono = self._monotonic()
        left = (_aware(lease_expires_at) - _aware(now)).total_seconds()
        deadline = mono + left + self.grace_seconds  # not clamped: an overdue expiry must not push it out
        self._deadline = deadline if self._deadline is None else max(self._deadline, deadline)
        self._set_timer(max(self._deadline - mono, _MIN_REMAINING))
