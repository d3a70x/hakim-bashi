"""Store service composition."""

from typing import Annotated

from fastapi import Depends
from tortoise.transactions import in_transaction

from app.modules.shop.repository import ShopRepository
from app.modules.shop.service import ShopService


async def get_shop_service() -> ShopService:
    return ShopService(ShopRepository(), in_transaction)


ShopServiceDependency = Annotated[ShopService, Depends(get_shop_service)]
