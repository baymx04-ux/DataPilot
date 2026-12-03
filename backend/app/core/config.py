"""Application settings loaded from environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_NAME: str = "DataPilot"
    APP_SECRET_KEY: str = Field(
        default="",
        description="Secret key used to sign JWT access tokens. Must be set in production.",
    )

    DATABASE_URL: str = ""

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = ""
    GEMINI_TIMEOUT_SECONDS: int = 45
    GEMINI_MAX_RETRIES: int = 2

    UPLOAD_DIR: str = "./data/uploads"
    MAX_UPLOAD_SIZE_MB: int = 25
    MAX_CSV_ROWS: int = 500000
    MAX_CSV_COLUMNS: int = 200

    SANDBOX_IMAGE: str = "datapilot-sandbox:latest"
    SANDBOX_TIMEOUT_SECONDS: int = 20
    SANDBOX_MEMORY_LIMIT: str = "512m"
    SANDBOX_CPU_LIMIT: str = "1.0"
    SANDBOX_PIDS_LIMIT: int = 64
    SANDBOX_OUTPUT_LIMIT_BYTES: int = 1048576

    MAX_AGENT_ATTEMPTS: int = 3
    MAX_CONCURRENT_SANDBOX_JOBS: int = 1

    # Auth token lifetime (decoupled from GEMINI_TIMEOUT_SECONDS)
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Safe caching settings (Prompt 31)
    CACHE_ENABLED: bool = True
    CACHE_TTL_SECONDS: int = 86400  # 24 hours
    ANALYSIS_POLICY_VERSION: str = "v1"

    @field_validator("APP_SECRET_KEY")
    @classmethod
    def _validate_secret_key(cls, v: str) -> str:
        if not v:
            raise ValueError(
                "APP_SECRET_KEY must be set. Generate one with: "
                "python -c 'import secrets; print(secrets.token_urlsafe(32))'"
            )
        return v


settings = Settings()
