# Hakim Bashi Clinic API

A Python 3.12+ FastAPI backend for the Persian traditional medicine clinic “حکیم باشی”. It uses feature modules, explicit dependency injection, PostgreSQL through Tortoise ORM, and Jalali calendar support. Business rules live in services and HTTP contracts live at the edge.

- Application factory with typed settings, lifespan management, and configurable OpenAPI docs
- Unversioned liveness and readiness probes, opt-in CORS, and Problem Details responses
- Console and JSON logs with request IDs, duration, and route templates
- Runnable slug and Items examples, plus unit and integration tests
- Locked uv environments, non-root Docker builds, and CI for both installation modes

## Architecture

```mermaid
flowchart LR
    Client["HTTP client"] --> Router["Feature router"]
    Router --> Service["Feature service"]
    Service -->|"when persistence is needed"| Port["Repository contract"]
    Adapter["Tortoise repository"] -. implements .-> Port
    Adapter --> DB[("PostgreSQL or SQLite")]
    Factory["Application factory"] --> Router
    Factory --> Lifespan["Resource lifespan"]
```

Start with the files a feature needs and add contracts or adapters when they enable independent tests or a concrete integration. See the [architecture guide](docs/architecture.md).

| Path | Responsibility |
| --- | --- |
| `app/main.py`, `app/factory.py` | Default ASGI entry point and explicit composition |
| `app/core/`, `app/api/`, `app/middleware/` | Configuration, lifecycle, HTTP policies, and shared wiring |
| `app/modules/health/` | Operational endpoints |
| `app/infrastructure/database/` | Optional Tortoise configuration and connection lifecycle |
| `examples/` | Standalone stateless and database reference applications |
| `tests/unit/`, `tests/integration/` | Service and HTTP/persistence tests |
| `docs/`, `AGENTS.md` | Project guides, decisions, and agent instructions |

## Quick start

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and start from this checkout. The default app serves health and readiness probes. Clinic routes require the database extra and are registered only when `DATABASE_ENABLED=true`.

```bash
uv sync --locked
cp .env.example .env
uv run uvicorn app.main:app --reload
```

From another terminal:

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/ready
```

Open [Swagger UI](http://127.0.0.1:8000/docs) for the default operations. Settings come from explicit overrides, environment variables, and the optional `.env` file. Set `DOCS_ENABLED=false` to disable Swagger UI, ReDoc, and the OpenAPI schema. Use `uv run python -m app` to bind the server with `APP_HOST` and `APP_PORT`. See the [configuration reference](docs/configuration.md).

## Examples

The slug example runs with the base installation. Start it in place of the default server. Use a second terminal for the request:

```bash
uv run uvicorn examples.stateless_module.main:app --reload
```

```bash
curl -fsS http://127.0.0.1:8000/api/v1/slugs \
  -H 'Content-Type: application/json' --data '{"text":"Crème brûlée 101!"}'
```

For the Items example, use the `db` extra and apply the included migration explicitly. The following commands use a local SQLite file:

```bash
uv sync --locked --extra db
export DATABASE_ENABLED=true
export DATABASE_URL=sqlite://items.sqlite3
uv run --locked --extra db tortoise -c examples.database_module.migration_config.TORTOISE_ORM migrate
uv run --locked --extra db uvicorn examples.database_module.main:create_example_app --factory --reload
```

With the Items server running:

```bash
curl -fsS http://127.0.0.1:8000/api/v1/items \
  -H 'Content-Type: application/json' --data '{"name":"Notebook","description":"Lined"}'
curl -fsS 'http://127.0.0.1:8000/api/v1/items?limit=20&offset=0'
```

The example also supports retrieving, replacing, and deleting an item at `/api/v1/items/{id}`. The [database guide](docs/database.md) covers PostgreSQL, model registration, migrations, and transaction boundaries.

## Clinic backend with PostgreSQL

Copy `.env.example` to `.env`, set a database password and a random token secret, then set `DATABASE_URL` to use the same PostgreSQL credentials. Generate a token secret with `python -c 'import secrets; print(secrets.token_urlsafe(48))'`.

```bash
# Edit .env: set AUTH_TOKEN_SECRET, POSTGRES_PASSWORD, and
# DATABASE_URL=postgres://app:<same-password>@postgres:5432/app
docker compose -f compose.yml -f compose.db.yml up --build -d --wait
docker compose -f compose.yml -f compose.db.yml exec app python -m app.cli create-admin --username admin
docker compose -f compose.yml -f compose.db.yml exec app python -m app.cli seed-demo
```

The migration service applies reviewed migrations before the API starts. Then open `http://127.0.0.1:8000/docs` when `DOCS_ENABLED=true`. For local development, keep `SMS_MODE=mock`; use the configured webhook provider only with credentials supplied outside source control. Run `python -m app.cli send-reminders` from a scheduler to send due reminders.

Run the server against an existing PostgreSQL instance with `uv sync --locked --extra db`, `DATABASE_ENABLED=true`, a valid `DATABASE_URL`, and a random `AUTH_TOKEN_SECRET`. Apply migrations with:

```bash
uv run --locked --extra db tortoise -c app.modules.clinic.migration_config.TORTOISE_ORM migrate
uv run --locked --extra db uvicorn app.main:app --reload
```

See [API documentation](API_DOCUMENTATION.md), [database schema](DATABASE_SCHEMA.md), and [deployment guidance](docs/deployment.md).

## Docker

```bash
docker compose up --build -d --wait
docker compose down
```

The PostgreSQL Compose override builds the clinic image and starts PostgreSQL with persistent storage. `compose.yml` alone serves operational probes without the clinic modules.

## Quality checks

| Task | Make | Direct commands |
| --- | --- | --- |
| Format | `make format` | `uv run --locked ruff format .` |
| Lint | `make lint` | `uv run --locked ruff check .` |
| Type check | `make typecheck` | `uv run --locked --extra db pyright` |
| Base tests | `make test` | `uv sync --locked` then `uv run --no-sync pytest -m "not db"` |
| Database and common tests | `make test-db` | `uv sync --locked --extra db` then `uv run --no-sync pytest -m "not base"` |
| Both installation modes | `make check` | Run both test commands, then `uv lock --check`, `uv run --no-sync ruff check .`, `uv run --no-sync ruff format --check .`, and `uv run --no-sync pyright` |

See the [testing guide](docs/testing.md) for base and database test modes. `uv sync --locked --extra db` installs the optional relational driver.

## Start a project from this template

Enable **Template repository** in the source repository’s GitHub settings. In the template repository, select **Use this template**, create a new repository, and clone it. [GitHub template setup](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-template-repository) · [Creating a repository from a template](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template)

1. Rename the project in `pyproject.toml`, the README, and the application name in `app/core/config.py` and `.env.example`. Update package and API versions where appropriate, then run `uv lock`.
2. Add features under `app/modules/<feature_name>/`. Follow the [module guide](docs/module-guide.md) to adopt either example, register routes and models, and test the feature.
3. Give Codex, Claude Code, Cursor, or another coding agent [AGENTS.md](AGENTS.md) as its starting point. For agents that require their own instructions, add a pointer asking them to read that file before making changes.
4. Choose a software license before offering the code for unrestricted public reuse.

[Architecture](docs/architecture.md) · [Conventions](docs/conventions.md) · [Configuration](docs/configuration.md) · [Database](docs/database.md) · [Testing](docs/testing.md) · [Deployment](docs/deployment.md) · [Extending](docs/extending.md) · [Module guide](docs/module-guide.md) · [Decisions](docs/decisions/)
