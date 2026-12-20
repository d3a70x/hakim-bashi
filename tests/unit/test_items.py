"""Items service tests using an in-memory repository and transaction fake."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest

from examples.database_module.exceptions import (
    DuplicateItemNameError,
    EmptyItemNameError,
    ItemNotFoundError,
)
from examples.database_module.ports import Item
from examples.database_module.service import ItemService


class MemoryItems:
    """In-memory test double with rollback and unique names."""

    def __init__(self) -> None:
        self.items: dict[int, Item] = {}
        self.in_transaction = False
        self.commits = 0
        self.rollbacks = 0
        self.next_id = 1

    def _check_name(self, item_id: int, name: str) -> None:
        if any(item.id != item_id and item.name == name for item in self.items.values()):
            raise DuplicateItemNameError

    async def create(self, name: str, description: str | None) -> Item:
        self._check_name(self.next_id, name)
        item = Item(self.next_id, name, description)
        self.items[item.id] = item
        self.next_id += 1
        return item

    async def get(self, item_id: int) -> Item | None:
        return self.items.get(item_id)

    async def list(self, limit: int, offset: int) -> list[Item]:
        return list(self.items.values())[offset : offset + limit]

    async def replace(self, item_id: int, name: str, description: str | None) -> bool:
        assert self.in_transaction
        if item_id not in self.items:
            return False
        self._check_name(item_id, name)
        self.items[item_id] = Item(item_id, name, description)
        return True

    async def delete(self, item_id: int) -> bool:
        return self.items.pop(item_id, None) is not None

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[None]:
        self.in_transaction = True
        snapshot = self.items.copy()
        try:
            yield
        except Exception:
            self.items = snapshot
            self.rollbacks += 1
            raise
        else:
            self.commits += 1
        finally:
            self.in_transaction = False


@pytest.mark.asyncio
async def test_item_service_workflow() -> None:
    repository = MemoryItems()
    service = ItemService(repository, repository.transaction)

    first = await service.create("  Notebook ", None)
    second = await service.create("Pen", None)
    assert first.name == "Notebook"
    assert await service.list(1, 1) == [second]
    with pytest.raises(EmptyItemNameError):
        await service.create("  ", None)
    with pytest.raises(DuplicateItemNameError):
        await service.replace(first.id, "Pen", "conflict")
    assert repository.rollbacks == 1
    assert await service.get(first.id) == first
    assert await service.replace(first.id, "Journal", "Updated") == Item(
        first.id, "Journal", "Updated"
    )
    assert repository.commits == 1
    await service.delete(first.id)
    with pytest.raises(ItemNotFoundError):
        await service.get(first.id)


@pytest.mark.asyncio
async def test_replace_and_delete_report_missing_items() -> None:
    repository = MemoryItems()
    service = ItemService(repository, repository.transaction)
    with pytest.raises(ItemNotFoundError):
        await service.replace(99, "Missing", None)
    with pytest.raises(ItemNotFoundError):
        await service.delete(99)
