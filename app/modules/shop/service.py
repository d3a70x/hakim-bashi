"""Catalog management and paid-order fulfillment."""

import base64
import binascii
import hashlib
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime
from typing import Any

from tortoise.exceptions import IntegrityError

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.modules.shop.models import OrderStatus
from app.modules.shop.repository import ShopRepository
from app.modules.shop.schemas import OrderCreate


def decode_image(value: str) -> tuple[str, bytes]:
    header, separator, encoded = value.partition(",")
    types = {
        "data:image/jpeg;base64": "image/jpeg",
        "data:image/png;base64": "image/png",
        "data:image/webp;base64": "image/webp",
    }
    content_type = types.get(header)
    if not separator or content_type is None:
        raise BusinessRuleError("Use a JPEG, PNG or WebP base64 data URL.")
    try:
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as error:
        raise BusinessRuleError("Invalid image data.") from error
    signatures = {
        "image/jpeg": data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9"),
        "image/png": data.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in data[-12:],
        "image/webp": data.startswith(b"RIFF") and data[8:12] == b"WEBP",
    }
    if not 0 < len(data) <= 2_000_000 or not signatures[content_type]:
        raise BusinessRuleError("Invalid image format or image exceeds 2 MB.")
    return content_type, data


class ShopService:
    def __init__(
        self,
        repository: ShopRepository,
        transaction: Callable[[], AbstractAsyncContextManager[object]],
    ) -> None:
        self.repository = repository
        self.transaction = transaction

    async def category(self, category_id: int, *, lock: bool = False):
        row = await self.repository.category(category_id, lock)
        if row is None:
            raise NotFoundError("Shop category not found.")
        return row

    async def save_category(self, values: dict[str, Any], category_id: int | None = None):
        try:
            async with self.transaction():
                if category_id is None:
                    deleted = await self.repository.deleted_category_named(values["name"])
                    if deleted:
                        deleted.active = values["active"]
                        deleted.deleted_at = None
                        await deleted.save()
                        return deleted
                    return await self.repository.create_category(values)
                row = await self.category(category_id, lock=True)
                row.name, row.active = values["name"], values["active"]
                await row.save()
                return row
        except IntegrityError as error:
            raise ConflictError("Shop category already exists.") from error

    async def delete_category(self, category_id: int) -> None:
        async with self.transaction():
            row = await self.category(category_id, lock=True)
            if await self.repository.category_has_products(category_id):
                raise ConflictError("Category contains products.")
            row.active = False
            row.deleted_at = datetime.now(UTC)
            await row.save()

    async def product(self, product_id: int, *, lock: bool = False):
        row = await self.repository.product(product_id, lock)
        if row is None:
            raise NotFoundError("Shop product not found.")
        return row

    async def save_product(self, values: dict[str, Any], product_id: int | None = None):
        image_data = values.pop("image_data", None)
        image = decode_image(image_data) if image_data else None
        async with self.transaction():
            await self.category(values["category_id"], lock=True)
            if product_id is None:
                row = await self.repository.create_product(values)
                assert row is not None
            else:
                row = await self.product(product_id, lock=True)
                for key, value in values.items():
                    setattr(row, key, value)
                await row.save()
            if image:
                await self.repository.save_image(row.id, *image)
        return await self.product(row.id)

    async def delete_product(self, product_id: int) -> None:
        async with self.transaction():
            row = await self.product(product_id, lock=True)
            row.active = False
            row.deleted_at = datetime.now(UTC)
            await row.save()

    async def change_stock(self, product_id: int, delta: int):
        async with self.transaction():
            row = await self.product(product_id, lock=True)
            if not 0 <= row.stock + delta <= 1_000_000_000:
                raise ConflictError("Stock must remain between zero and one billion.")
            row.stock += delta
            await row.save()
        return row

    async def create_order(self, payload: OrderCreate, key: str | None = None):
        digest = hashlib.sha256(payload.model_dump_json().encode()).hexdigest() if key else None

        def existing_order(row):
            if row.request_hash != digest:
                raise ConflictError("This order key was already used for different details.")
            return row

        if key and (existing := await self.repository.order_by_key(key)):
            return existing_order(existing)
        try:
            return await self._create_order(payload, key, digest)
        except IntegrityError:
            if key and (existing := await self.repository.order_by_key(key)):
                return existing_order(existing)
            raise

    async def _create_order(self, payload: OrderCreate, key: str | None, digest: str | None):
        async with self.transaction():
            items = []
            total = 0
            for line in sorted(payload.items, key=lambda item: item.product_id):
                product = await self.product(line.product_id, lock=True)
                if (
                    not product.active
                    or not product.category.active
                    or product.stock < line.quantity
                ):
                    raise ConflictError("Product is unavailable or has insufficient stock.")
                items.append(
                    {
                        "product_id": product.id,
                        "product_name": product.name,
                        "quantity": line.quantity,
                        "unit_price": product.price,
                    }
                )
                total += product.price * line.quantity
                if total > 9_007_199_254_740_991:
                    raise BusinessRuleError("Order total exceeds the supported amount.")
            return await self.repository.create_order(
                {
                    **payload.model_dump(exclude={"items"}),
                    "total": total,
                    "request_key": key,
                    "request_hash": digest,
                },
                items,
            )

    async def order(self, order_id: int, *, lock: bool = False):
        row = await self.repository.order(order_id, lock)
        if row is None:
            raise NotFoundError("Shop order not found.")
        return row

    async def confirm_payment(self, order_id: int, reference: str):
        async with self.transaction():
            row = await self.order(order_id, lock=True)
            if row.status != OrderStatus.AWAITING_PAYMENT:
                raise ConflictError("Order is already paid or shipped.")
            for line in await self.repository.order_items(order_id):
                product = await self.product(line.product_id, lock=True)
                if (
                    not product.active
                    or not product.category.active
                    or product.stock < line.quantity
                ):
                    raise ConflictError("Product is unavailable or has insufficient stock.")
                product.stock -= line.quantity
                await product.save()
            row.status = OrderStatus.PAID
            row.payment_reference = reference
            row.paid_at = datetime.now(UTC)
            await row.save()
            return row

    async def confirm_shipment(self, order_id: int):
        async with self.transaction():
            row = await self.order(order_id, lock=True)
            if row.status != OrderStatus.PAID:
                raise ConflictError("Only paid orders can be shipped.")
            row.status = OrderStatus.SHIPPED
            row.shipped_at = datetime.now(UTC)
            await row.save()
            return row
