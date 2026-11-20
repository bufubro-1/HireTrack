"""Reviewed SES runtime-client construction (DEL-08-03 / #102).

Callers such as candidate code delivery (#72) and the notification dispatcher
(#90) own their durable retry and reconciliation rules, so the SDK client makes
exactly one bounded attempt per call. Credentials come only from the AWS
default credential chain (the runtime instance profile on EC2); this module
never accepts or reads access keys. Importing it requires no AWS SDK.
"""

import re
from typing import Any

SES_CONNECT_TIMEOUT_SECONDS = 3
SES_READ_TIMEOUT_SECONDS = 5
# First attempt only: SDK automatic retries are disabled.
SES_TOTAL_MAX_ATTEMPTS = 1

_REGION = re.compile(r"^[a-z]{2}(-[a-z]+)+-\d$")


def require_bounded_ses_client(client: Any) -> None:
    config = getattr(getattr(client, "meta", None), "config", None)
    retries = getattr(config, "retries", None) or {}
    attempts = retries.get("total_max_attempts")
    no_retries = attempts == 1 if attempts is not None else retries.get("max_attempts") == 0
    timeouts = (getattr(config, "connect_timeout", None), getattr(config, "read_timeout", None))
    if not no_retries or any(
        not isinstance(value, (int, float)) or not 0 < value <= SES_READ_TIMEOUT_SECONDS
        for value in timeouts
    ):
        raise ValueError("SES sender requires bounded timeouts and no retries")


def ses_client_config() -> Any:
    """Return the reviewed botocore configuration for SES clients."""

    from botocore.config import Config

    return Config(
        connect_timeout=SES_CONNECT_TIMEOUT_SECONDS,
        read_timeout=SES_READ_TIMEOUT_SECONDS,
        retries={"total_max_attempts": SES_TOTAL_MAX_ATTEMPTS, "mode": "standard"},
    )


def build_ses_client(region_name: str, *, session: Any = None) -> Any:
    """Build an SES (v1 API) client for the project's selected Region.

    ``session`` is a ``boto3.session.Session``; one is created from the
    default credential chain when omitted. Construction makes no SES API call;
    the default credential providers may still make network requests (for
    example instance metadata or STS) while the client is built.
    """

    if not isinstance(region_name, str) or not _REGION.fullmatch(region_name):
        raise ValueError("A valid SES region is required")
    if session is None:
        import boto3

        session = boto3.session.Session()
    return session.client("ses", region_name=region_name, config=ses_client_config())
