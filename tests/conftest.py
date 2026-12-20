"""Keep test settings independent of shell and dotenv configuration."""

import os
from importlib.util import find_spec
from pathlib import Path

import pytest

from app.core.config import Settings


@pytest.fixture(autouse=True)
def isolate_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Isolate settings from the checkout dotenv file and developer shell."""
    monkeypatch.chdir(tmp_path)
    for name in os.environ:
        if name.lower() in Settings.model_fields:
            monkeypatch.delenv(name)


@pytest.fixture
def settings() -> Settings:
    """Return isolated settings for a default application instance."""
    return Settings(app_env="testing")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    """Leave optional integration tests collected but skipped without the extra."""
    if find_spec("tortoise") is None:
        skip = pytest.mark.skip(reason="install with uv sync --extra db")
        for item in items:
            if item.get_closest_marker("db"):
                item.add_marker(skip)
