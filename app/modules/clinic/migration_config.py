"""Tortoise migration CLI configuration using the application registry."""

from app.core.config import Settings
from app.infrastructure.database.config import tortoise_config
from app.modules.clinic.registration import CLINIC_DATABASE_APPS

TORTOISE_ORM = tortoise_config(Settings(), CLINIC_DATABASE_APPS)
