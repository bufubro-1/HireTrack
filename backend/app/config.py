"""Runtime configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import EmailStr, Field, SecretStr, field_validator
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
    notification_dispatch_enabled: bool = False
    notification_synthetic_recipients: str | None = Field(default=None, repr=False)
    # AI provider for the durable worker (#99). Nothing is selected by default and there is no mock
    # fallback: the worker refuses to start unless all four are set. The key comes from the reviewed
    # runtime secret channel, free tier with billing off, synthetic data only (W2-D08). These are
    # deliberately plain strings: they are validated where they are used (app.ai.provider_factory),
    # so a wrong worker value cannot stop the API from starting.
    ai_provider: str | None = None
    gemini_api_key: SecretStr | None = Field(default=None, repr=False)
    gemini_model_id: str | None = None
    gemini_embedding_model_id: str | None = None
    # Secret-free S3 references (#81). Credentials come from the AWS default
    # chain (runtime instance profile), never from application settings.
    # Bucket names exclude dots, which break TLS for virtual-hosted URLs.
    s3_region: str | None = Field(default=None, pattern=r"^[a-z]{2}(-[a-z]+)+-\d$")
    s3_resume_bucket: str | None = Field(default=None, pattern=r"^[a-z0-9][a-z0-9-]{1,61}[a-z0-9]$")
    # #142 worker entrypoint. Off by default: enabling it is the PM's separate decision (#98).
    worker_enabled: bool = False
    worker_poll_seconds: float = Field(default=5.0, gt=0, le=60)
    # Optional semantic matching settings (#100). Stays off until Atlas vector index
    # setup and runtime privileges are verified. Non-secret identifiers only.
    semantic_matching_enabled: bool = False
    atlas_vector_index_name: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_.:-]{1,128}$")
    atlas_vector_index_version: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_.:-]{1,128}$")

    @field_validator(
        "candidate_access_code_ttl_seconds",
        "candidate_access_max_attempts",
        "candidate_access_session_ttl_seconds",
        "candidate_access_request_window_seconds",
        "candidate_access_request_limit",
        "candidate_access_request_cooldown_seconds",
        "candidate_access_ip_request_limit",
        "ses_region",
        "ses_sender_email",
        "notification_synthetic_recipients",
        "atlas_vector_index_name",
        "atlas_vector_index_version",
        mode="before",
    )
    @classmethod
    def _empty_string_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
