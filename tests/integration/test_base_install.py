"""Verify the entry point works in a clean environment without optional packages."""

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.base
def test_default_app_starts_without_database_dependencies(tmp_path: Path) -> None:
    exercise = """
import asyncio
import sys
from importlib.util import find_spec

from asgi_lifespan import LifespanManager
from httpx import ASGITransport, AsyncClient
from pydantic import SecretStr

from app.core.config import Settings
from app.factory import create_app
from app.main import app

async def main():
    for package in ('tortoise', 'asyncpg', 'aiosqlite'):
        assert find_spec(package) is None, f'{package} is installed in the base environment'
    async with LifespanManager(app) as manager:
        async with AsyncClient(transport=ASGITransport(app=manager.app), base_url='http://test') as client:
            response = await client.get('/ready')
            assert response.status_code == 200, response.text
    assert not any(name.split('.')[0] == 'tortoise' for name in sys.modules)
    settings = Settings(
        database_enabled=True,
        database_url=SecretStr('sqlite://:memory:'),
        auth_token_secret=SecretStr('local-test-secret-012345678901234567890123456789'),
    )
    try:
        async with LifespanManager(create_app(settings)):
            raise AssertionError('The database-enabled app started without the extra')
    except RuntimeError as exc:
        assert 'uv sync --extra db' in str(exc)

asyncio.run(main())
"""
    result = subprocess.run(
        [sys.executable, "-c", exercise],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[2])},
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
