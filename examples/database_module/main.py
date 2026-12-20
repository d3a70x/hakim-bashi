"""ASGI factory for the opt-in Items reference app."""

from fastapi import FastAPI

from app.core.config import Settings
from app.factory import create_app
from examples.database_module.registration import ITEMS_DATABASE_APPS


def create_example_app(settings: Settings | None = None) -> FastAPI:
    """Mount the Items router alongside the operational endpoints."""
    settings = settings if settings is not None else Settings()
    if not settings.database_enabled:
        raise ValueError("The Items example requires DATABASE_ENABLED=true")
    try:
        from examples.database_module.router import router
    except ModuleNotFoundError as exc:
        if exc.name not in {"tortoise", "asyncpg", "aiosqlite"}:
            raise
        raise RuntimeError("The Items example requires `uv sync --extra db`.") from None
    return create_app(settings, api_routers=(router,), database_apps=ITEMS_DATABASE_APPS)
