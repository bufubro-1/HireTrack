"""BDD reaches only synthetic providers, even when process settings configure AWS."""

import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.parametrize("configuration", ["partial-env", "complete-env", "dotenv"])
def test_bdd_requisitions_and_workflow_ignore_ambient_aws(tmp_path, configuration):
    backend = Path(__file__).resolve().parents[1]
    values = {
        "S3_REGION": "eu-north-1",
        "CANDIDATE_ACCESS_ENABLED": "true",
        "CANDIDATE_ACCESS_HMAC_SECRET": "synthetic-bdd-isolation-value-00000000",
        "CANDIDATE_ACCESS_CODE_TTL_SECONDS": "600",
        "CANDIDATE_ACCESS_MAX_ATTEMPTS": "5",
        "CANDIDATE_ACCESS_SESSION_TTL_SECONDS": "900",
        "CANDIDATE_ACCESS_REQUEST_WINDOW_SECONDS": "900",
        "CANDIDATE_ACCESS_REQUEST_LIMIT": "3",
        "CANDIDATE_ACCESS_REQUEST_COOLDOWN_SECONDS": "60",
        "CANDIDATE_ACCESS_IP_REQUEST_LIMIT": "20",
        "SES_REGION": "eu-north-1",
        "SES_SENDER_EMAIL": "synthetic@example.com",
    }
    if configuration != "partial-env":
        values["S3_RESUME_BUCKET"] = "synthetic-bdd-isolation-bucket"
    environment = {
        key: value
        for key, value in os.environ.items()
        if key.upper() not in {"S3_RESUME_BUCKET", *values}
    }
    environment["PYTHONPATH"] = str(backend)
    if configuration == "dotenv":
        (tmp_path / ".env").write_text(
            "".join(f"{key}={value}\n" for key, value in values.items()),
            encoding="utf-8",
        )
    else:
        environment.update(values)

    # Load the Behave entry point in a fresh process to cover import-time settings.
    # The factory stand-ins record attempts even if application startup catches them.
    result = subprocess.run(
        [sys.executable, "-B", "-c", """
import sys
from unittest.mock import Mock, patch

from behave.__main__ import main

blocked = Mock(side_effect=AssertionError("External client construction blocked"))
with (
    patch("pymongo.MongoClient", blocked),
    patch("app.s3_client.build_s3_client", blocked),
    patch("app.ses_client.build_ses_client", blocked),
):
    status = main([
        sys.argv[1], "--tags", "@automated and (@uc01 or @uc04)",
        "--format", "progress", "--no-snippets", "--logging-level", "ERROR",
    ])
blocked.assert_not_called()
raise SystemExit(status)
""", str(backend / "tests/bdd/features")],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
