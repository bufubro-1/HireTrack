"""#142 / KAA-02: the attempt watchdog ends a process whose attempt outlives its lease.

Offline and deterministic: an injected monotonic clock, exit function and writer. Two tests
use the real clock and a real thread with sub-second values; nothing here ends the test
process, touches a database or makes a request.
"""

import json
import threading
import time

import pytest

from app.attempt_watchdog import (
    DEFAULT_GRACE_SECONDS,
    EVENT,
    EXIT_CODE,
    AttemptWatchdog,
)
from app.worker_policy import INITIAL_MVP_POLICY


class Fake:
    """A controllable monotonic clock plus recorders for the exit and the log line."""

    def __init__(self):
        self.now = 1000.0  # monotonic values have an arbitrary origin
        self.exits = []
        self.lines = []

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def watchdog(fake, lease=180, ceiling=600, grace=5.0, **options):
    return AttemptWatchdog(
        lease,
        ceiling,
        grace_seconds=grace,
        monotonic=fake,
        exit_process=fake.exits.append,
        write=fake.lines.append,
        start_thread=False,
        backstop_seconds=None,  # the C-level backstop would end the test process
        **options,
    )


def armed(fake, **options):
    dog = watchdog(fake, **options)
    dog.arm(application_id="a" * 24, run_id="b" * 24, attempt=1)
    return dog


# --- construction ------------------------------------------------------------------------------


def test_the_accepted_values():
    assert EXIT_CODE == 75
    assert DEFAULT_GRACE_SECONDS == 5.0
    dog = AttemptWatchdog.for_policy(INITIAL_MVP_POLICY, start_thread=False)
    assert (dog.lease_seconds, dog.max_lease_seconds, dog.grace_seconds) == (180, 600, 5.0)


@pytest.mark.parametrize("lease, ceiling", [(0, 600), (-1, 600), (180, 0), (1.5, 600), (True, 600), ("180", 600)])
def test_invalid_lease_values_are_refused(lease, ceiling):
    with pytest.raises(ValueError):
        AttemptWatchdog(lease, ceiling, start_thread=False)


def test_a_ceiling_below_the_lease_is_refused():
    with pytest.raises(ValueError):
        AttemptWatchdog(180, 179, start_thread=False)


@pytest.mark.parametrize("grace", [0, -1, 61, float("nan"), float("inf"), True, "5", None])
def test_invalid_grace_is_refused(grace):
    with pytest.raises(ValueError):
        AttemptWatchdog(180, 600, grace_seconds=grace, start_thread=False)


def test_a_dictionary_is_not_a_policy():
    with pytest.raises(TypeError):
        AttemptWatchdog.for_policy({"lease_seconds": 180})


# --- the deadline ----------------------------------------------------------------------------


def test_it_does_nothing_until_armed():
    fake = Fake()
    dog = watchdog(fake)
    fake.advance(10_000)
    assert dog.check() is False
    assert fake.exits == [] and dog.armed is False


def test_it_fires_at_the_lease_plus_the_grace_and_not_before():
    fake = Fake()
    dog = armed(fake)
    fake.advance(184.9)
    assert dog.check() is False
    fake.advance(0.1)  # 185 s = 180 s lease + 5 s grace
    assert dog.check() is True
    assert fake.exits == [75]


def test_a_renewal_postpones_the_deadline():
    fake = Fake()
    dog = armed(fake)
    fake.advance(100)
    dog.extend()  # new deadline: 100 + 180 + 5
    fake.advance(184.9)
    assert dog.check() is False
    fake.advance(0.1)
    assert dog.check() is True


def test_a_renewal_never_moves_the_deadline_earlier():
    fake = Fake()
    dog = armed(fake)
    fake.advance(100)
    dog.extend()
    first = dog._deadline
    fake.advance(-50)  # a clock that is somehow behind must not shorten it
    dog.extend()
    assert dog._deadline == first


def test_the_ceiling_caps_every_postponement():
    fake = Fake()
    dog = armed(fake)
    for _ in range(3):
        fake.advance(170)
        dog.extend()
    fake.advance(85)  # t = 595; the deadline is the 600 s ceiling plus the grace, not 510 + 185
    dog.extend()
    fake.advance(9.9)  # t = 604.9
    assert dog.check() is False
    fake.advance(0.1)  # t = 605
    assert dog.check() is True


def test_it_uses_the_claim_start_for_the_ceiling():
    fake = Fake()
    dog = watchdog(fake)
    fake.advance(40)  # time passes before the claim
    dog.arm(application_id="a", run_id="b", attempt=1)
    fake.advance(599)
    dog.extend()
    fake.advance(5.9)  # t = 644.9 since origin; ceiling is 40 + 600 + 5
    assert dog.check() is False
    fake.advance(0.1)
    assert dog.check() is True


def test_disarming_stops_it_and_a_late_renewal_does_not_arm_it_again():
    fake = Fake()
    dog = armed(fake)
    dog.disarm()
    dog.extend()  # a renewal that finishes after the attempt ended
    fake.advance(10_000)
    assert dog.check() is False and fake.exits == [] and dog.armed is False
    dog.disarm()  # idempotent


def test_it_can_be_armed_again_for_the_next_attempt():
    fake = Fake()
    dog = armed(fake)
    dog.disarm()
    fake.advance(50)
    dog.arm(application_id="c" * 24, run_id="d" * 24, attempt=2)
    fake.advance(184.9)
    assert dog.check() is False
    fake.advance(0.1)
    assert dog.check() is True
    assert json.loads(fake.lines[0])["attempt"] == "2"


def test_it_fires_exactly_once():
    fake = Fake()
    dog = armed(fake)
    fake.advance(1000)
    assert dog.check() is True
    assert dog.check() is False
    fake.advance(1000)
    assert dog.check() is False
    assert fake.exits == [75] and len(fake.lines) == 1 and dog.fired == 1


# --- what it writes ---------------------------------------------------------------------------


def test_the_line_is_one_sanitized_json_object():
    fake = Fake()
    dog = armed(fake)
    fake.advance(1000)
    dog.check()
    (line,) = fake.lines
    assert line.endswith("\n") and line.count("\n") == 1
    assert json.loads(line) == {
        "event": EVENT,
        "application_id": "a" * 24,
        "run_id": "b" * 24,
        "attempt": "1",
        "exit_code": 75,
    }


@pytest.mark.parametrize(
    "hostile",
    ["synthetic-private\ncontent", "x" * 65, "with space", "", "ünïcode", "a,b", "{\"k\":1}"],
)
def test_identity_values_that_are_not_short_tokens_are_replaced(hostile):
    fake = Fake()
    dog = watchdog(fake)
    dog.arm(application_id=hostile, run_id=hostile, attempt=hostile)
    fake.advance(1000)
    dog.check()
    (line,) = fake.lines
    assert line.count("\n") == 1
    event = json.loads(line)
    assert (event["application_id"], event["run_id"], event["attempt"]) == ("invalid",) * 3
    assert "synthetic-private" not in line
    assert not hostile or hostile not in line


def test_it_ends_the_process_even_when_the_line_cannot_be_written():
    fake = Fake()

    def broken(_):
        raise OSError("stderr closed")

    dog = AttemptWatchdog(
        180, 600, monotonic=fake, exit_process=fake.exits.append, write=broken, start_thread=False, backstop_seconds=None
    )
    dog.arm(application_id="a", run_id="b", attempt=1)
    fake.advance(1000)
    assert dog.check() is True
    assert fake.exits == [75]


def test_the_default_writer_goes_to_stderr_only(capfd):
    fake = Fake()
    dog = AttemptWatchdog(
        180, 600, monotonic=fake, exit_process=fake.exits.append, start_thread=False, backstop_seconds=None
    )
    dog.arm(application_id="a", run_id="b", attempt=1)
    fake.advance(1000)
    dog.check()
    captured = capfd.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err)["event"] == EVENT


def test_the_default_writer_skips_the_line_when_stderr_is_not_writable(monkeypatch, capfd):
    import select

    monkeypatch.setattr(select, "select", lambda r, w, x, t: ([], [], []))
    AttemptWatchdog._write_stderr("never written\n")
    assert capfd.readouterr().err == ""


def test_the_default_writer_waits_a_bounded_time_for_stderr(monkeypatch):
    import select

    seen = []
    monkeypatch.setattr(select, "select", lambda r, w, x, t: seen.append((w, t)) or ([], [], []))
    AttemptWatchdog._write_stderr("x\n")
    assert seen == [([2], 0.2)]


# --- the C-level backstop ----------------------------------------------------------------------


class FaultTimer:
    """Records what the watchdog asks faulthandler to do, without arming anything real."""

    def __init__(self, monkeypatch):
        import faulthandler

        self.calls = []
        monkeypatch.setattr(
            faulthandler,
            "dump_traceback_later",
            lambda timeout, repeat=False, file=None, exit=False: self.calls.append(("arm", timeout, file, exit)),
        )
        monkeypatch.setattr(faulthandler, "cancel_dump_traceback_later", lambda: self.calls.append(("cancel",)))


def backed(fake, **options):
    return AttemptWatchdog(
        180,
        600,
        monotonic=fake,
        exit_process=fake.exits.append,
        write=fake.lines.append,
        start_thread=False,
        **options,
    )


def test_the_backstop_is_armed_a_margin_after_the_deadline(monkeypatch):
    timer, fake = FaultTimer(monkeypatch), Fake()
    dog = backed(fake)
    dog.arm(application_id="a", run_id="b", attempt=1)
    (call,) = timer.calls
    kind, timeout, sink, exit_ = call
    assert (kind, exit_) == ("arm", True)
    assert timeout == pytest.approx(180 + 5.0 + 1.0)  # lease + grace + the default margin
    import os

    assert sink.name == os.devnull  # nothing is written by this path
    assert dog.fired == 0


def test_the_backstop_follows_every_renewal_and_the_ceiling(monkeypatch):
    timer, fake = FaultTimer(monkeypatch), Fake()
    dog = backed(fake, backstop_seconds=2.0)
    dog.arm(application_id="a", run_id="b", attempt=1)  # t = 0
    for step in (100, 170, 170):  # renewals at t = 100, 270 and 440
        fake.advance(step)
        dog.extend()
    timeouts = [call[1] for call in timer.calls]
    # lease 180 + grace 5 + margin 2 from each renewal, until the 600 s ceiling is closer than that:
    assert timeouts == pytest.approx([187, 187, 187, 600 + 5 + 2 - 440])


def test_the_backstop_is_cancelled_when_the_attempt_ends_or_the_thread_fires(monkeypatch):
    timer, fake = FaultTimer(monkeypatch), Fake()
    dog = backed(fake)
    dog.arm(application_id="a", run_id="b", attempt=1)
    dog.disarm()
    assert timer.calls[-1] == ("cancel",)
    dog.arm(application_id="a", run_id="b", attempt=2)
    fake.advance(1000)
    assert dog.check() is True
    assert timer.calls[-1] == ("cancel",)  # the thread acted, so the backstop is not needed


def test_without_a_backstop_faulthandler_is_never_touched(monkeypatch):
    timer, fake = FaultTimer(monkeypatch), Fake()
    dog = backed(fake, backstop_seconds=None)
    dog.arm(application_id="a", run_id="b", attempt=1)
    dog.extend()
    dog.disarm()
    assert timer.calls == []


@pytest.mark.parametrize("bad", [0, -1, 61, float("nan"), float("inf"), True, "1"])
def test_an_invalid_backstop_margin_is_refused(bad):
    with pytest.raises(ValueError):
        AttemptWatchdog(180, 600, backstop_seconds=bad, start_thread=False)


def test_a_disarmed_attempt_is_not_ended_by_the_backstop_later():
    import subprocess

    body = (
        "import time\n"
        "from app.attempt_watchdog import AttemptWatchdog\n"
        "dog = AttemptWatchdog(1, 1, grace_seconds=0.1, backstop_seconds=0.3)\n"
        "dog.arm(application_id='app-1', run_id='run-1', attempt=1)\n"
        "dog.disarm()\n"
        "time.sleep(2.5)\n"
    )
    child, _, survived = run_child(body, stderr=subprocess.PIPE)
    assert not survived and child.returncode == 0


# --- the real clock and a real thread -----------------------------------------------------------


def threaded(lease, ceiling, grace):
    fired = threading.Event()
    codes = []

    def exit_process(code):
        codes.append(code)
        fired.set()

    dog = AttemptWatchdog(
        lease, ceiling, grace_seconds=grace, exit_process=exit_process, write=lambda text: None,
        backstop_seconds=None,
    )
    return dog, fired, codes


def test_the_thread_fires_after_the_deadline_with_the_real_clock():
    dog, fired, codes = threaded(1, 1, 0.3)
    began = time.monotonic()
    dog.arm(application_id="a", run_id="b", attempt=1)
    assert fired.wait(5)
    elapsed = time.monotonic() - began
    assert codes == [75]
    assert 1.2 <= elapsed < 3.0  # 1 s lease + 0.3 s grace, with generous slack above


def test_the_thread_does_not_fire_after_a_disarm_or_while_renewals_keep_coming():
    dog, fired, codes = threaded(1, 10, 0.3)
    dog.arm(application_id="a", run_id="b", attempt=1)
    for _ in range(4):  # about 2 s of work, with a renewal every 0.5 s
        time.sleep(0.5)
        dog.extend()
    assert not fired.is_set()
    dog.disarm()
    assert not fired.wait(1.8)  # well past the last deadline
    assert codes == []


def test_the_defaults_are_the_monotonic_clock_and_a_hard_exit():
    import os

    dog = AttemptWatchdog(180, 600, start_thread=False)
    assert dog._monotonic is time.monotonic  # deltas of a monotonic clock, never wall-clock time
    assert dog._exit is os._exit  # no cleanup runs in a stuck process


def test_the_thread_watches_the_next_attempt_after_an_earlier_one_ended():
    dog, fired, codes = threaded(1, 1, 0.3)
    dog.arm(application_id="a", run_id="b", attempt=1)
    dog.disarm()
    time.sleep(0.3)  # the thread is idle now
    dog.arm(application_id="a", run_id="b", attempt=2)
    assert fired.wait(5)
    assert codes == [75]


def test_a_real_process_that_hangs_past_its_deadline_is_ended_with_code_75():
    """No fakes: a main thread blocked in a sleep is ended by the watchdog thread."""

    import json
    import pathlib
    import subprocess
    import sys

    backend = str(pathlib.Path(__file__).resolve().parents[2])
    program = (
        f"import sys, time; sys.path.insert(0, {backend!r})\n"
        "from app.attempt_watchdog import AttemptWatchdog\n"
        "dog = AttemptWatchdog(1, 1, grace_seconds=0.3)\n"
        "dog.arm(application_id='app-1', run_id='run-1', attempt=2)\n"
        "time.sleep(60)\n"
        "print('the attempt was never interrupted')\n"
    )
    began = time.monotonic()
    done = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=30)
    elapsed = time.monotonic() - began
    assert done.returncode == 75
    assert done.stdout == ""
    assert json.loads(done.stderr) == {
        "event": EVENT,
        "application_id": "app-1",
        "run_id": "run-1",
        "attempt": "2",
        "exit_code": 75,
    }
    assert elapsed < 15  # nowhere near the 60 s sleep


# --- what a Python thread alone cannot do (PR #167 review) ---------------------------------------


def run_child(body, *, stderr, timeout=10):
    """Run `body` in a fresh interpreter with the watchdog module importable; kill it if it survives."""

    import pathlib
    import subprocess
    import sys

    backend = str(pathlib.Path(__file__).resolve().parents[2])
    program = f"import sys; sys.path.insert(0, {backend!r})\n" + body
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


def test_a_process_stuck_in_gil_holding_work_is_still_ended():
    """A catastrophic regular expression holds the GIL, so no Python thread can run: the backstop acts."""

    import subprocess

    body = (
        "import re\n"
        "from app.attempt_watchdog import AttemptWatchdog\n"
        "dog = AttemptWatchdog(1, 1, grace_seconds=0.1)\n"
        "dog.arm(application_id='app-1', run_id='run-1', attempt=1)\n"
        "re.fullmatch(r'(a+)+$', 'a' * 32 + '!')\n"
        "print('never reached')\n"
    )
    child, elapsed, survived = run_child(body, stderr=subprocess.PIPE)
    assert not survived, "the process was still running well after its deadline"
    assert child.returncode in (75, 1)  # 75 if the thread got the GIL, 1 from the C-level backstop
    assert child.stdout.read() == b""
    assert elapsed < 6


def test_a_full_undrained_stderr_pipe_cannot_delay_the_exit():
    import subprocess

    body = (
        "import os, time\n"
        "from app.attempt_watchdog import AttemptWatchdog\n"
        "os.set_blocking(2, False)\n"
        "try:\n"
        "    while True:\n"
        "        os.write(2, b'x' * 4096)\n"
        "except BlockingIOError:\n"
        "    pass\n"
        "os.set_blocking(2, True)\n"
        "dog = AttemptWatchdog(1, 1, grace_seconds=0.1)\n"
        "dog.arm(application_id='app-1', run_id='run-1', attempt=1)\n"
        "time.sleep(60)\n"
    )
    child, elapsed, survived = run_child(body, stderr=subprocess.PIPE)
    assert not survived, "a blocked stderr write kept the process alive"
    assert child.returncode == 75
    assert b"worker.attempt_overrun" not in child.stderr.read()  # the pipe was full, the line was skipped
    assert elapsed < 6
