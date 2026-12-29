"""Assemble the application and its selected adapters."""

from collections.abc import Mapping, Sequence

from fastapi import APIRouter, FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.api.router import create_router
from app.core.config import Settings
from app.core.error_handlers import UnexpectedErrorMiddleware, register_exception_handlers
from app.core.lifespan import Runtime, create_lifespan
from app.core.logging import configure_logging
from app.infrastructure.database.config import DatabaseApp
from app.middleware.database import DatabaseContextMiddleware
from app.middleware.request_id import RequestIDMiddleware


def create_app(
    settings: Settings | None = None,
    *,
    api_routers: Sequence[APIRouter] = (),
    database_apps: Mapping[str, DatabaseApp] | None = None,
) -> FastAPI:
    """Create an isolated app with explicit feature and model registration."""
    settings = settings if settings is not None else Settings()
    if database_apps and not settings.database_enabled:
        raise ValueError("Registered database models require DATABASE_ENABLED=true")

    runtime = Runtime(settings, configure_logging(settings))
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Clinic operations, patient services, and operational probes.",
        debug=settings.app_debug,
        docs_url="/docs" if settings.docs_enabled else None,
        redoc_url="/redoc" if settings.docs_enabled else None,
        openapi_url="/openapi.json" if settings.docs_enabled else None,
        lifespan=create_lifespan(runtime, database_apps or {}),
    )
    app.state.runtime = runtime

    register_exception_handlers(app)
    if database_apps:
        app.add_middleware(DatabaseContextMiddleware, runtime=runtime)
    app.add_middleware(UnexpectedErrorMiddleware, logger=runtime.logger)
    if settings.cors_enabled:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=settings.cors_allow_credentials,
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Content-Type", "Authorization", "X-Request-ID", "Idempotency-Key"],
            expose_headers=["X-Request-ID"],
        )
    app.add_middleware(RequestIDMiddleware, logger=runtime.logger, router=app.router)
    app.include_router(create_router(settings.api_prefix, api_routers))
    return app
