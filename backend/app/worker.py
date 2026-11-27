"""Worker runtime entrypoint (#142): ``python -m app.worker``.

Runs only ``process_one_assessment`` (never the extraction-only ``process_one_resume``, which
claims the same jobs) with ``INITIAL_MVP_POLICY`` unchanged and ``real_data=False``.

- Off by default (``WORKER_ENABLED``); a disabled start exits 0, so ``restart: on-failure`` does
  not restart it. Enabling the worker is the PM's separate decision (#98).
- Fails closed with exit 78 before any claim when configuration or a runtime component is missing
  or invalid. Messages name only the missing setting, never a value or a provider/driver message.
- Storage comes only from the reviewed ``configured_resume_store`` (no second S3 path).
- SIGTERM/SIGINT set a lock-free stop flag: an idle worker stops within ``STOP_CHECK_SECONDS``;
  a running attempt finishes (Compose ``stop_grace_period``) and nothing new is claimed. SIGALRM is left untouched for the
  #167 attempt watchdog, which ends the process by signal when an attempt outlives its lease.
- Repeated attempt errors exit 75 so the runtime restart policy starts a fresh process.
- After a job fails with a provider error or timeout (a ``429`` or ``503`` ends this way) the loop waits before
  claiming again: 60 s, doubling to at most 300 s while such failures go on, and from 60 s again once the
  provider has answered. The failed run is not retried; the wait spares the jobs still queued.
"""

from __future__ import annotations

import logging
import signal
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import ValidationError

from app.ai.anomalies import AnomalyCode, StageStatus
from app.ai.embeddings import configured_embedding_metadata
from app.ai.provider_factory import build_provider
from app.assessment_worker import process_one_assessment, sync_one_job_embedding
from app.attempt_watchdog import AttemptWatchdog
from app.config import Settings
from app.storage_config import (
    configured_resume_store,
    require_complete_storage_settings,
)
from app.worker_mongo import INITIAL_WORKER_MONGO_TIMEOUTS, build_worker_mongo_client
from app.worker_policy import INITIAL_MVP_POLICY, WorkerPolicy

logger = logging.getLogger(__name__)

EXIT_DISABLED = 0
EXIT_RETRY = 75  # EX_TEMPFAIL: repeated attempt errors; the restart policy starts a new process
EXIT_CONFIG = 78  # EX_CONFIG: missing or invalid configuration or component; nothing was claimed
MAX_CONSECUTIVE_FAILURES = 5
FAILURE_BACKOFF_SECONDS = 10.0
STOP_CHECK_SECONDS = 0.2  # longest delay between a stop request and the worker noticing it
PROVIDER_COOLDOWN_SECONDS = 60.0  # one per-minute quota window of the free tier
MAX_PROVIDER_COOLDOWN_SECONDS = 300.0
_PROVIDER_FAILURES = {AnomalyCode.PROVIDER_ERROR, AnomalyCode.PROVIDER_TIMEOUT}
_ANSWERED = {StageStatus.COMPLETED, StageStatus.UNCERTAIN}


@dataclass(frozen=True)
class WorkerComponents:
    """Runtime parts owned by other tasks, injected so the entrypoint stays testable offline.

    ``open_database(settings) -> (client, database)``: the bounded client of #168.
    ``build_provider(settings) -> AiProvider``: the provider factory of #99; no mock option.
    ``make_watchdog() -> AttemptWatchdog``: the #167 watchdog, or None when not available.
    """

    open_database: Callable[[Settings], tuple[Any, Any]]
    build_provider: Callable[[Settings], Any]
    make_watchdog: Callable[[], Any] | None = None


def _open_database(settings: Settings) -> tuple[Any, Any]:
    INITIAL_WORKER_MONGO_TIMEOUTS.check_against(INITIAL_MVP_POLICY)  # one operation must fit the lease slack
    client = build_worker_mongo_client(settings.mongodb_uri)
    return client, client[settings.mongodb_database]


def default_components() -> WorkerComponents:
    return WorkerComponents(
        open_database=_open_database,
        build_provider=build_provider,
        make_watchdog=AttemptWatchdog,
    )


class StopFlag:
    """Stop request that a signal handler can set without taking a lock.

    ``threading.Event.set()`` takes the event's condition lock. A signal handler runs on the main
    thread between bytecodes, possibly while ``Event.wait()`` holds that lock, so it can hang.
    Here the handler only assigns a bool, and ``wait`` sleeps in short slices that re-check it.
    """

    def __init__(self) -> None:
        self._requested = False

    def set(self) -> None:
        self._requested = True

    def is_set(self) -> bool:
        return self._requested

    def wait(self, seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while not self._requested:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            time.sleep(min(remaining, STOP_CHECK_SECONDS))
        return self._requested


def install_stop_handlers(stop: StopFlag) -> None:
    def request_stop(signum, frame) -> None:
        stop.set()

    for signum in (signal.SIGTERM, signal.SIGINT):
        signal.signal(signum, request_stop)


def _refuse(message: str) -> int:
    logger.error("Worker not started: %s.", message)
    return EXIT_CONFIG


def _missing_settings(settings: Settings) -> list[str]:
    missing = []
    if settings.mongodb_uri is None:
        missing.append("MONGODB_URI")
    if not require_complete_storage_settings(settings):
        missing.extend(["S3_REGION", "S3_RESUME_BUCKET"])
    return missing


def run_loop(
    db,
    store,
    provider,
    *,
    stop,
    policy: WorkerPolicy,
    poll_seconds: float,
    watchdog=None,
    embedding_metadata=None,
    process: Callable[..., Any] = process_one_assessment,
    sync_job_embedding: Callable[..., Any] = sync_one_job_embedding,
    max_consecutive_failures: int = MAX_CONSECUTIVE_FAILURES,
    failure_backoff_seconds: float = FAILURE_BACKOFF_SECONDS,
    provider_cooldown_seconds: float = PROVIDER_COOLDOWN_SECONDS,
    max_provider_cooldown_seconds: float = MAX_PROVIDER_COOLDOWN_SECONDS,
) -> int:
    """Claim and process jobs until stopped; returns the process exit status."""

    # A stop during the expired-claim scan must not lead to a new lease write.
    options = {"policy": policy, "real_data": False, "should_stop": stop.is_set}
    embed = getattr(provider, "embed", None)
    if callable(embed):
        options["embedder"] = embed
    if embedding_metadata is not None:
        options["embedding_metadata"] = embedding_metadata
    if watchdog is not None:
        options["watchdog"] = watchdog
    can_sync_job_embedding = embedding_metadata is not None and callable(getattr(provider, "embed_job", None))
    job_embedding_retry_after = {}
    failures = 0
    cooldown = provider_cooldown_seconds
    while not stop.is_set():
        if watchdog is not None:
            try:
                watchdog.ensure_ready()
            except Exception:  # noqa: BLE001 - a configuration error, not transient: do not retry
                logger.error("Worker stopping: attempt watchdog unavailable.")
                return EXIT_CONFIG
        try:
            result = process(db, store, provider, **options)
            job_outcome = (
                sync_job_embedding(
                    db, provider, embedding_metadata=embedding_metadata, real_data=False,
                    retry_after=job_embedding_retry_after,
                )
                if result is None and can_sync_job_embedding and not stop.is_set()
                else None
            )
        except Exception as exc:  # noqa: BLE001 - only the type is logged; messages may hold values
            failures += 1
            logger.warning(
                "Worker attempt error %s (%d/%d).", type(exc).__name__, failures, max_consecutive_failures
            )
            if failures >= max_consecutive_failures:
                logger.error("Worker stopping after repeated attempt errors; restart expected.")
                return EXIT_RETRY
            stop.wait(failure_backoff_seconds)
            continue
        failures = 0
        if result is None:
            if job_outcome is not None:
                logger.info(
                    "Worker job embedding finished: job=%s status=%s.",
                    job_outcome.get("job_id"),
                    job_outcome.get("status"),
                )
                job_status, job_anomaly = job_outcome.get("status"), job_outcome.get("anomaly_code")
                if job_status == StageStatus.FAILED and job_anomaly in _PROVIDER_FAILURES:
                    wait = min(cooldown, max_provider_cooldown_seconds)
                    logger.warning("Worker cooling down for %.0f s after %s.", wait, job_anomaly)
                    stop.wait(wait)
                    cooldown = wait * 2
                    continue
                if job_status == StageStatus.COMPLETED:
                    cooldown = provider_cooldown_seconds  # the provider answered
                    continue
            stop.wait(poll_seconds)
            continue
        logger.info(
            "Worker attempt finished: application=%s run=%s status=%s committed=%s.",
            result.get("application_id"),
            result.get("run_id"),
            result.get("processing_status"),
            result.get("committed"),
        )
        status, anomaly = result.get("processing_status"), result.get("anomaly_code")
        if status == StageStatus.FAILED and anomaly in _PROVIDER_FAILURES:
            wait = min(cooldown, max_provider_cooldown_seconds)
            logger.warning("Worker cooling down for %.0f s after %s.", wait, anomaly)
            stop.wait(wait)
            cooldown = wait * 2
        elif status in _ANSWERED or anomaly == AnomalyCode.SCHEMA_MISMATCH:
            cooldown = provider_cooldown_seconds  # the provider answered
    logger.info("Worker stopped.")
    return EXIT_DISABLED


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    components: WorkerComponents | None = None,
    stop: StopFlag | None = None,
    install_signals: bool = True,
    process: Callable[..., Any] = process_one_assessment,
) -> int:
    if argv:
        return _refuse("unexpected arguments")
    try:
        settings = settings if settings is not None else Settings()
    except ValidationError:
        return _refuse("invalid settings")
    if not settings.worker_enabled:
        logger.info("Worker disabled (WORKER_ENABLED is false); no claim loop started.")
        return EXIT_DISABLED
    try:
        missing = _missing_settings(settings)
    except ValueError:
        return _refuse("S3_REGION and S3_RESUME_BUCKET must be configured together")
    if missing:
        return _refuse("missing " + ", ".join(missing))
    components = components if components is not None else default_components()
    if components is None:
        return _refuse("runtime components (database client, provider, watchdog) are not available")
    store = configured_resume_store(settings)
    if store is None:
        return _refuse("resume storage unavailable")
    try:
        provider = components.build_provider(settings)
    except Exception:  # noqa: BLE001 - factory messages may name values
        return _refuse("AI provider configuration invalid")
    watchdog = None
    if components.make_watchdog is not None:
        try:
            watchdog = components.make_watchdog()
            watchdog.ensure_ready()
        except Exception:  # noqa: BLE001
            return _refuse("attempt watchdog unavailable")
    try:
        client, db = components.open_database(settings)
    except Exception:  # noqa: BLE001 - driver messages may quote the URI
        return _refuse("database configuration invalid")
    embedding_metadata = configured_embedding_metadata(settings)
    stop = stop if stop is not None else StopFlag()
    if install_signals:
        install_stop_handlers(stop)
    try:
        logger.info("Worker started.")
        return run_loop(
            db,
            store,
            provider,
            stop=stop,
            policy=INITIAL_MVP_POLICY,
            poll_seconds=settings.worker_poll_seconds,
            watchdog=watchdog,
            embedding_metadata=embedding_metadata,
            process=process,
        )
    finally:
        try:
            client.close()
        except Exception:  # noqa: BLE001
            logger.warning("Worker database client close failed.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(name)s %(message)s")
    raise SystemExit(main(sys.argv[1:]))
