"""Shared by tests/test_local_mongodb_watchdog.py and the child process it starts.

A resume store on the file system, so the test process (intake) and the child process (worker) see the
same objects, and a worker policy scaled down so that a real watchdog deadline takes seconds, not minutes.
Synthetic data only.
"""

import hashlib
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.resume_storage import StorageUnavailable, StoredResume, UploadTarget
from app.worker_policy import WorkerPolicy

# Stage budget: 3 x 0.2 s + 2 s + 8 s of backoff = 10.6 s, so the lease must exceed it. The watchdog fires
# at the persisted lease expiry plus the grace.
POLICY = WorkerPolicy(lease_seconds=11, max_lease_seconds=20, max_attempts=3, provider_timeout_seconds=0.2)
GRACE_SECONDS = 1.0


class FileStore:
    """Versioned objects on disk: root/<digest of key>/<version> plus a content-type sidecar."""

    def __init__(self, root):
        self.root = Path(root)
        self._lock = threading.Lock()

    def _dir(self, key):
        return self.root / hashlib.sha256(key.encode()).hexdigest()

    def create_target(self, key, sha256, expires_in):
        return UploadTarget(
            "https://synthetic-upload.example.test/" + key,
            {"Content-Type": "application/pdf", "If-None-Match": "*"},
            datetime.now(UTC) + timedelta(seconds=expires_in),
        )

    def put(self, key, data, content_type="application/pdf"):
        with self._lock:
            directory = self._dir(key)
            directory.mkdir(parents=True, exist_ok=True)
            version = f"v{len(list(directory.glob('v*.bin'))) + 1}"
            (directory / f"{version}.bin").write_bytes(data)
            (directory / f"{version}.type").write_text(content_type)
            (directory / "current").write_text(version)
            return version

    def read(self, key, version=None):
        directory = self._dir(key)
        try:
            version = version or (directory / "current").read_text()
            data = (directory / f"{version}.bin").read_bytes()
            content_type = (directory / f"{version}.type").read_text()
        except (OSError, ValueError):
            raise StorageUnavailable() from None
        return StoredResume(version, content_type, data)

    def delete(self, key, version):
        for suffix in (".bin", ".type"):
            (self._dir(key) / f"{version}{suffix}").unlink(missing_ok=True)
