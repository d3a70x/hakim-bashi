"""Tortoise CLI config for the Items reference application."""

from app.core.config import Settings
from app.infrastructure.database.config import tortoise_config
from examples.database_module.registration import ITEMS_DATABASE_APPS

TORTOISE_ORM = tortoise_config(Settings(), ITEMS_DATABASE_APPS)
