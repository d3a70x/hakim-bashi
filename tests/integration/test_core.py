"""Integration tests for the factory, probes, request tracking, and HTTP errors."""

import asyncio
import json
from uuid import UUID

import pytest
from fastapi import APIRouter, HTTPException
from httpx import ASGITransport, AsyncClient

from app.core.config import Settings
from app.core.lifespan import get_runtime
from app.core.logging import request_id_context
from app.factory import create_app
from tests.helpers import running_client


@pytest.mark.asyncio
async def test_default_routes_and_lifecycle(settings: Settings) -> None:
    app = create_app(settings)
    runtime = get_runtime(app)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/health")).json() == {"status": "ok"}
        assert (await client.get("/ready")).status_code == 503
    async with running_client(app) as client:
        assert runtime.started
        assert runtime.database is None
        assert (await client.get("/ready")).json() == {"status": "ready"}
        assert (await client.get("/docs")).status_code == 200
        assert (await client.get("/redoc")).status_code == 200
        schema = (await client.get("/openapi.json")).json()
        assert set(schema["paths"]) == {"/health", "/ready"}
        assert (await client.get("/api/v1/items")).status_code == 404
        assert (await client.post("/api/v1/slugs", json={"text": "a"})).status_code == 404
    assert not runtime.started


@pytest.mark.asyncio
async def test_factory_keeps_settings_lifespan_and_routes_isolated() -> None:
    router = APIRouter()

    @router.get("/feature")
    async def feature() -> str:
        return "registered"

    first = create_app(
        Settings(app_name="First", api_prefix="/api/v2", docs_enabled=False),
        api_routers=(router,),
    )
    second = create_app(Settings(app_name="Second"))
    async with running_client(first) as client, running_client(second) as other:
        assert first.title == "First"
        assert second.title == "Second"
        for path in ("/openapi.json", "/redoc", "/docs", "/api/v1/feature"):
            assert (await client.get(path)).status_code == 404
        assert (await client.get("/api/v2/feature")).json() == "registered"
        assert (await other.get("/api/v2/feature")).status_code == 404


@pytest.mark.asyncio
async def test_request_ids_and_logs_are_isolated(capsys: pytest.CaptureFixture[str]) -> None:
    router = APIRouter()

    @router.get("/echo/{value}")
    async def echo(value: str) -> str | None:
        await asyncio.sleep(0)
        return request_id_context.get()

    app = create_app(Settings(log_format="json"), api_routers=(router,))
    async with running_client(app) as client:
        first, second = await asyncio.gather(
            client.get(
                "/api/v1/echo/sensitive-path?token=query-secret", headers={"X-Request-ID": "one"}
            ),
            client.get("/api/v1/echo/another", headers={"X-Request-ID": "two"}),
        )
        for response, request_id in ((first, "one"), (second, "two")):
            assert response.headers["X-Request-ID"] == response.json() == request_id
        for headers in ({}, {"X-Request-ID": "bad value"}, {"X-Request-ID": "a" * 65}):
            generated = await client.get("/health", headers=headers)
            assert UUID(generated.headers["X-Request-ID"]).version == 4
        duplicate = await client.get(
            "/health", headers=[("X-Request-ID", "a"), ("X-Request-ID", "b")]
        )
        assert UUID(duplicate.headers["X-Request-ID"]).version == 4

    assert request_id_context.get() is None
    logs = capsys.readouterr().err
    assert "query-secret" not in logs
    assert "sensitive-path" not in logs
    records = {record["request_id"]: record for record in map(json.loads, logs.splitlines())}
    assert records["one"]["path"] == "/api/v1/echo/{value}"
    assert records["two"]["status"] == 200
    assert records["one"]["method"] == "GET"
    assert records["one"]["duration_ms"] >= 0


@pytest.mark.asyncio
async def test_errors_are_safe_and_preserve_headers(capsys: pytest.CaptureFixture[str]) -> None:
    router = APIRouter()

    @router.get("/protected")
    async def protected() -> None:
        raise HTTPException(401, "Credentials required.", headers={"WWW-Authenticate": "Bearer"})

    @router.get("/failure")
    async def failure() -> None:
        raise RuntimeError("private-error-detail")

    app = create_app(
        Settings(
            app_env="production",
            cors_enabled=True,
            cors_origins=("https://frontend.test",),
        ),
        api_routers=(router,),
    )
    async with running_client(app) as client:
        unauthorized = await client.get("/api/v1/protected")
        assert unauthorized.status_code == 401
        assert unauthorized.headers["WWW-Authenticate"] == "Bearer"
        method_error = await client.post("/health")
        assert method_error.status_code == 405
        assert method_error.headers["Allow"] == "GET"
        missing = await client.get("/missing?secret=hidden")
        assert missing.json()["instance"] == "/missing"
        response = await client.get(
            "/api/v1/failure",
            headers={"X-Request-ID": "correlation-id", "Origin": "https://frontend.test"},
        )
        assert response.status_code == 500
        assert response.headers["access-control-allow-origin"] == "https://frontend.test"
        assert response.headers["content-type"] == "application/problem+json"
        assert response.json() == {
            "type": "about:blank",
            "title": "Internal Server Error",
            "status": 500,
            "detail": "An unexpected error occurred.",
            "instance": "/api/v1/failure",
            "code": "INTERNAL_SERVER_ERROR",
            "request_id": "correlation-id",
        }

    log = capsys.readouterr().err
    assert "Unhandled application error" in log
    assert "correlation-id" in log
    assert "private-error-detail" not in log


@pytest.mark.asyncio
async def test_cors_is_opt_in(settings: Settings) -> None:
    preflight_headers = {
        "Origin": "https://frontend.test",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "X-Request-ID",
    }
    allowed = create_app(
        Settings(
            cors_enabled=True,
            cors_origins=("https://frontend.test",),
            cors_allow_credentials=True,
        )
    )
    async with running_client(create_app(settings)) as disabled, running_client(allowed) as enabled:
        response = await disabled.get("/health", headers={"Origin": "https://frontend.test"})
        assert "access-control-allow-origin" not in response.headers
        preflight = await enabled.options("/health", headers=preflight_headers)
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == "https://frontend.test"
        assert preflight.headers["access-control-allow-credentials"] == "true"
        assert "X-Request-ID" in preflight.headers
