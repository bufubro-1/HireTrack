"""TDD tests for optional SES & candidate-access environment passthrough (#127, #90)."""

from __future__ import annotations

from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.config import Settings
from app.main import create_app


def test_empty_optional_ses_and_candidate_env_strings_do_not_break_startup(monkeypatch):
    env_vars = {
        "CANDIDATE_ACCESS_ENABLED": "false",
        "SES_REGION": "",
        "SES_SENDER_EMAIL": "",
        "CANDIDATE_ACCESS_CODE_TTL_SECONDS": "",
        "CANDIDATE_ACCESS_MAX_ATTEMPTS": "",
        "CANDIDATE_ACCESS_SESSION_TTL_SECONDS": "",
        "CANDIDATE_ACCESS_REQUEST_WINDOW_SECONDS": "",
        "CANDIDATE_ACCESS_REQUEST_LIMIT": "",
        "CANDIDATE_ACCESS_REQUEST_COOLDOWN_SECONDS": "",
        "CANDIDATE_ACCESS_IP_REQUEST_LIMIT": "",
        "NOTIFICATION_DISPATCH_ENABLED": "false",
        "NOTIFICATION_SYNTHETIC_RECIPIENTS": "",
    }
    for key, val in env_vars.items():
        monkeypatch.setenv(key, val)

    settings = Settings(_env_file=None)
    assert settings.candidate_access_enabled is False
    assert settings.ses_region is None
    assert settings.ses_sender_email is None
    assert settings.candidate_access_code_ttl_seconds is None
    assert settings.candidate_access_ip_request_limit is None
    assert settings.notification_dispatch_enabled is False
    assert settings.notification_synthetic_recipients is None

    app = create_app(settings)
    with TestClient(app) as client:
        assert client.get("/v1/health").status_code == 200
        assert app.state.candidate_code_sender is None


def test_non_empty_invalid_ses_values_still_fail_validation(monkeypatch):
    monkeypatch.setenv("SES_REGION", "not-a-region")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)

    monkeypatch.delenv("SES_REGION")
    monkeypatch.setenv("SES_SENDER_EMAIL", "not-an-email")
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_valid_ses_and_candidate_policy_env_vars_parse_cleanly(monkeypatch):
    env_vars = {
        "CANDIDATE_ACCESS_ENABLED": "true",
        "SES_REGION": "eu-north-1",
        "SES_SENDER_EMAIL": "synthetic-sender@example.com",
        "CANDIDATE_ACCESS_CODE_TTL_SECONDS": "600",
        "CANDIDATE_ACCESS_MAX_ATTEMPTS": "5",
        "CANDIDATE_ACCESS_SESSION_TTL_SECONDS": "900",
        "CANDIDATE_ACCESS_REQUEST_WINDOW_SECONDS": "900",
        "CANDIDATE_ACCESS_REQUEST_LIMIT": "3",
        "CANDIDATE_ACCESS_REQUEST_COOLDOWN_SECONDS": "60",
        "CANDIDATE_ACCESS_IP_REQUEST_LIMIT": "20",
        "NOTIFICATION_DISPATCH_ENABLED": "true",
        "NOTIFICATION_SYNTHETIC_RECIPIENTS": "synthetic-recipient@example.com",
    }
    for key, val in env_vars.items():
        monkeypatch.setenv(key, val)

    settings = Settings(_env_file=None)
    assert settings.candidate_access_enabled is True
    assert settings.ses_region == "eu-north-1"
    assert str(settings.ses_sender_email) == "synthetic-sender@example.com"
    assert settings.candidate_access_code_ttl_seconds == 600
    assert settings.candidate_access_max_attempts == 5
    assert settings.candidate_access_session_ttl_seconds == 900
    assert settings.candidate_access_request_window_seconds == 900
    assert settings.candidate_access_request_limit == 3
    assert settings.candidate_access_request_cooldown_seconds == 60
    assert settings.candidate_access_ip_request_limit == 20
    assert settings.notification_dispatch_enabled is True
    assert settings.notification_synthetic_recipients == "synthetic-recipient@example.com"
