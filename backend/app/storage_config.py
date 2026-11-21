"""Resume-storage composition shared by the API and the worker (DEL-02-02 / #85, #142).

Importing this module has no startup side effects, so the worker can use it without running the
API's ``create_app()`` before its own sanitized configuration checks.
"""

import logging
from collections.abc import Callable
from typing import Any

from app.config import Settings
from app.resume_storage import ResumeStore, S3ResumeStore
from app.s3_client import build_s3_client

logger = logging.getLogger(__name__)


def require_complete_storage_settings(settings: Settings) -> bool:
    """Return whether S3 resume storage is configured; reject half configuration.

    The message names the settings only, never their values.
    """

    configured = (settings.s3_region is not None, settings.s3_resume_bucket is not None)
    if any(configured) and not all(configured):
        raise ValueError("S3_REGION and S3_RESUME_BUCKET must be configured together")
    return all(configured)


def configured_resume_store(
    settings: Settings, build_client: Callable[..., Any] = build_s3_client
) -> ResumeStore | None:
    """Compose the reviewed S3 adapter from secret-free settings (DEL-02-02 / #85).

    Credentials come only from the AWS default chain (the runtime instance
    profile). A construction failure leaves storage unavailable, so upload
    endpoints answer with the existing safe 503 instead of provider details.
    """

    try:
        client = build_client(settings.s3_region)
    except Exception:  # noqa: BLE001 - SDK/provider errors must not reach logs or HTTP
        logger.warning("Resume storage unavailable: S3 client construction failed")
        return None
    return S3ResumeStore(client, settings.s3_resume_bucket)
