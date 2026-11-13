"""Version-bound resume storage boundary. No cloud credentials are handled here.

The S3 adapter accepts an already configured SDK client from the deployment
composition root. Selecting/installing that SDK and enabling a live runtime
remain AWS-02 review gates; the default application has no storage adapter.
"""

from base64 import b64encode
from dataclasses import dataclass
from typing import Any, Protocol

from app.ai.pdf_extraction import MAX_PDF_BYTES


class StorageUnavailable(Exception):
    """Safe storage error; provider errors must never reach HTTP or audit output."""


@dataclass(frozen=True)
class UploadTarget:
    url: str
    headers: dict[str, str]


@dataclass(frozen=True)
class StoredResume:
    version: str
    content_type: str
    data: bytes


class ResumeStore(Protocol):
    def create_target(self, key: str, sha256: str, expires_in: int) -> UploadTarget: ...

    def read(self, key: str, version: str | None = None) -> StoredResume: ...

    def delete(self, key: str, version: str) -> None: ...


class S3ResumeStore:
    """Candidate AWS-02 adapter for a private, versioned, conditional-write bucket.

    Bucket policy, IAM, CORS, lifecycle rules and SDK support must be separately
    reviewed. Presigning alone does not establish those controls.
    """

    def __init__(self, client: Any, bucket: str):
        self.client = client
        self.bucket = bucket

    def create_target(self, key: str, sha256: str, expires_in: int) -> UploadTarget:
        checksum = b64encode(bytes.fromhex(sha256)).decode("ascii")
        try:
            url = self.client.generate_presigned_url(
                "put_object",
                Params={
                    "Bucket": self.bucket,
                    "Key": key,
                    "ContentType": "application/pdf",
                    "IfNoneMatch": "*",
                    "ChecksumSHA256": checksum,
                },
                ExpiresIn=expires_in,
                HttpMethod="PUT",
            )
        except Exception:  # noqa: BLE001 - injected SDK failures must not expose provider details
            raise StorageUnavailable() from None
        return UploadTarget(
            url,
            {
                "Content-Type": "application/pdf",
                "If-None-Match": "*",
                "x-amz-checksum-sha256": checksum,
            },
        )

    def read(self, key: str, version: str | None = None) -> StoredResume:
        try:
            if version is None:
                version = self.client.head_object(Bucket=self.bucket, Key=key).get(
                    "VersionId"
                )
            if not version or version == "null":
                raise StorageUnavailable()
            response = self.client.get_object(
                Bucket=self.bucket, Key=key, VersionId=version
            )
            body = response["Body"]
            try:
                # Bounded even when provider metadata understates the object size.
                data = body.read(MAX_PDF_BYTES + 1)
            finally:
                body.close()
            if response.get("VersionId") != version:
                raise StorageUnavailable()
            return StoredResume(version, response.get("ContentType", ""), data)
        except Exception:  # noqa: BLE001 - normalize SDK/stream failures at the storage boundary
            raise StorageUnavailable() from None

    def delete(self, key: str, version: str) -> None:
        try:
            self.client.delete_object(Bucket=self.bucket, Key=key, VersionId=version)
        except Exception:  # noqa: BLE001 - normalize SDK errors without retaining their content
            raise StorageUnavailable() from None
