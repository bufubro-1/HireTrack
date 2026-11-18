"""#142 / KAA-02: the attempt watchdog lets the kernel end a process whose attempt outlives its lease.

In-process tests inject a fake monotonic clock and a recording timer, so nothing here can signal
the test process. The real-process tests run a child interpreter with real values of a second or
less and check how it ends; they are skipped where ``setitimer`` does not exist.
"""

import pathlib
import signal
import subprocess
import sys
import threading
import time

import pytest

from app.attempt_watchdog import DEFAULT_GRACE_SECONDS, AttemptWatchdog
from app.worker_policy import INITIAL_MVP_POLICY

posix_only = pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="needs setitimer")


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


def watchdog(fake, lease=180, ceiling=600, grace=5.0):
    return AttemptWatchdog(lease, ceiling, grace_seconds=grace, monotonic=fake, set_timer=fake.set_timer)


def armed(fake, **options):
    dog = watchdog(fake, **options)
    dog.arm(application_id="a" * 24, run_id="b" * 24, attempt=1)
    return dog


# --- construction ------------------------------------------------------------------------------


def test_the_accepted_values():
    assert DEFAULT_GRACE_SECONDS == 5.0
    dog = AttemptWatchdog.for_policy(INITIAL_MVP_POLICY, set_timer=lambda seconds: None)
    assert (dog.lease_seconds, dog.max_lease_seconds, dog.grace_seconds) == (180, 600, 5.0)


@pytest.mark.parametrize("lease, ceiling", [(0, 600), (-1, 600), (180, 0), (1.5, 600), (True, 600), ("180", 600)])
def test_invalid_lease_values_are_refused(lease, ceiling):
    with pytest.raises(ValueError):
        AttemptWatchdog(lease, ceiling, set_timer=lambda seconds: None)


def test_a_ceiling_below_the_lease_is_refused():
    with pytest.raises(ValueError):
        AttemptWatchdog(180, 179, set_timer=lambda seconds: None)


@pytest.mark.parametrize("grace", [0, -1, 61, float("nan"), float("inf"), True, "5", None])
def test_invalid_grace_is_refused(grace):
    with pytest.raises(ValueError):
        AttemptWatchdog(180, 600, grace_seconds=grace, set_timer=lambda seconds: None)


def test_a_dictionary_is_not_a_policy():
    with pytest.raises(TypeError):
        AttemptWatchdog.for_policy({"lease_seconds": 180})


def test_without_setitimer_the_real_watchdog_refuses_to_exist(monkeypatch):
    monkeypatch.delattr(signal, "setitimer", raising=False)
    with pytest.raises(RuntimeError):
        AttemptWatchdog(180, 600)
    AttemptWatchdog(180, 600, set_timer=lambda seconds: None)  # an injected timer needs none


# --- the deadline, as the timer is asked for it ---------------------------------------------------


def test_nothing_is_scheduled_until_armed():
    fake = Fake()
    dog = watchdog(fake)
    fake.advance(10_000)
    dog.extend()  # a late renewal with nothing armed
    assert fake.timer == [] and dog.armed is False


def test_arming_asks_for_the_lease_plus_the_grace():
    fake = Fake()
    dog = armed(fake)
    assert fake.timer == [185.0] and dog.armed is True


def test_a_renewal_postpones_the_deadline():
    fake = Fake()
    dog = armed(fake)
    fake.advance(100)
    dog.extend()  # the new deadline is 100 + 180 + 5 from the claim, measured from now
    assert fake.timer == [185.0, 185.0]


def test_a_renewal_never_moves_the_deadline_earlier():
    fake = Fake()
    dog = armed(fake)
    fake.advance(100)
    dog.extend()
    fake.advance(-50)  # a clock that is somehow behind must not shorten it
    dog.extend()
    assert fake.timer[-1] == 235.0  # still the deadline set by the earlier renewal (285 - 50)


def test_the_ceiling_caps_every_postponement():
    fake = Fake()
    dog = armed(fake)
    for step in (170, 170, 170):  # renewals at t = 170, 340 and 510
        fake.advance(step)
        dog.extend()
    assert fake.timer == [185.0, 185.0, 185.0, 95.0]  # the last one: 600 + 5 - 510


def test_the_ceiling_counts_from_the_claim_start():
    fake = Fake()
    dog = watchdog(fake)
    fake.advance(40)  # time passes before the claim
    dog.arm(application_id="a", run_id="b", attempt=1)
    fake.advance(599)
    dog.extend()
    assert fake.timer[-1] == pytest.approx(6.0)  # 40 + 600 + 5 - (40 + 599)


def test_an_overdue_deadline_still_fires_instead_of_disarming():
    fake = Fake()
    dog = armed(fake)
    fake.advance(10_000)
    dog.extend()  # setitimer(0) would disarm, so the smallest positive value is used
    assert 0 < fake.timer[-1] < 0.01


def test_disarming_cancels_the_timer_and_a_late_renewal_does_not_arm_it_again():
    fake = Fake()
    dog = armed(fake)
    dog.disarm()
    dog.extend()  # a renewal that finishes after the attempt ended
    assert fake.timer == [185.0, 0] and dog.armed is False
    dog.disarm()  # idempotent
    assert fake.timer == [185.0, 0, 0]


def test_it_can_be_armed_again_for_the_next_attempt():
    fake = Fake()
    dog = armed(fake)
    dog.disarm()
    fake.advance(50)
    dog.arm(application_id="c", run_id="d", attempt=2)
    assert fake.timer == [185.0, 0, 185.0] and dog.armed is True


def test_the_hook_identity_is_accepted_and_ignored():
    fake = Fake()
    watchdog(fake).arm()
    watchdog(fake).arm(application_id="x" * 500, run_id="\nline", attempt=object())  # nothing is written


# --- what arming refuses --------------------------------------------------------------------------


def test_arming_off_the_main_thread_is_refused():
    fake, outcome = Fake(), []
    dog = watchdog(fake)

    def attempt():
        try:
            dog.arm()
        except RuntimeError as error:
            outcome.append(error)

    thread = threading.Thread(target=attempt)
    thread.start()
    thread.join()
    assert len(outcome) == 1 and fake.timer == [] and dog.armed is False


@posix_only
@pytest.mark.parametrize("disposition", ["handler", "ignore"])
def test_arming_is_refused_when_sigalrm_would_not_end_the_process(disposition):
    fake = Fake()
    dog = watchdog(fake)
    previous = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, (lambda signum, frame: None) if disposition == "handler" else signal.SIG_IGN)
    try:
        with pytest.raises(RuntimeError):
            dog.arm()
    finally:
        signal.signal(signal.SIGALRM, previous)
    assert fake.timer == [] and dog.armed is False
    dog.arm()  # the default action is back
    assert fake.timer == [185.0]


def test_the_defaults_are_the_monotonic_clock_and_the_real_timer():
    dog = AttemptWatchdog(180, 600)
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
    program = f"import sys; sys.path.insert(0, {backend!r})\nfrom app.attempt_watchdog import AttemptWatchdog\n" + body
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
        "AttemptWatchdog(1, 1, grace_seconds=0.2).arm(application_id='app-1', run_id='run-1', attempt=1)\n"
        "time.sleep(60)\n"
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.1)


@posix_only
def test_a_process_stuck_in_gil_holding_work_is_ended_all_the_same():
    """A catastrophic regular expression holds the GIL; no Python thread could act (PR #167 review)."""

    body = (
        "import re\n"
        "AttemptWatchdog(1, 1, grace_seconds=0.2).arm()\n"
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
        "AttemptWatchdog(1, 1, grace_seconds=0.2).arm()\n"
        "time.sleep(60)\n"
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.1)


@posix_only
def test_a_renewal_moves_the_deadline_and_a_disarm_leaves_the_process_alive():
    body = (
        "import time\n"
        "dog = AttemptWatchdog(1, 5, grace_seconds=0.3)\n"
        "dog.arm()\n"
        "time.sleep(0.8)\n"  # 0.8 s of 1.3 s used
        "dog.extend()\n"  # the deadline is now about 2.1 s after the claim
        "time.sleep(0.8)\n"  # 1.6 s after the claim: it would be dead without the renewal
        "dog.disarm()\n"
        "time.sleep(1.5)\n"  # well past every deadline
    )
    child, _, survived = run_child(body)
    assert not survived and child.returncode == 0


@posix_only
def test_without_a_renewal_the_same_process_is_ended():
    body = "import time\ndog = AttemptWatchdog(1, 5, grace_seconds=0.3)\ndog.arm()\ntime.sleep(2.5)\n"
    assert_killed_by_the_timer(*run_child(body), at_least=1.2)


@posix_only
def test_the_ceiling_ends_a_process_that_keeps_renewing():
    body = (
        "import time\n"
        "dog = AttemptWatchdog(1, 1, grace_seconds=0.3)\n"
        "dog.arm()\n"
        "for _ in range(40):\n"
        "    time.sleep(0.2)\n"
        "    dog.extend()\n"  # a renewal never gets past the 1 s ceiling
    )
    assert_killed_by_the_timer(*run_child(body), at_least=1.2)
