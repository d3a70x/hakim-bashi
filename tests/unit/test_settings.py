"""Settings precedence and validation for opt-in features."""

from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings


def test_settings_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dotenv = tmp_path / ".env"
    dotenv.write_text("APP_NAME=dotenv\nAPP_PORT=9001\n", encoding="utf-8")
    monkeypatch.setenv("APP_NAME", "environment")

    assert Settings().app_name == "environment"
    explicit = Settings(app_name="explicit")
    assert (explicit.app_name, explicit.app_port) == ("explicit", 9001)
    dotenv.unlink()
    assert Settings().app_port == 8000


@pytest.mark.parametrize(
    "url",
    [None, "sqlite://", "sqlite://#fragment", "postgres://user:private@", "https://private/db"],
)
def test_invalid_database_configuration_hides_inputs(url: str | None) -> None:
    with pytest.raises(ValidationError, match="DATABASE_URL") as error:
        Settings(database_enabled=True, database_url=SecretStr(url) if url else None)
    assert "private" not in str(error.value)


def test_database_disabled_accepts_an_unused_url() -> None:
    assert not Settings(database_url=SecretStr("unused")).database_enabled


def test_cors_requires_origins_and_refuses_credentialed_wildcards() -> None:
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        Settings(cors_enabled=True)
    with pytest.raises(ValidationError, match="explicit origins"):
        Settings(cors_enabled=True, cors_origins=("*",), cors_allow_credentials=True)
    with pytest.raises(ValidationError, match="HTTP"):
        Settings(cors_enabled=True, cors_origins=("https://example.test/a",))


def test_production_rejects_debug() -> None:
    with pytest.raises(ValidationError, match="APP_DEBUG"):
        Settings(app_env="production", app_debug=True)


@pytest.mark.parametrize("prefix", ["", "/", "/api/v1/", "/api/..", "/api/{version}"])
def test_api_prefix_must_be_literal(prefix: str) -> None:
    with pytest.raises(ValidationError, match="API_PREFIX"):
        Settings(api_prefix=prefix)
