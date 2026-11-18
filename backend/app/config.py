"""Runtime configuration and opt-in staging secret files."""

from functools import lru_cache
from os import environ
from pathlib import Path

from pydantic import EmailStr, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration for the API process; secrets are never returned by endpoints."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "HireTrack API"
    api_prefix: str = "/v1"
    mongodb_uri: SecretStr | None = Field(default=None, repr=False)
    mongodb_database: str = "hiretrack"
    jwt_secret: SecretStr | None = Field(default=None, repr=False)
    cors_origins: str = "http://localhost:5173"
    # SDD-D01 lifetimes and DEL-02's approved three-issuance limit.
    # Explicit configuration is still required before public intake is enabled.
    application_upload_secret_ttl_seconds: int | None = Field(default=None, ge=1800, le=1800)
    resume_upload_url_ttl_seconds: int | None = Field(default=None, ge=600, le=600)
    resume_completion_ttl_seconds: int | None = Field(default=None, ge=900, le=900)
    resume_upload_max_attempts: int | None = Field(default=None, ge=3, le=3)
    # Explicit opt-in; candidate access has its own secret and reviewed policy.
    candidate_access_enabled: bool = False
    candidate_access_hmac_secret: SecretStr | None = Field(default=None, repr=False)
    candidate_access_code_ttl_seconds: int | None = Field(default=None, ge=1)
    candidate_access_max_attempts: int | None = Field(default=None, ge=1)
    candidate_access_session_ttl_seconds: int | None = Field(default=None, ge=1)
    candidate_access_request_window_seconds: int | None = Field(default=None, ge=1)
    candidate_access_request_limit: int | None = Field(default=None, ge=1)
    candidate_access_request_cooldown_seconds: int | None = Field(default=None, ge=1)
    candidate_access_ip_request_limit: int | None = Field(default=None, ge=1)
    # Secret-free SES references (#102). Credentials come from the AWS default
    # chain (runtime instance profile), never from application settings.
    ses_region: str | None = Field(default=None, pattern=r"^[a-z]{2}(-[a-z]+)+-\d$")
    ses_sender_email: EmailStr | None = None
    # Secret-free S3 references (#81). Credentials come from the AWS default
    # chain (runtime instance profile), never from application settings.
    # Bucket names exclude dots, which break TLS for virtual-hosted URLs.
    s3_region: str | None = Field(default=None, pattern=r"^[a-z]{2}(-[a-z]+)+-\d$")
    s3_resume_bucket: str | None = Field(default=None, pattern=r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


def _read_staging_secret(directory: Path, filename: str) -> SecretStr:
    path = directory / filename
    error = f"Invalid staging secret file: {filename}."
    try:
        if not path.is_file():
            raise ValueError(error)
        value = path.read_bytes().decode("utf-8")
    except (OSError, UnicodeError):
        raise ValueError(error) from None

    # Validate the original text so line breaks cannot be normalized away.
    if not value.strip() or value.splitlines() != [value] or "\0" in value:
        raise ValueError(error)
    return SecretStr(value)


def staging_secret_overrides(*, require_jwt: bool) -> dict[str, SecretStr | None]:
    """Read only the staging files required by the caller."""
    directory_setting = environ.get("HIRETRACK_STAGING_SECRETS_DIR")
    if directory_setting is None:
        return {}

    directory = Path(directory_setting)
    if not directory.is_absolute():
        raise ValueError("HIRETRACK_STAGING_SECRETS_DIR must be an absolute path.")

    return {
        "mongodb_uri": _read_staging_secret(directory, "mongodb_uri"),
        "jwt_secret": _read_staging_secret(directory, "jwt_secret") if require_jwt else None,
    }


@lru_cache
def get_settings() -> Settings:
    return Settings(**staging_secret_overrides(require_jwt=True))
