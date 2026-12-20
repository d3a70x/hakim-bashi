"""Single model registration used by both the app and the migration CLI."""

from app.infrastructure.database.config import DatabaseApp

ITEMS_DATABASE_APPS: dict[str, DatabaseApp] = {
    "items": {
        "models": ["examples.database_module.models"],
        "migrations": "examples.database_module.migrations",
    },
}
