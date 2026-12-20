# Configuration

`Settings` loads explicit constructor values, environment variables, the UTF-8 `.env` in the working directory, and defaults in that order. Environment keys are case-insensitive. Empty environment values fall back to the next source. Copy [.env.example](../.env.example) for local development and supply production values through the runtime or a secret manager.

| Variable | Default | Behavior |
| --- | --- | --- |
| `APP_NAME` | `fastapi-boilerplate` | OpenAPI project title |
| `APP_VERSION` | `0.1.0` | OpenAPI application version |
| `APP_ENV` | `development` | One of `development`, `testing`, `staging`, `production` |
| `APP_DEBUG` | `false` | FastAPI debug setting. Production requires `false` |
| `APP_HOST` | `0.0.0.0` | Bind address when running `python -m app` |
| `APP_PORT` | `8000` | Bind port when running `python -m app`, between 1 and 65535 |
| `API_PREFIX` | `/api/v1` | Prefix for registered business routes |
| `DOCS_ENABLED` | `true` | Exposes `/docs`, `/redoc`, and `/openapi.json` |
| `LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL` |
| `LOG_FORMAT` | `console` | Application log output. Set `json` for structured ingestion |
| `CORS_ENABLED` | `false` | Enables CORS for `CORS_ORIGINS` |
| `CORS_ORIGINS` | `[]` | JSON array of origins including scheme and optional port, such as `["https://frontend.example"]` |
| `CORS_ALLOW_CREDENTIALS` | `false` | Credentialed requests require explicit origins |
| `DATABASE_ENABLED` | `false` | Enables the database lifecycle and readiness check |
| `DATABASE_URL` | unset | Required when enabled. Supports `postgres://`, `postgresql://`, and `sqlite://` |
| `DATABASE_STARTUP_TIMEOUT` | `10` | Positive startup connection timeout in seconds |
| `DATABASE_READINESS_TIMEOUT` | `2` | Positive readiness query timeout in seconds |

Uvicorn’s standalone CLI uses its own `--host` and `--port` options. Docker defaults to production mode, disabled docs, and JSON logging. Compose uses `APP_PORT` for the host port and binds the app to port 8000 inside the container.

Inject a `Settings` instance into `create_app(settings)` when running multiple apps or overriding defaults in tests. Tests isolate both the working directory and application environment variables.
