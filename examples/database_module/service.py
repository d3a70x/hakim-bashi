"""Application operations and transaction boundaries for Items."""

from examples.database_module.exceptions import EmptyItemNameError, ItemNotFoundError
from examples.database_module.ports import Item, ItemRepository, Transaction


def _normalize_name(name: str) -> str:
    name = name.strip()
    if not name:
        raise EmptyItemNameError
    return name


class ItemService:
    """Execute Items workflows independently of HTTP and Tortoise."""

    def __init__(self, repository: ItemRepository, transaction: Transaction) -> None:
        self.repository = repository
        self.transaction = transaction

    async def create(self, name: str, description: str | None) -> Item:
        """Validate and create an item."""
        return await self.repository.create(_normalize_name(name), description)

    async def get(self, item_id: int) -> Item:
        """Fetch an existing item."""
        item = await self.repository.get(item_id)
        if item is None:
            raise ItemNotFoundError
        return item

    async def list(self, limit: int, offset: int) -> list[Item]:
        """Fetch a page of items."""
        return await self.repository.list(limit, offset)

    async def replace(self, item_id: int, name: str, description: str | None) -> Item:
        """Replace and read the row in one transaction."""
        name = _normalize_name(name)
        async with self.transaction():
            if not await self.repository.replace(item_id, name, description):
                raise ItemNotFoundError
            return await self.get(item_id)

    async def delete(self, item_id: int) -> None:
        """Remove an existing item."""
        if not await self.repository.delete(item_id):
            raise ItemNotFoundError
