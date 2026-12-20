"""Exercise migrations, ORM wiring, readiness, and resource cleanup on SQLite."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
from asgi_lifespan import LifespanManager
from pydantic import SecretStr

from app.core.config import Settings
from app.core.lifespan import get_runtime
from app.factory import create_app
from examples.database_module.main import create_example_app
from tests.helpers import running_client

pytestmark = pytest.mark.db


@pytest.fixture
def migrated_database(tmp_path: Path) -> Settings:
    """Apply the shipped migration to an explicit, file-backed SQLite database."""
    url = f"sqlite://{tmp_path / 'items.sqlite3'}"
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tortoise",
            "-c",
            "examples.database_module.migration_config.TORTOISE_ORM",
            "migrate",
        ],
        cwd=tmp_path,
        env={
            **os.environ,
            "PYTHONPATH": str(Path(__file__).resolve().parents[2]),
            "DATABASE_ENABLED": "true",
            "DATABASE_URL": url,
            "AUTH_TOKEN_SECRET": "local-test-secret-012345678901234567890123456789",
        },
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return Settings(
        app_env="testing",
        database_enabled=True,
        database_url=SecretStr(url),
        auth_token_secret=SecretStr("local-test-secret-012345678901234567890123456789"),
    )


@pytest.mark.asyncio
async def test_items_api_on_migrated_database(migrated_database: Settings) -> None:
    app = create_example_app(migrated_database)
    async with running_client(app) as client:
        assert (await client.get("/ready")).status_code == 200
        root = "/api/v1/items"
        first, second = await asyncio.gather(
            client.post(root, json={"name": "  Notebook "}),
            client.post(root, json={"name": "Notebook"}),
        )
        created, conflict = sorted((first, second), key=lambda response: response.status_code)
        assert created.status_code == 201
        assert created.json()["name"] == "Notebook"
        assert conflict.status_code == 409
        assert conflict.json()["code"] == "ITEM_NAME_EXISTS"

        item_url = f"{root}/{created.json()['id']}"
        pen = await client.post(root, json={"name": "Pen"})
        assert (await client.get(root, params={"offset": 1, "limit": 1})).json() == {
            "items": [pen.json()],
            "limit": 1,
            "offset": 1,
        }
        assert (await client.get(root, params={"limit": 0})).status_code == 422
        assert (await client.post(root, json={"name": "   "})).json()["code"] == "EMPTY_ITEM_NAME"

        failed_update = await client.put(item_url, json={"name": "Pen", "description": "changed"})
        assert failed_update.status_code == 409
        assert failed_update.json()["code"] == "ITEM_NAME_EXISTS"
        assert (await client.get(item_url)).json() == created.json()
        updated = await client.put(item_url, json={"name": "Journal", "description": "lined"})
        assert updated.status_code == 200
        assert updated.json()["description"] == "lined"

        deleted = await client.delete(item_url)
        assert deleted.status_code == 204
        assert deleted.content == b""
        assert (await client.get(item_url)).json()["code"] == "ITEM_NOT_FOUND"
        assert (await client.put(item_url, json={"name": "Missing"})).status_code == 404
        assert (await client.delete(item_url)).status_code == 404


@pytest.mark.asyncio
async def test_database_apps_have_isolated_connections(
    migrated_database: Settings, tmp_path: Path
) -> None:
    from shutil import copyfile

    assert migrated_database.database_url is not None
    original = migrated_database.database_url.get_secret_value().removeprefix("sqlite://")
    other_path = tmp_path / "other.sqlite3"
    copyfile(original, other_path)
    other_settings = Settings(
        database_enabled=True,
        database_url=SecretStr(f"sqlite://{other_path}"),
        auth_token_secret=SecretStr("local-test-secret-012345678901234567890123456789"),
    )
    first = create_example_app(migrated_database)
    second = create_example_app(other_settings)
    async with running_client(first) as client, running_client(second) as other:
        root = "/api/v1/items"
        left, right = await asyncio.gather(
            client.post(root, json={"name": "First"}),
            other.post(root, json={"name": "Second"}),
        )
        assert (left.status_code, right.status_code) == (201, 201)
        assert (await client.get(root)).json()["items"] == [left.json()]
        assert (await other.get(root)).json()["items"] == [right.json()]


@pytest.mark.asyncio
async def test_readiness_times_out_and_database_is_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    app = create_app(
        Settings(
            database_enabled=True,
            database_url=SecretStr("sqlite://:memory:"),
            database_readiness_timeout=0.01,
            auth_token_secret=SecretStr("local-test-secret-012345678901234567890123456789"),
        )
    )
    runtime = get_runtime(app)
    closed = asyncio.Event()
    async with running_client(app) as client:
        assert runtime.started
        assert runtime.database is not None
        assert (await client.get("/ready")).status_code == 200
        assert (await client.get("/api/v1/items")).status_code == 404
        original_close = runtime.database.connection.close

        async def close() -> None:
            await original_close()
            closed.set()

        async def stalled_query(_: str) -> tuple[int, list[dict[str, object]]]:
            await asyncio.Event().wait()
            raise AssertionError("The readiness check should time out")

        monkeypatch.setattr(runtime.database.connection, "close", close)
        monkeypatch.setattr(runtime.database.connection, "execute_query", stalled_query)
        async with asyncio.timeout(1):
            unavailable = await client.get("/ready")
        assert unavailable.status_code == 503
        assert unavailable.json()["code"] == "HTTP_503"
        assert unavailable.headers["content-type"] == "application/problem+json"
        assert (await client.get("/health")).status_code == 200
    assert closed.is_set()
    assert runtime.database is None
    assert not runtime.started


@pytest.mark.asyncio
async def test_startup_failure_is_actionable_without_leaking_url(tmp_path: Path) -> None:
    settings = Settings(
        database_enabled=True,
        database_url=SecretStr(f"sqlite://{tmp_path / 'private-directory' / 'db.sqlite3'}"),
        auth_token_secret=SecretStr("local-test-secret-012345678901234567890123456789"),
    )
    app = create_app(settings)
    with pytest.raises(RuntimeError, match="Database startup failed") as info:
        async with LifespanManager(app):
            pytest.fail("The unavailable database should fail startup")
    assert "DATABASE_URL" in str(info.value)
    assert "private-directory" not in str(info.value)
    assert not get_runtime(app).started
