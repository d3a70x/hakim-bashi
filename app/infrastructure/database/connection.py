"""Optional Tortoise connections with an explicit lifetime and model context."""

import asyncio
import logging
import sqlite3
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from contextvars import Context, copy_context
from dataclasses import dataclass

import asyncpg
from tortoise.backends.asyncpg.client import AsyncpgDBClient
from tortoise.backends.base.client import BaseDBAsyncClient
from tortoise.backends.base.config_generator import expand_db_url
from tortoise.backends.sqlite.client import SqliteClient
from tortoise.context import TortoiseContext
from tortoise.exceptions import OperationalError

from app.core.config import Settings
from app.infrastructure.database.config import DatabaseApp, database_url, tortoise_config


def _bound_context(orm: TortoiseContext) -> Context:
    # Tortoise stores its context manager token on the instance. Copy the binding before
    # awaiting so concurrent requests can use the same ORM context safely.
    with orm:
        return copy_context()


@dataclass(frozen=True)
class Database:
    """Live connection and optional ORM registry owned by one application instance."""

    connection: BaseDBAsyncClient
    orm: TortoiseContext | None

    def request_context(self) -> Context | None:
        """Return a context for a request task if models were registered."""
        return None if self.orm is None else _bound_context(self.orm)

    async def is_ready(self, timeout_seconds: float) -> bool:
        """Check database connectivity within a bounded interval."""
        try:
            async with asyncio.timeout(timeout_seconds):
                await self.connection.execute_query("SELECT 1")
        except (
            OSError,
            OperationalError,
            asyncpg.PostgresError,
            asyncpg.InterfaceError,
            sqlite3.Error,
        ):
            return False
        return True


def _connection_without_models(settings: Settings) -> BaseDBAsyncClient:
    # TortoiseConfig requires at least one model module. The backend client supports
    # connectivity checks without inventing a model or creating a schema.
    url = database_url(settings)
    credentials = expand_db_url(url)["credentials"]
    backend = SqliteClient if url.startswith("sqlite://") else AsyncpgDBClient
    return backend(connection_name="default", **credentials)


@asynccontextmanager
async def open_database(
    settings: Settings,
    apps: Mapping[str, DatabaseApp],
    logger: logging.Logger,
    *,
    bind_context: bool = False,
) -> AsyncIterator[Database]:
    """Initialize Tortoise and verify connectivity, then release resources on exit."""
    # The driver's debug output can contain SQL parameters.
    for name in ("tortoise.db_client", "aiosqlite"):
        logging.getLogger(name).disabled = True

    connection: BaseDBAsyncClient | None = None
    orm: TortoiseContext | None = None
    try:
        try:
            async with asyncio.timeout(settings.database_startup_timeout):
                if apps:
                    orm = TortoiseContext()
                    await asyncio.create_task(
                        orm.init(config=tortoise_config(settings, apps)),
                        context=_bound_context(orm),
                    )
                    connection = orm.db()
                else:
                    connection = _connection_without_models(settings)
                # Connect before executing through a pool/lock wrapper, which assumes
                # startup succeeded before accepting concurrent queries.
                await connection.create_connection(with_db=True)
                await connection.execute_query("SELECT 1")
        except Exception as exc:
            raise RuntimeError(
                f"Database startup failed ({type(exc).__name__}). "
                "Check DATABASE_URL, database availability, and model registration."
            ) from None
        database = Database(connection, orm)
        if bind_context and orm is not None:
            with orm:
                yield database
        else:
            yield database
    finally:
        if connection is not None:
            try:
                if orm is not None:
                    await orm.close_connections()
                else:
                    await connection.close()
            except Exception as exc:
                logger.error("Database shutdown failed", extra={"error_type": type(exc).__name__})
                raise RuntimeError("Database shutdown failed") from None
