"""#142 / KAA-02: the attempt watchdog lets the kernel end a process whose attempt outlives its lease.

In-process tests inject a fake monotonic clock and a recording timer, so nothing here can signal
the test process. The real-process tests run a child interpreter with real values of a second or
less and check how it ends; they are skipped where ``setitimer`` does not exist.
"""

import os
import pathlib
import signal
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime, timedelta

import pytest

from app.attempt_watchdog import DEFAULT_GRACE_SECONDS, AttemptWatchdog

posix_only = pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="needs setitimer")

T0 = datetime(2026, 11, 18, 10, 0, tzinfo=UTC)  # the worker's clock at the claim


class Fake:
    """A controllable monotonic clock and a recorder of what the watchdog asks the timer to do."""

    def __init__(self):
        self.now = 1000.0  # monotonic values have an arbitrary origin
        self.timer = []

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds

    def set_timer(self, seconds):
        self.timer.append(seconds)


def watchdog(fake, grace=5.0):
    return AttemptWatchdog(grace_seconds=grace, monotonic=fake, set_timer=fake.set_timer)


def at(seconds):
    return T0 + timedelta(seconds=seconds)


def armed(fake, **options):
    dog = watchdog(fake, **options)
    dog.arm(lease_expires_at=at(180), now=at(0))
    return dog


# --- construction ------------------------------------------------------------------------------


def test_the_accepted_values():
    assert DEFAULT_GRACE_SECONDS == 5.0
    assert AttemptWatchdog(set_timer=lambda seconds: None).grace_seconds == 5.0


@pytest.mark.parametrize("grace", [0, -1, 61, float("nan"), float("inf"), True, "5", None])
def test_invalid_grace_is_refused(grace):
    with pytest.raises(ValueError):
        AttemptWatchdog(grace_seconds=grace, set_timer=lambda seconds: None)


def test_without_setitimer_the_real_watchdog_refuses_to_exist(monkeypatch):
    monkeypatch.delattr(signal, "setitimer", raising=False)
    with pytest.raises(RuntimeError):
        AttemptWatchdog()
    AttemptWatchdog(set_timer=lambda seconds: None)  # an injected timer needs none


# --- the deadline, anchored to the persisted lease -------------------------------------------------


def test_nothing_is_scheduled_until_armed():
    fake = Fake()
    dog = watchdog(fake)
    fake.advance(10_000)
    dog.extend(lease_expires_at=at(500), now=at(0))  # a late renewal with nothing armed
    assert fake.timer == [] and dog.armed is False


def test_arming_asks_for_the_persisted_expiry_plus_the_grace():
    fake = Fake()
    dog = armed(fake)
    assert fake.timer == [185.0] and dog.armed is True


def test_a_slow_claim_response_shortens_the_timer_instead_of_delaying_the_deadline():
    fake = Fake()
    dog = watchdog(fake)
    # the claim persisted an expiry 180 s after its start, but the response arrived 12 s later
    dog.arm(lease_expires_at=at(180), now=at(12))
    assert fake.timer == [173.0]  # 168 s left on the persisted lease + 5 s grace, not 185 s


def test_a_renewal_postpones_to_the_expiry_it_holds_measured_from_now():
    fake = Fake()
    dog = armed(fake)
    fake.advance(100)
    dog.extend(lease_expires_at=at(100 + 180), now=at(100))
    assert fake.timer == [185.0, 185.0]


def test_a_slow_renewal_response_shortens_the_renewed_timer_too():
    fake = Fake()
    dog = armed(fake)
    fake.advance(112)  # the renewal was granted at t = 100 but its response arrived at t = 112
    dog.extend(lease_expires_at=at(280), now=at(112))
    assert fake.timer[-1] == 173.0


def test_a_renewal_never_moves_the_deadline_earlier():
    fake = Fake()
    dog = armed(fake)  # deadline: 185 s from t = 0
    fake.advance(100)
    dog.extend(lease_expires_at=at(120), now=at(100))  # an expiry that would be earlier than before
    assert fake.timer[-1] == 85.0  # the earlier deadline (185 - 100) is kept


def test_a_capped_expiry_stays_anchored_to_the_claim_start():
    fake = Fake()
    dog = watchdog(fake)
    dog.arm(lease_expires_at=at(600), now=at(0))  # the persisted expiry stops at the 600 s ceiling
    elapsed = 0
    for step in (170, 170, 170):
        elapsed += step
        fake.advance(step)
        dog.extend(lease_expires_at=at(600), now=at(elapsed))  # a renewal cannot grant more
    assert fake.timer == [605.0, 435.0, 265.0, 95.0]  # always the same instant, 605 s after the claim


def test_times_without_a_zone_are_taken_as_utc():
    fake = Fake()
    dog = watchdog(fake)
    dog.arm(lease_expires_at=datetime(2026, 11, 18, 10, 3), now=datetime(2026, 11, 18, 10, 0))  # naive
    assert fake.timer == [185.0]
    dog.arm(lease_expires_at=datetime(2026, 11, 18, 10, 3), now=T0)  # naive expiry, aware now
    assert fake.timer[-1] == 185.0


def test_an_overdue_expiry_fires_at_once_instead_of_disarming_or_waiting():
    fake = Fake()
    dog = watchdog(fake)
    dog.arm(lease_expires_at=at(-100), now=at(0))  # the persisted lease is long over
    assert 0 < fake.timer[-1] < 0.01  # setitimer(0) would disarm, so the smallest positive value
    dog.disarm()
    dog.arm(lease_expires_at=at(-2), now=at(0))  # over, but within the grace: still the time left
    assert fake.timer[-1] == 3.0


def test_a_renewal_that_finds_the_expiry_in_the_past_does_not_push_the_deadline_out():
    fake = Fake()
    dog = armed(fake)  # fires 185 s after the claim
    fake.advance(184)
    dog.extend(lease_expires_at=at(180), now=at(184))  # the same persisted expiry, now overdue
    assert fake.timer[-1] == 1.0  # not a fresh grace period


def test_disarming_cancels_the_timer_and_a_late_renewal_does_not_arm_it_again():
    fake = Fake()
    dog = armed(fake)
    dog.disarm()
    dog.extend(lease_expires_at=at(500), now=at(0))  # a renewal that finishes after the attempt ended
    assert fake.timer == [185.0, 0] and dog.armed is False
    dog.disarm()  # idempotent
    assert fake.timer == [185.0, 0, 0]


def test_arming_again_without_a_disarm_starts_from_the_new_lease_not_the_old_deadline():
    fake = Fake()
    dog = armed(fake)  # 185 s
    dog.arm(lease_expires_at=at(60), now=at(0))  # a new attempt with a shorter lease
    assert fake.timer == [185.0, 65.0]


def test_arming_again_for_the_next_attempt_starts_from_its_own_lease():
    fake = Fake()
    dog = armed(fake)
    dog.disarm()
    fake.advance(50)
    dog.arm(lease_expires_at=at(50 + 60), now=at(50))  # a shorter lease than the earlier attempt's
    assert fake.timer == [185.0, 0, 65.0] and dog.armed is True


# --- what is refused, before any work is claimed ---------------------------------------------------


def test_off_the_main_thread_it_is_not_ready_and_does_not_arm():
    fake, outcome = Fake(), []
    dog = watchdog(fake)

    def attempt():
        for call in (dog.ensure_ready, lambda: dog.arm(lease_expires_at=at(180), now=at(0))):
            try:
                call()
            except RuntimeError as error:
                outcome.append(error)

    thread = threading.Thread(target=attempt)
    thread.start()
    thread.join()
    assert len(outcome) == 2 and fake.timer == [] and dog.armed is False


@posix_only
@pytest.mark.parametrize("disposition", ["handler", "ignore"])
def test_it_is_not_ready_when_sigalrm_would_not_end_the_process(disposition):
    fake = Fake()
    dog = watchdog(fake)
    previous = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, (lambda signum, frame: None) if disposition == "handler" else signal.SIG_IGN)
    try:
        with pytest.raises(RuntimeError):
            dog.ensure_ready()
        with pytest.raises(RuntimeError):
            dog.arm(lease_expires_at=at(180), now=at(0))
    finally:
        signal.signal(signal.SIGALRM, previous)
    assert fake.timer == [] and dog.armed is False
    dog.ensure_ready()  # the default action is back


needs_masks = pytest.mark.skipif(
    not (hasattr(signal, "pthread_sigmask") and hasattr(signal, "SIGALRM")), reason="needs signal masks"
)


def blocked_sigalrm():
    """Block SIGALRM in this thread; returns the previous mask so the caller can restore it."""

    return signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})


@needs_masks
def test_it_is_not_ready_when_sigalrm_is_blocked_in_the_signal_mask():
    """The default action is set, yet a blocked signal stays pending and the timer cannot end the process."""

    fake = Fake()
    dog = watchdog(fake)
    assert signal.getsignal(signal.SIGALRM) is signal.SIG_DFL  # the disposition alone looks fine
    previous = blocked_sigalrm()
    try:
        with pytest.raises(RuntimeError, match="blocked"):
            dog.ensure_ready()
        with pytest.raises(RuntimeError, match="blocked"):
            dog.arm(lease_expires_at=at(180), now=at(0))
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    assert fake.timer == [] and dog.armed is False
    dog.ensure_ready()  # unblocked again


@needs_masks
def test_other_blocked_signals_do_not_matter():
    fake = Fake()
    dog = watchdog(fake)
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGUSR1})
    try:
        dog.ensure_ready()
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


@needs_masks
def test_the_check_reads_the_mask_without_changing_it():
    dog = watchdog(Fake())
    before = signal.pthread_sigmask(signal.SIG_BLOCK, [])
    dog.ensure_ready()
    assert signal.pthread_sigmask(signal.SIG_BLOCK, []) == before


@needs_masks
@posix_only
def test_a_blocked_sigalrm_really_keeps_a_process_alive_and_is_refused():
    """The control for the check: with SIGALRM blocked the timer fires and nothing happens."""

    body = (
        "import signal, time\n"
        "signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})\n"
        "signal.setitimer(signal.ITIMER_REAL, 0.2)\n"  # what an armed watchdog would do
        "time.sleep(0.8)\n"
        "assert signal.SIGALRM in signal.sigpending()\n"  # delivered nowhere: pending forever
        "try:\n"
        "    AttemptWatchdog().ensure_ready()\n"
        "except RuntimeError:\n"
        "    raise SystemExit(7)\n"
    )
    child, _, survived = run_child(body)
    assert not survived and child.returncode == 7


def test_it_is_not_ready_as_process_id_one(monkeypatch):
    """The kernel never delivers a signal without a handler to PID 1 of a namespace."""

    fake = Fake()
    dog = watchdog(fake)
    monkeypatch.setattr(os, "getpid", lambda: 1)
    with pytest.raises(RuntimeError, match="init"):
        dog.ensure_ready()
    with pytest.raises(RuntimeError):
        dog.arm(lease_expires_at=at(180), now=at(0))
    assert fake.timer == []
    monkeypatch.setattr(os, "getpid", lambda: 4242)
    dog.ensure_ready()


def test_the_defaults_are_the_monotonic_clock_and_the_real_timer():
    dog = AttemptWatchdog()
    assert dog._monotonic is time.monotonic  # deltas of a monotonic clock, never wall-clock time
    from app.attempt_watchdog import _real_timer

    assert dog._set_timer is _real_timer


@posix_only
def test_the_real_timer_is_the_real_time_interval_timer(monkeypatch):
    from app.attempt_watchdog import _real_timer

    calls = []
    monkeypatch.setattr(signal, "setitimer", lambda which, seconds: calls.append((which, seconds)))
    _real_timer(2.5)
    assert calls == [(signal.ITIMER_REAL, 2.5)]


# --- real processes: how a child interpreter actually ends --------------------------------------------


def run_child(body, *, timeout=10, stderr=subprocess.PIPE):
    """Run `body` in a fresh interpreter with the watchdog importable; kill it if it survives."""

    backend = str(pathlib.Path(__file__).resolve().parents[2])
    program = (
        f"import sys; sys.path.insert(0, {backend!r})\n"
        "from datetime import UTC, datetime, timedelta\n"
        "from app.attempt_watchdog import AttemptWatchdog\n"
        "def arm(dog, seconds):\n"
        "    now = datetime.now(UTC)\n"
        "    dog.arm(lease_expires_at=now + timedelta(seconds=seconds), now=now)\n"
        "def extend(dog, seconds):\n"
        "    now = datetime.now(UTC)\n"
        "    dog.extend(lease_expires_at=now + timedelta(seconds=seconds), now=now)\n"
    ) + body
    began = time.monotonic()
    child = subprocess.Popen([sys.executable, "-c", program], stdout=subprocess.PIPE, stderr=stderr)
    try:
        child.wait(timeout=timeout)
        survived = False
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait()
        survived = True
    return child, time.monotonic() - began, survived


def assert_killed_by_the_timer(child, elapsed, survived, *, at_least=0.9, at_most=5.0):
    assert not survived, "the process was still running well after its deadline"
    assert child.returncode == -signal.SIGALRM  # a container runtime reports 142
    assert child.stdout.read() == b""
    assert at_least <= elapsed < at_most


@posix_only
def test_a_sleeping_process_is_ended_by_the_kernel_at_the_deadline():
    body = (
        "import time\n"
        "arm(AttemptWatchdog(grace_seconds=0.2), 1)\n"
        "time.sleep(60)\n"
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.1)


@posix_only
def test_a_process_stuck_in_gil_holding_work_is_ended_all_the_same():
    """A catastrophic regular expression holds the GIL; no Python thread could act (PR #167 review)."""

    body = (
        "import re\n"
        "arm(AttemptWatchdog(grace_seconds=0.2), 1)\n"
        "re.fullmatch(r'(a+)+$', 'a' * 32 + '!')\n"
        "print('never reached')\n"
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.1)


@posix_only
def test_a_full_undrained_stderr_pipe_cannot_delay_the_end():
    body = (
        "import os, time\n"
        "os.set_blocking(2, False)\n"
        "try:\n"
        "    while True:\n"
        "        os.write(2, b'x' * 4096)\n"
        "except BlockingIOError:\n"
        "    pass\n"
        "os.set_blocking(2, True)\n"
        "arm(AttemptWatchdog(grace_seconds=0.2), 1)\n"
        "time.sleep(60)\n"
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.1)


@posix_only
def test_a_renewal_moves_the_deadline_and_a_disarm_leaves_the_process_alive():
    body = (
        "import time\n"
        "dog = AttemptWatchdog(grace_seconds=0.3)\n"
        "arm(dog, 1)\n"
        "time.sleep(0.8)\n"  # 0.8 s of 1.3 s used
        "extend(dog, 1)\n"  # the deadline is now about 2.1 s after the claim
        "time.sleep(0.8)\n"  # 1.6 s after the claim: it would be dead without the renewal
        "dog.disarm()\n"
        "time.sleep(1.5)\n"  # well past every deadline
    )
    child, _, survived = run_child(body)
    assert not survived and child.returncode == 0


@posix_only
def test_without_a_renewal_the_same_process_is_ended():
    body = "import time\ndog = AttemptWatchdog(grace_seconds=0.3)\narm(dog, 1)\ntime.sleep(2.5)\n"
    assert_killed_by_the_timer(*run_child(body), at_least=1.2)


@posix_only
def test_a_persisted_expiry_that_cannot_grow_ends_a_process_that_keeps_renewing():
    body = (
        "import time\n"
        "dog = AttemptWatchdog(grace_seconds=0.3)\n"
        "ceiling = datetime.now(UTC) + timedelta(seconds=1)\n"  # the persisted expiry at the ceiling
        "dog.arm(lease_expires_at=ceiling, now=datetime.now(UTC))\n"
        "for _ in range(40):\n"
        "    time.sleep(0.2)\n"
        "    dog.extend(lease_expires_at=ceiling, now=datetime.now(UTC))\n"
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.2)


@posix_only
def test_a_process_with_an_ignored_sigalrm_is_refused_before_it_starts_anything():
    body = (
        "import signal\n"
        "signal.signal(signal.SIGALRM, signal.SIG_IGN)\n"
        "try:\n"
        "    AttemptWatchdog().ensure_ready()\n"
        "except RuntimeError:\n"
        "    raise SystemExit(7)\n"
    )
    child, _, survived = run_child(body)
    assert not survived and child.returncode == 7
