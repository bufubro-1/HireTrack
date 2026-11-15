"""Reviewed S3 runtime-client construction for resume storage (DEL-02-01 / #81).

The client is injected into ``S3ResumeStore`` by the composition root. It signs
with SigV4 against the bucket's regional virtual-hosted endpoint, so browser
PUTs reach the bucket's Region directly instead of a global endpoint that may
redirect (redirects break signed browser uploads and CORS). The SDK adds
checksums only when an operation requires them, so presigned uploads carry
exactly the headers the adapter returns.

Credentials come only from the AWS default credential chain (the runtime
instance profile on EC2); this module never accepts or reads access keys.
Presigned URLs cannot outlive those temporary credentials. Importing this
module requires no AWS SDK.
"""

import re
from typing import Any

S3_CONNECT_TIMEOUT_SECONDS = 3
S3_READ_TIMEOUT_SECONDS = 10
# One SDK retry: head/get and version-specific deletes are idempotent.
# Proposed starting value, subject to review with the #81 adapter owner.
S3_TOTAL_MAX_ATTEMPTS = 2

_REGION = re.compile(r"^[a-z]{2}(-[a-z]+)+-\d$")


def s3_client_config() -> Any:
    """Return the reviewed botocore configuration for S3 clients."""

    from botocore.config import Config

    return Config(
        signature_version="s3v4",
        s3={"addressing_style": "virtual"},
        connect_timeout=S3_CONNECT_TIMEOUT_SECONDS,
        read_timeout=S3_READ_TIMEOUT_SECONDS,
        retries={"total_max_attempts": S3_TOTAL_MAX_ATTEMPTS, "mode": "standard"},
        request_checksum_calculation="when_required",
        response_checksum_validation="when_required",
    )


def build_s3_client(region_name: str, *, session: Any = None) -> Any:
    """Build an S3 client for the project's selected Region.

    ``session`` is a ``boto3.session.Session``; one is created from the
    default credential chain when omitted. Construction makes no S3 API call;
    the default credential providers may still make network requests (for
    example instance metadata or STS) while the client is built.
    """

    if not isinstance(region_name, str) or not _REGION.fullmatch(region_name):
        raise ValueError("A valid S3 region is required")
    if session is None:
        import boto3

        session = boto3.session.Session()
    return session.client("s3", region_name=region_name, config=s3_client_config())
