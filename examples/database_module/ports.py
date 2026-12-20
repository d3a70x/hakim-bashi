"""Persistence contract shared by the Items service and its adapters."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Item:
    """An item as used by the application layer."""

    id: int
    name: str
    description: str | None


class ItemRepository(Protocol):
    """Operations required by the Items service."""

    async def create(self, name: str, description: str | None) -> Item:
        """Persist a new item, propagating conflicts."""
        ...

    async def get(self, item_id: int) -> Item | None:
        """Find an item by ID."""
        ...

    async def list(self, limit: int, offset: int) -> list[Item]:
        """Get a page of items in ID order."""
        ...

    async def replace(self, item_id: int, name: str, description: str | None) -> bool:
        """Replace an existing item and report whether it existed."""
        ...

    async def delete(self, item_id: int) -> bool:
        """Delete an item and report whether it existed."""
        ...


type Transaction = Callable[[], AbstractAsyncContextManager[object]]
