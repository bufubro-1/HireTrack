"""Attempt watchdog: a hard stop for a worker attempt that outlives its lease (#142, KAA-02).

The worker policy bounds what can be bounded (provider calls, S3 reads, renewal, publication),
but some work cannot be cancelled from inside Python: a blocking C call in the PDF parser, a
runaway regular expression or a stalled database read. A claimed attempt that keeps running
past its lease can no longer publish anything (the fenced update refuses it), yet it would
hold the worker for good. This watchdog ends the process instead and relies on the restart
policy of the runtime to bring the worker back:

- it is armed when a claim starts and disarmed when the attempt ends;
- its deadline is ``min(last renewal + lease_seconds, claim start + max_lease_seconds)`` plus a
  short grace, so it never fires while the lease is still live and never later than the
  ceiling plus the grace;
- every successful renewal postpones the deadline (never beyond the ceiling);
- when the deadline passes while the attempt is still running, it writes one sanitized line
  to stderr and ends the process with exit code 75 using ``os._exit`` (no cleanup runs: a
  stuck attempt cannot be trusted to unwind), exactly once;
- the line is best-effort and bounded: it is written with one ``os.write`` on file descriptor 2
  only if that descriptor is writable within 0.2 s (a full, undrained pipe skips the line), never
  through the ``sys.stderr`` object and its lock, so logging cannot delay the exit;
- all deadlines are ``time.monotonic()`` deltas, never wall-clock time.

A Python thread cannot run while another thread holds the GIL, which a catastrophic regular
expression or a native call can do for as long as it likes. A C-level backstop therefore
covers that case: ``faulthandler.dump_traceback_later(..., exit=True)`` runs in a thread that
needs no GIL and ends the process with ``_exit(1)`` a short margin (1 s by default) after the
deadline. It is re-armed at every renewal and cancelled when the attempt ends. Its traceback
goes to ``os.devnull`` so nothing is written in that path, which means exit code 1 comes with
no event line; the expired lease is still closed as PROCESSING_INTERRUPTED by the next claim.
Both exit codes are non-zero, so an ``on-failure`` restart policy covers them. It is a
process-wide facility: nothing else in the worker may use ``faulthandler`` timers.

Ending the process is safe for the data: nothing is published after the lease ends, so a
killed attempt leaves at most an orphan document that nothing points to (#146). The next
claim closes the expired lease as PROCESSING_INTERRUPTED and reclaims it under the same
logical run; the three-claim limit bounds a job that hangs every time.

What is written is an event name, the application id, the run id and the attempt number,
each reduced to a short token. Never exception text, paths, content or provider data.

This module does not start a worker, does not enable anything and has no effect unless a
caller passes a watchdog to ``process_one_assessment``.
"""

from __future__ import annotations

import faulthandler
import json
import math
import os
import re
import select
import threading
import time
from collections.abc import Callable
from typing import Any

from app.worker_policy import WorkerPolicy

EXIT_CODE = 75  # EX_TEMPFAIL: the attempt overran its lease; a restart may succeed
DEFAULT_GRACE_SECONDS = 5.0
MAX_GRACE_SECONDS = 60.0
DEFAULT_BACKSTOP_SECONDS = 1.0  # how long after the deadline the C-level backstop acts
LOG_WAIT_SECONDS = 0.2  # the most the exit waits for a writable stderr
EVENT = "worker.attempt_overrun"

_TOKEN = re.compile(r"[A-Za-z0-9_.:-]{1,64}")


def _token(value: Any) -> str:
    text = str(value)
    return text if _TOKEN.fullmatch(text) else "invalid"


class AttemptWatchdog:
    def __init__(
        self,
        lease_seconds: int,
        max_lease_seconds: int,
        *,
        grace_seconds: float = DEFAULT_GRACE_SECONDS,
        monotonic: Callable[[], float] = time.monotonic,
        exit_process: Callable[[int], None] = os._exit,
        write: Callable[[str], None] | None = None,
        start_thread: bool = True,
        backstop_seconds: float | None = DEFAULT_BACKSTOP_SECONDS,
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
        if backstop_seconds is not None and (
            isinstance(backstop_seconds, bool)
            or not isinstance(backstop_seconds, int | float)
            or not math.isfinite(backstop_seconds)
            or not 0 < backstop_seconds <= MAX_GRACE_SECONDS
        ):
            raise ValueError(f"backstop_seconds must be None or a finite number in (0, {MAX_GRACE_SECONDS:g}]")
        self.lease_seconds = lease_seconds
        self.max_lease_seconds = max_lease_seconds
        self.grace_seconds = float(grace_seconds)
        self._monotonic = monotonic
        self._exit = exit_process
        self._write = write if write is not None else self._write_stderr
        self._start_thread = start_thread
        self._backstop = None if backstop_seconds is None else float(backstop_seconds)
        self._sink = open(os.devnull, "wb") if self._backstop is not None else None  # noqa: SIM115
        self._cond = threading.Condition()
        self._thread: threading.Thread | None = None
        self._started: float | None = None  # monotonic time of the claim
        self._deadline: float | None = None
        self._identity: tuple[str, str, str] | None = None
        self._fired = 0

    @classmethod
    def for_policy(cls, policy: WorkerPolicy, **options: Any) -> AttemptWatchdog:
        if not isinstance(policy, WorkerPolicy):
            raise TypeError("policy must be a WorkerPolicy")
        return cls(policy.lease_seconds, policy.max_lease_seconds, **options)

    # --- the three calls the worker makes ---------------------------------------------------

    def arm(self, *, application_id: Any, run_id: Any, attempt: Any) -> None:
        """Start watching a claimed attempt."""

        with self._cond:
            now = self._monotonic()
            self._started = now
            self._identity = (_token(application_id), _token(run_id), _token(attempt))
            self._deadline = self._deadline_after(now)
            self._arm_backstop()
            if self._start_thread and self._thread is None:
                self._thread = threading.Thread(target=self._watch, name="attempt-watchdog", daemon=True)
                self._thread.start()
            self._cond.notify_all()

    def extend(self) -> None:
        """Call after a renewal succeeded; a no-op when nothing is armed."""

        with self._cond:
            if self._deadline is None:
                return
            self._deadline = max(self._deadline, self._deadline_after(self._monotonic()))
            self._arm_backstop()
            self._cond.notify_all()

    def disarm(self) -> None:
        """The attempt ended; safe to call at any time and more than once."""

        with self._cond:
            self._started = None
            self._deadline = None
            self._identity = None
            self._cancel_backstop()
            self._cond.notify_all()

    # --- state and the check itself ---------------------------------------------------------

    @property
    def armed(self) -> bool:
        with self._cond:
            return self._deadline is not None

    @property
    def fired(self) -> int:
        with self._cond:
            return self._fired

    def check(self) -> bool:
        """Fire if the deadline has passed; returns True when it fired now."""

        with self._cond:
            return self._check_locked()

    # --- internals ------------------------------------------------------------------------------

    def _deadline_after(self, renewed_at: float) -> float:
        assert self._started is not None
        granted = min(renewed_at + self.lease_seconds, self._started + self.max_lease_seconds)
        return granted + self.grace_seconds

    def _arm_backstop(self) -> None:
        if self._backstop is None or self._deadline is None:
            return
        remaining = max(self._deadline - self._monotonic(), 0.0)
        faulthandler.dump_traceback_later(remaining + self._backstop, exit=True, file=self._sink)

    def _cancel_backstop(self) -> None:
        if self._backstop is not None:
            faulthandler.cancel_dump_traceback_later()

    def _check_locked(self) -> bool:
        if self._deadline is None or self._monotonic() < self._deadline:
            return False
        identity = self._identity or ("invalid", "invalid", "invalid")
        self._deadline = None  # fire once; a returning exit function cannot fire it again
        self._cancel_backstop()  # the thread is acting; the backstop is only for when it cannot
        self._fired += 1
        line = json.dumps(
            {
                "event": EVENT,
                "application_id": identity[0],
                "run_id": identity[1],
                "attempt": identity[2],
                "exit_code": EXIT_CODE,
            },
            separators=(",", ":"),
        )
        try:
            self._write(line + "\n")
        except Exception:  # noqa: BLE001 - the process must end even if the log cannot be written
            pass
        self._exit(EXIT_CODE)
        return True

    def _watch(self) -> None:
        with self._cond:
            while True:
                if self._deadline is None:
                    self._cond.wait()
                    continue
                remaining = self._deadline - self._monotonic()
                if remaining > 0:
                    self._cond.wait(timeout=remaining)
                    continue
                self._check_locked()

    @staticmethod
    def _write_stderr(text: str) -> None:
        """One bounded write on descriptor 2; skipped when stderr is not writable in time.

        A pipe that reports writable has room for at least PIPE_BUF bytes, and the line is far
        shorter, so the single ``os.write`` cannot block. The ``sys.stderr`` object is not used
        because its lock may be held by the stuck code.
        """

        data = text.encode("ascii", "replace")[: select.PIPE_BUF]
        _, writable, _ = select.select([], [2], [], LOG_WAIT_SECONDS)
        if writable:
            os.write(2, data)
