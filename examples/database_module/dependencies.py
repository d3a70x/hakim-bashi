"""Compose the Items service and its Tortoise adapters."""

from typing import Annotated

from fastapi import Depends
from tortoise.transactions import in_transaction

from examples.database_module.repository import TortoiseItemRepository
from examples.database_module.service import ItemService


async def get_item_service() -> ItemService:
    """Provide an Items service backed by the request's Tortoise context."""
    return ItemService(TortoiseItemRepository(), in_transaction)


ItemServiceDependency = Annotated[ItemService, Depends(get_item_service)]
