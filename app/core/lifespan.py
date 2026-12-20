"""Startup and shutdown for application-owned state."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import TYPE_CHECKING

from fastapi import FastAPI
from starlette.types import StatelessLifespan

from app.core.config import Settings
from app.infrastructure.database.config import DatabaseApp

if TYPE_CHECKING:
    from app.infrastructure.database.connection import Database


@dataclass
class Runtime:
    """Resources that belong to one application instance."""

    settings: Settings
    logger: logging.Logger
    started: bool = False
    database: Database | None = None


def get_runtime(app: FastAPI) -> Runtime:
    """Return the runtime configured by the application factory."""
    runtime: Runtime = app.state.runtime
    return runtime


def create_lifespan(
    runtime: Runtime, database_apps: Mapping[str, DatabaseApp]
) -> StatelessLifespan[FastAPI]:
    """Build an isolated lifespan for the selected application resources."""

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        # Uvicorn's normal access log includes the URL query string.
        logging.getLogger("uvicorn.access").disabled = True
        if not runtime.settings.database_enabled:
            runtime.started = True
            try:
                yield
            finally:
                runtime.started = False
            return

        try:
            from app.infrastructure.database.connection import open_database
        except ModuleNotFoundError as exc:
            if exc.name not in {"tortoise", "asyncpg", "aiosqlite"}:
                raise
            raise RuntimeError(
                "Database support requires the db extra. Run `uv sync --extra db`."
            ) from None

        async with open_database(runtime.settings, database_apps, runtime.logger) as database:
            runtime.database = database
            runtime.started = True
            try:
                yield
            finally:
                runtime.started = False
                runtime.database = None

    return lifespan
