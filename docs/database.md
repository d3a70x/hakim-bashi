# Database

Install the optional extra with `uv sync --locked --extra db` and set `DATABASE_ENABLED=true`. The app validates `DATABASE_URL` before requests can be served. With no registered models, the enabled app opens the selected Tortoise backend client for connectivity and readiness. Supply explicit model registrations to initialize a Tortoise ORM registry as well.

| Backend | Configuration |
| --- | --- |
| SQLite | `sqlite://items.sqlite3` for a file relative to the working directory. Use `sqlite:///absolute/path/items.sqlite3` for an absolute file |
| SQLite in memory | `sqlite://:memory:` for a connection-local database. Useful for isolated tests with explicit schema setup |
| PostgreSQL | `postgres://USER:PASSWORD@HOST:5432/DATABASE` via asyncpg. Percent-encode reserved characters in credentials and source the actual URL from your environment |

Startup verifies connectivity and fails with an actionable diagnostic if it cannot connect. Shutdown closes the application’s connections. `/ready` runs a bounded connectivity query and returns 503 when unavailable. The probe checks connectivity even when an application has yet to apply its schema migrations.

## Model registration and migrations

The example’s [registration](../examples/database_module/registration.py) names its model and migrations modules. The app factory and the CLI [migration config](../examples/database_module/migration_config.py) use the same mapping. Register each adopted feature through your composition root and retain stable app labels once migrations exist.

Use the built-in Tortoise 1.1 migration tool. Set `DATABASE_ENABLED=true` and `DATABASE_URL` before running these commands. The Items example includes its initial migration, so start with `migrate`. [Tortoise migrations](https://tortoise.github.io/migration.html) · [Tortoise CLI](https://tortoise.github.io/cli.html)

```bash
uv run --locked --extra db tortoise -c examples.database_module.migration_config.TORTOISE_ORM migrate
uv run --locked --extra db tortoise -c examples.database_module.migration_config.TORTOISE_ORM history
```

For a new migrations package or a model change, update the registration, run `init` once for a new package, then use `makemigrations` and review the generated files:

```bash
uv run --locked --extra db tortoise -c examples.database_module.migration_config.TORTOISE_ORM init
uv run --locked --extra db tortoise -c examples.database_module.migration_config.TORTOISE_ORM makemigrations
```

Apply reviewed migrations in a separate deployment step before rolling out code. Lifespan opens connections and leaves schema changes to explicit commands. An in-memory SQLite schema disappears when its connection closes. Use a file for a CLI migration followed by a separate server or run explicit schema setup within an in-memory test’s lifetime.

## Transactions and isolation

Items replacement updates and rereads the record in one transaction. The service chooses the atomic boundary, and dependency wiring supplies Tortoise’s `in_transaction`. Each database-enabled app with models owns its connection context and binds it to request tasks. For multiple concurrent apps that register the same Tortoise model classes, keep the same backend dialect and model labels in one process. Run different dialects in separate processes because Tortoise builds dialect-specific metadata on the model classes. [Tortoise contexts](https://tortoise.github.io/migration_guide.html)

SQLite is convenient for local tests. For production workflows, verify database-specific behavior such as locks, constraints, and migration timing against the deployed PostgreSQL version.
