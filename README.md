# FastAPI Boilerplate

A Python 3.12+ backend template built around feature modules, explicit dependency injection, and a small operational core. Business rules live in services, HTTP contracts live at the edge, and relational persistence is available through the optional `db` extra.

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

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). Set `REPOSITORY_URL` to the URL of the repository you want to clone, or start with `uv sync` from an existing checkout. uv can install the Python version selected by `.python-version`.

```bash
git clone "$REPOSITORY_URL" fastapi-boilerplate
cd fastapi-boilerplate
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

## Docker

```bash
docker compose up --build -d --wait
docker compose down
```

Use [the PostgreSQL Compose override](docs/deployment.md#optional-postgresql) to build the database image and start PostgreSQL with persistent storage. The standalone Docker image serves the default app. Adopt an example into `app/` when you want to ship that feature in the image.

## Quality checks

| Task | Make | Direct commands |
| --- | --- | --- |
| Format | `make format` | `uv run --locked ruff format .` |
| Lint | `make lint` | `uv run --locked ruff check .` |
| Type check | `make typecheck` | `uv run --locked --extra db pyright` |
| Base tests | `make test` | `uv sync --locked` then `uv run --no-sync pytest -m "not db"` |
| Database and common tests | `make test-db` | `uv sync --locked --extra db` then `uv run --no-sync pytest -m "not base"` |
| Both installation modes | `make check` | Run both test commands, then `uv lock --check`, `uv run --no-sync ruff check .`, `uv run --no-sync ruff format --check .`, and `uv run --no-sync pyright` |

See the [testing guide](docs/testing.md) for running selected tests.

## Start a project from this template

Enable **Template repository** in the source repository’s GitHub settings. In the template repository, select **Use this template**, create a new repository, and clone it. [GitHub template setup](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-template-repository) · [Creating a repository from a template](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-repository-from-a-template)

1. Rename the project in `pyproject.toml`, the README, and the application name in `app/core/config.py` and `.env.example`. Update package and API versions where appropriate, then run `uv lock`.
2. Add features under `app/modules/<feature_name>/`. Follow the [module guide](docs/module-guide.md) to adopt either example, register routes and models, and test the feature.
3. Give Codex, Claude Code, Cursor, or another coding agent [AGENTS.md](AGENTS.md) as its starting point. For agents that require their own instructions, add a pointer asking them to read that file before making changes.
4. Choose a software license before offering the code for unrestricted public reuse.

[Architecture](docs/architecture.md) · [Conventions](docs/conventions.md) · [Configuration](docs/configuration.md) · [Database](docs/database.md) · [Testing](docs/testing.md) · [Deployment](docs/deployment.md) · [Extending](docs/extending.md) · [Module guide](docs/module-guide.md) · [Decisions](docs/decisions/)
