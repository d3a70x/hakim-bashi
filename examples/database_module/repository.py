"""Tortoise persistence implementation for the Items port."""

import sqlite3

from asyncpg import UniqueViolationError
from tortoise.exceptions import IntegrityError

from examples.database_module.exceptions import DuplicateItemNameError
from examples.database_module.models import ItemRecord
from examples.database_module.ports import Item


def _to_item(row: ItemRecord) -> Item:
    return Item(id=row.id, name=row.name, description=row.description)


def _is_name_conflict(error: IntegrityError) -> bool:
    cause = error.args[0] if error.args else None
    if isinstance(cause, UniqueViolationError):
        return getattr(cause, "constraint_name", None) == "items_name_key"
    return (
        isinstance(cause, sqlite3.IntegrityError)
        and cause.sqlite_errorcode == sqlite3.SQLITE_CONSTRAINT_UNIQUE
        and str(cause) == "UNIQUE constraint failed: items.name"
    )


class TortoiseItemRepository:
    """Translate ORM results and uniqueness failures into application values."""

    async def create(self, name: str, description: str | None) -> Item:
        """Insert an item and return the persisted value."""
        try:
            row = await ItemRecord.create(name=name, description=description)
        except IntegrityError as exc:
            if _is_name_conflict(exc):
                raise DuplicateItemNameError from None
            raise
        return _to_item(row)

    async def get(self, item_id: int) -> Item | None:
        """Find an item by primary key."""
        row = await ItemRecord.get_or_none(id=item_id)
        return _to_item(row) if row is not None else None

    async def list(self, limit: int, offset: int) -> list[Item]:
        """Read a deterministic page in primary-key order."""
        rows = await ItemRecord.all().order_by("id").offset(offset).limit(limit)
        return [_to_item(row) for row in rows]

    async def replace(self, item_id: int, name: str, description: str | None) -> bool:
        """Update an item through the current transaction."""
        try:
            count = await ItemRecord.filter(id=item_id).update(name=name, description=description)
        except IntegrityError as exc:
            if _is_name_conflict(exc):
                raise DuplicateItemNameError from None
            raise
        return count == 1

    async def delete(self, item_id: int) -> bool:
        """Delete an item by primary key."""
        return await ItemRecord.filter(id=item_id).delete() == 1
