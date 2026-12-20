# Deployment

Build and run the default image with Docker or Compose:

```bash
docker build -t hakim-bashi-api .
docker run --rm -p 127.0.0.1:8000:8000 hakim-bashi-api
```

```bash
docker compose up --build -d --wait
curl -fsS http://127.0.0.1:8000/ready
docker compose down
```

The image uses a non-root user and installs locked runtime dependencies. The startup command runs Uvicorn directly through the Python module and allows 20 seconds to finish active requests on shutdown. Compose allows 40 seconds for request draining and resource cleanup. Use Docker Compose 2.24 or newer for optional `.env` support.

## Optional PostgreSQL

Use the Compose override to build with `INSTALL_DB=true` and start PostgreSQL on the private Compose network. Set the application URL, a 32-character-or-longer random `AUTH_TOKEN_SECRET`, and matching database credentials before bringing up the stack. For a fresh local volume:

```bash
export POSTGRES_PASSWORD="$(openssl rand -hex 24)"
export DATABASE_URL="postgres://app:${POSTGRES_PASSWORD}@postgres:5432/app"
export AUTH_TOKEN_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
docker compose -f compose.yml -f compose.db.yml up --build -d --wait
curl -fsS http://127.0.0.1:8000/ready
docker compose -f compose.yml -f compose.db.yml down
```

The `migrate` service applies the reviewed clinic migrations after PostgreSQL is healthy and before the app starts. The `postgres-data` volume persists across ordinary shutdowns. Keep using the credentials chosen when the database was initialized, or rotate them through PostgreSQL. You can override `POSTGRES_USER` and `POSTGRES_DB` and must match the application URL. The database host port stays private to the Compose network. [Compose startup ordering](https://docs.docker.com/compose/how-tos/startup-order/)

For an externally managed database, use `docker build --build-arg INSTALL_DB=true -t hakim-bashi-api:db .` and inject `DATABASE_ENABLED=true`, `DATABASE_URL`, and `AUTH_TOKEN_SECRET` at runtime. Create the first super administrator interactively with `python -m app.cli create-admin --username admin`. The fictional development seed command refuses to run outside development/testing.

## Production operation

- Set `APP_ENV=production`, `APP_DEBUG=false`, and the appropriate docs and CORS policy. Serve through TLS and trust forwarded headers only from your proxy.
- Inject secrets at runtime. Use a least-privilege app role, store backups, and run migrations with a separate deployment role before rolling out replicas.
- Use `/health` for liveness and `/ready` for traffic admission. Align container stop timeouts with request draining and resource shutdown.
- Size per-process connection pools and workers for the deployment. Validate proxy limits for request size and duration.
- Collect application JSON logs and configure ingress/server logs to keep query strings, sensitive headers, and request contents out of logs. See [extending the template](extending.md) for tracing and metrics.
