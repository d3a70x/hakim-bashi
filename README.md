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
docker compose up --build -d --wait
docker compose exec app python -m app.cli create-admin --username admin
docker compose exec app python -m app.cli seed-demo
```

Compose starts PostgreSQL, applies migrations, and then starts the API. Open [Swagger UI](http://127.0.0.1:8000/docs) when `DOCS_ENABLED=true`. The OpenAPI schema is at [`/openapi.json`](http://127.0.0.1:8000/openapi.json). For local development, keep `SMS_MODE=mock`. Supply webhook credentials outside source control. Run `python -m app.cli send-reminders` from a scheduler to send due reminders.

### Bundled clinic web interface

Open [the clinic homepage](http://127.0.0.1:8000/), [patient sign-in](http://127.0.0.1:8000/login), or [staff sign-in](http://127.0.0.1:8000/admin/login). FastAPI serves this Persian interface from `app/ui/` without a build step. The same Compose stack also serves the [React frontend](http://127.0.0.1:8080/) through Nginx. Both interfaces use the same API and PostgreSQL database.

To try booking on a fresh instance, create the first administrator with the CLI above. In the staff UI, create a doctor under Clinic Settings, add working hours under Work Schedule, then approve a patient registration and connect it to a medical record. Patients can then choose available slots on the Jalali calendar and view their visits, prescriptions, and invoices.

Run the frontend client checks with `node --test tests/frontend/*.test.mjs` (Node.js 22). The database integration tests also verify the served HTML, static assets, and the API routes used by the interface.

Run the server against an existing PostgreSQL instance with `uv sync --locked --extra db`, `DATABASE_ENABLED=true`, a valid `DATABASE_URL`, and a random `AUTH_TOKEN_SECRET`. Apply migrations with:

```bash
uv run --locked --extra db tortoise -c app.modules.clinic.migration_config.TORTOISE_ORM migrate
uv run --locked --extra db uvicorn app.main:app --reload
```

See the [store API guide](docs/shop.md), [API documentation](API_DOCUMENTATION.md), [database schema](DATABASE_SCHEMA.md), and [deployment guidance](docs/deployment.md).

## Stop Docker Compose

```bash
docker compose down
```

The PostgreSQL volume persists across ordinary shutdowns.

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

## Persian React frontend

The frontend lives in `frontend/` and includes separate staff and patient layouts. It uses React, strict TypeScript, Vite, Tailwind, React Router, TanStack Query and locally bundled Vazirmatn. See [the API integration guide](API_INTEGRATION.md), [backend gaps](BACKEND_API_GAPS.md) and [frontend verification report](FRONTEND_TEST_REPORT.md).

### Run the complete stack

Configure database credentials and the token secret as described above, then run:

```bash
docker compose up --build -d --wait
docker compose exec app python -m app.cli create-admin --username admin
```

Open [the frontend](http://127.0.0.1:8080). Patient sign-in is at `/login` and staff sign-in is at `/admin/login`. Set `FRONTEND_PORT` to override the web port. Create doctor accounts under staff settings. Set `FRONTEND_DOCTOR_IDS` to the comma-separated IDs of doctors patients can book without entering an ID. The web service serves a same-origin API proxy and handles direct navigation to SPA routes.

### Frontend development

Start the backend with the clinic database enabled and migrations applied. Use Node.js 24 and npm 11, matching the Docker build:

```bash
npm --prefix frontend ci
npm --prefix frontend run dev
npm --prefix frontend run typecheck
npm --prefix frontend run lint
npm --prefix frontend test
npm --prefix frontend run build
```

Vite defaults to `http://127.0.0.1:5173`. See [frontend environment options](frontend/.env.example) for proxy, clinic timezone and doctor settings.

### Browser tests

The Playwright suite writes fictional records and workflow transactions. Point it at a disposable clinic database with a super administrator and use a running frontend. Install Chromium with `npx playwright install chromium` from `frontend/`, or set `E2E_BROWSER_CHANNEL=chrome` for installed Google Chrome.

```bash
E2E_FRONTEND_URL=http://127.0.0.1:8080 \
E2E_BACKEND_URL=http://127.0.0.1:8000 \
E2E_ADMIN_USERNAME=qa-admin \
E2E_ADMIN_PASSWORD=fictional-test-2026 \
npm --prefix frontend run test:e2e
```

Set `E2E_SCREENSHOTS` to an output directory to capture the major workflow screens. Screenshots should be produced with fictional data only.
