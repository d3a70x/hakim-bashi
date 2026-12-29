"""Typed application settings and validation for opt-in features."""

import re
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

type LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Load settings from explicit values, the environment, and a local dotenv file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    app_name: str = "Hakim Bashi Clinic API"
    app_version: str = "0.1.0"
    app_env: Literal["development", "testing", "staging", "production"] = "development"
    app_debug: bool = False
    app_host: str = "0.0.0.0"
    app_port: Annotated[int, Field(ge=1, le=65535)] = 8000

    api_prefix: str = "/api/v1"
    docs_enabled: bool = True

    log_level: LogLevel = "INFO"
    log_format: Literal["console", "json"] = "console"

    cors_enabled: bool = False
    cors_origins: tuple[str, ...] = ()
    cors_allow_credentials: bool = False

    database_enabled: bool = False
    database_url: SecretStr | None = None
    database_startup_timeout: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 10.0
    database_readiness_timeout: Annotated[float, Field(gt=0, allow_inf_nan=False)] = 2.0

    clinic_timezone: str = "Asia/Tehran"
    auth_token_secret: SecretStr | None = None
    access_token_minutes: Annotated[int, Field(ge=1, le=60)] = 15
    refresh_token_days: Annotated[int, Field(ge=1, le=90)] = 30
    password_reset_otp_minutes: Annotated[int, Field(ge=1, le=30)] = 5
    sms_mode: Literal["mock", "webhook", "smsir"] = "mock"
    sms_webhook_url: str | None = None
    sms_api_token: SecretStr | None = None
    sms_template_id: Annotated[int | None, Field(gt=0)] = None

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        """Require one or more literal URL path segments."""
        if not re.fullmatch(r"(?:/[A-Za-z0-9._~-]+)+", value) or any(
            part in {".", ".."} for part in value.split("/")
        ):
            raise ValueError("API_PREFIX must be a URL path such as /api/v1")
        return value

    @model_validator(mode="after")
    def validate_enabled_features(self) -> Self:
        """Fail early when an active feature has unsafe or incomplete configuration."""
        if self.app_env == "production" and self.app_debug:
            raise ValueError("APP_DEBUG must be false in production")
        if self.cors_enabled:
            if not self.cors_origins:
                raise ValueError("CORS_ORIGINS is required when CORS is enabled")
            if self.cors_allow_credentials and "*" in self.cors_origins:
                raise ValueError("credentialed CORS requires explicit origins")
            for origin in self.cors_origins:
                if origin != "*" and not _is_origin(origin):
                    raise ValueError("CORS_ORIGINS must contain HTTP(S) origins without paths")
        if self.database_enabled and (
            self.database_url is None or not _is_database_url(self.database_url.get_secret_value())
        ):
            raise ValueError(
                "DATABASE_URL must be a valid postgres://, postgresql:// or sqlite:// URL"
            )
        try:
            ZoneInfo(self.clinic_timezone)
        except (ValueError, ZoneInfoNotFoundError):
            raise ValueError("CLINIC_TIMEZONE must be a valid IANA timezone") from None
        if self.database_enabled and (
            self.auth_token_secret is None or len(self.auth_token_secret.get_secret_value()) < 32
        ):
            raise ValueError(
                "AUTH_TOKEN_SECRET must contain at least 32 characters when DB is enabled"
            )
        if self.sms_mode == "webhook" and (
            self.sms_webhook_url is None or self.sms_api_token is None
        ):
            raise ValueError("SMS_WEBHOOK_URL and SMS_API_TOKEN are required for webhook SMS")
        if self.sms_mode == "smsir" and (not self.sms_api_token or not self.sms_template_id):
            raise ValueError("SMS_API_TOKEN and SMS_TEMPLATE_ID are required for sms.ir")
        return self


def _is_origin(value: str) -> bool:
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        return False
    return (
        not any(character.isspace() for character in value)
        and url.scheme in {"http", "https"}
        and bool(url.hostname)
        and url.username is None
        and (port is None or port > 0)
        and not url.path
        and "?" not in value
        and "#" not in value
        and "*" not in value
    )


def _is_database_url(value: str) -> bool:
    try:
        url = urlsplit(value)
        if value.startswith("sqlite://"):
            return bool((url.netloc + url.path).strip()) and "#" not in value
        port = url.port
    except ValueError:
        return False
    return (
        not any(character.isspace() for character in value)
        and url.scheme in {"postgres", "postgresql"}
        and bool(url.hostname)
        and (port is None or port > 0)
        and bool(url.path.lstrip("/"))
        and "#" not in value
    )
