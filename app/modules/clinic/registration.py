"""Explicit model and migration registration for the optional clinic application."""

from app.infrastructure.database.config import DatabaseApp

CLINIC_DATABASE_APPS: dict[str, DatabaseApp] = {
    "users": {"models": ["app.modules.auth.models"], "migrations": "app.modules.auth.migrations"},
    "patients": {
        "models": ["app.modules.patients.models"],
        "migrations": "app.modules.patients.migrations",
    },
    "appointments": {
        "models": ["app.modules.appointments.models"],
        "migrations": "app.modules.appointments.migrations",
    },
    "pharmacy": {
        "models": ["app.modules.pharmacy.models"],
        "migrations": "app.modules.pharmacy.migrations",
    },
    "clinical": {
        "models": ["app.modules.clinical.models"],
        "migrations": "app.modules.clinical.migrations",
    },
    "billing": {
        "models": ["app.modules.billing.models"],
        "migrations": "app.modules.billing.migrations",
    },
    "shop": {"models": ["app.modules.shop.models"], "migrations": "app.modules.shop.migrations"},
    "admin": {"models": ["app.modules.admin.models"], "migrations": "app.modules.admin.migrations"},
}
