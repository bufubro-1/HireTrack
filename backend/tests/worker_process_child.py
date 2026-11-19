"""One worker attempt in its own process, for tests/test_local_mongodb_watchdog.py.

Run as ``python -m tests.worker_process_child`` from ``backend/``. The mode decides how the attempt
behaves; the real ``process_one_assessment`` and the real ``AttemptWatchdog`` do the rest, against a real
MongoDB. Configuration comes from environment variables so that nothing sensitive is on a command line.
Synthetic data only.
"""

import json
import os
import re
import sys
import time
from types import SimpleNamespace

from bson import ObjectId
from pymongo import MongoClient

from app.ai.provider import MockProvider
from app.ai.schemas import CandidateProfile
from app.assessment_worker import process_one_assessment
from app.attempt_watchdog import AttemptWatchdog
from tests.worker_process_support import GRACE_SECONDS, POLICY, FileStore


def entered():
    """Leave a marker so the test can tell the worker reached the code path it was meant to hang in."""
    with open(os.environ["WATCHDOG_TEST_MARKER"], "w") as marker:
        marker.write("entered")


def gave_up():
    """The hang returned by itself: end with a code the watchdog never produces."""
    os._exit(70)


class Hanging(MockProvider):
    """A provider whose profile stage never returns."""

    def __init__(self, how):
        super().__init__(CandidateProfile(skills=["python"], experience=[], education=[], total_experience_years=1))
        self.how = how

    def extract_profile(self, masked_text):
        entered()
        if self.how == "gil":
            re.fullmatch(r"(a+)+$", "a" * 64 + "!")  # catastrophic backtracking: holds the interpreter lock
        else:
            time.sleep(600)
        gave_up()  # only reached if the hang ended on its own, which the test treats as a failure


class HangAfterInsert:
    """The assessment collection, whose insert is applied and then never returns to the worker."""

    def __init__(self, collection):
        self.collection = collection

    def insert_one(self, document, *args, **kwargs):
        self.collection.insert_one(document, *args, **kwargs)
        entered()
        time.sleep(600)
        gave_up()

    def __getattr__(self, name):
        return getattr(self.collection, name)


def main():
    mode = os.environ["WATCHDOG_TEST_MODE"]
    application_id = ObjectId(os.environ["WATCHDOG_TEST_APPLICATION_ID"])
    client = MongoClient(os.environ["WATCHDOG_TEST_URI"], serverSelectionTimeoutMS=5000)  # naive datetimes
    db = client[os.environ["WATCHDOG_TEST_DATABASE"]]
    store = FileStore(os.environ["WATCHDOG_TEST_STORE"])
    provider = MockProvider(CandidateProfile(skills=["python", "fastapi"], experience=[], education=[], total_experience_years=3))
    if mode in {"hang_sleep", "hang_gil"}:
        provider = Hanging("gil" if mode == "hang_gil" else "sleep")
    elif mode == "hang_after_insert":
        db = SimpleNamespace(
            applications=db.applications,
            ai_assessments=HangAfterInsert(db.ai_assessments),
            job_requisitions=db.job_requisitions,
        )
    elif mode != "normal":
        raise SystemExit(64)
    outcome = process_one_assessment(
        db, store, provider, policy=POLICY, real_data=False, application_id=application_id,
        watchdog=AttemptWatchdog(grace_seconds=GRACE_SECONDS),
    )
    print(json.dumps({key: outcome.get(key) for key in ("run_id", "processing_status", "committed")}), flush=True)
    client.close()


if __name__ == "__main__":
    sys.exit(main())
