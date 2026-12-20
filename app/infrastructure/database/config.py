"""Explicit model registrations shared by application startup and migrations."""

from collections.abc import Mapping
from typing import NotRequired, TypedDict

from app.core.config import Settings


class DatabaseApp(TypedDict):
    """Tortoise registration for a label in the application composition root."""

    models: list[str]
    migrations: NotRequired[str]


def database_url(settings: Settings) -> str:
    """Return the validated database URL only at the infrastructure boundary."""
    if not settings.database_enabled or settings.database_url is None:
        raise ValueError("Set DATABASE_ENABLED=true and configure DATABASE_URL")
    return settings.database_url.get_secret_value()


def tortoise_config(settings: Settings, apps: Mapping[str, DatabaseApp]) -> dict[str, object]:
    """Build the same config for the Tortoise context and the migration CLI."""
    return {
        "connections": {"default": database_url(settings)},
        "apps": {label: dict(app, default_connection="default") for label, app in apps.items()},
    }
