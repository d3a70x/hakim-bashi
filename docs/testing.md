# Testing

Unit tests exercise services and settings directly. The Items unit tests use an in-memory repository and transaction fake. Integration tests use HTTPX with explicit ASGI lifespan startup and shutdown. Database integration tests migrate temporary file-backed SQLite databases before exercising routes, transaction behavior, readiness, and cleanup. [HTTPX ASGI transport](https://www.python-httpx.org/advanced/transports/#asgi-transport)

```bash
# Base tests, including a subprocess that asserts Tortoise and its drivers are absent
uv sync --locked
uv run --no-sync pytest -m "not db"

# Database tests alongside common tests
uv sync --locked --extra db
uv run --no-sync pytest -m "not base"

# Run only database-marked tests with the extra installed
uv run --no-sync pytest -m db
```

A plain `uv run pytest` works from the base installation and reports database integration tests as skipped. With the extra installed, select `-m "not base"` because the `base` test asserts the absence of the extra.

```bash
uv lock --check
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked --extra db pyright
```

`make check` runs both installation modes and the quality checks. On GitHub, CI uses exact locked syncs in separate base and database jobs. The database job type-checks the whole project so it can resolve the optional adapter imports. Both jobs run the unit and integration tests applicable to their environment.
