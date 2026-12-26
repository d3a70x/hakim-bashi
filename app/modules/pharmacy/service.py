"""Medication and inventory workflows with transactional stock adjustments."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from decimal import Decimal
from typing import Any
from uuid import uuid4

from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from app.modules.auth.models import UserRecord
from app.modules.pharmacy.models import InventoryMovementType, Medication
from app.modules.pharmacy.repository import PharmacyRepository


class PharmacyService:
    def __init__(
        self,
        repository: PharmacyRepository,
        transaction: Callable[[], AbstractAsyncContextManager[object]],
    ) -> None:
        self.repository = repository
        self.transaction = transaction

    async def categories(self):
        return await self.repository.categories()

    async def create_category(self, name: str):
        if not name.strip():
            raise BusinessRuleError("Category name cannot be blank.")
        return await self.repository.create_category({"name": name.strip()})

    async def set_category_active(self, category_id: int, active: bool):
        row = await self.repository.category(category_id)
        if row is None:
            raise NotFoundError("Medication category not found.")
        row.active = active
        await row.save(update_fields=("active",))
        return row

    async def create_medication(self, values: dict[str, Any]):
        category = await self.repository.category(int(values["category_id"]))
        if category is None or not category.active:
            raise NotFoundError("Active medication category not found.")
        values["sale_price"] = Decimal(int(values["sale_price"]))
        values["code"] = uuid4().hex
        return await self.repository.create_medication(values)

    async def update_medication(self, medication_id: int, values: dict[str, Any]):
        row = await self.repository.medication(medication_id)
        if row is None:
            raise NotFoundError("Medication not found.")
        category = await self.repository.category(int(values["category_id"]))
        if category is None or not category.active:
            raise NotFoundError("Active medication category not found.")
        new_price = Decimal(int(values.pop("sale_price")))
        if new_price != row.sale_price:
            raise ConflictError(
                "Update medication prices through the price endpoint to preserve history."
            )
        for key, value in values.items():
            setattr(row, key, value)
        await self.repository.save(row)
        return row

    async def list_medications(self, search, category_id, low_stock, active, limit, offset):
        return await self.repository.list_medications(
            search, category_id, low_stock, active, limit, offset
        )

    async def change_price(self, medication_id: int, price: int, actor: UserRecord):
        async with self.transaction():
            row = await self.repository.medication(medication_id, lock=True)
            if row is None:
                raise NotFoundError("Medication not found.")
            new_price = Decimal(price)
            if row.sale_price != new_price:
                await self.repository.record_price(row, row.sale_price, new_price, actor.id)
                row.sale_price = new_price
                await self.repository.save(row)
        result = await self.repository.medication(medication_id)
        if result is None:
            raise NotFoundError("Medication not found.")
        return result

    async def bulk_change_prices(
        self, items: list[tuple[int, int]], actor: UserRecord
    ) -> list[Medication]:
        async with self.transaction():
            rows = []
            for medication_id, price in sorted(items):
                row = await self.repository.medication(medication_id, lock=True)
                if row is None:
                    raise NotFoundError("Medication not found.")
                rows.append((row, Decimal(price)))
            for row, new_price in rows:
                if row.sale_price != new_price:
                    await self.repository.record_price(row, row.sale_price, new_price, actor.id)
                    row.sale_price = new_price
                    await self.repository.save(row)
        updated: list[Medication] = []
        for medication_id, _ in items:
            row = await self.repository.medication(medication_id)
            if row is None:
                raise NotFoundError("Medication not found.")
            updated.append(row)
        return updated

    async def adjust_stock(
        self, medication_id: int, quantity_delta: int, note: str, actor: UserRecord
    ):
        async with self.transaction():
            row = await self.repository.medication(medication_id, lock=True)
            if row is None:
                raise NotFoundError("Medication not found.")
            if row.stock_quantity + quantity_delta < 0:
                raise BusinessRuleError("Stock quantity cannot become negative.")
            row.stock_quantity += quantity_delta
            await self.repository.save(row)
            await self.repository.movement(
                medication_id,
                actor.id,
                quantity_delta,
                note,
                InventoryMovementType.PURCHASE
                if quantity_delta > 0
                else InventoryMovementType.ADJUSTMENT,
            )
        result = await self.repository.medication(medication_id)
        if result is None:
            raise NotFoundError("Medication not found.")
        return result

    async def set_active(self, medication_id: int, active: bool):
        row = await self.repository.medication(medication_id)
        if row is None:
            raise NotFoundError("Medication not found.")
        row.active = active
        await self.repository.save(row)
        return row

    async def history(self, medication_id: int):
        if await self.repository.medication(medication_id) is None:
            raise NotFoundError("Medication not found.")
        return await self.repository.price_history(medication_id), await self.repository.movements(
            medication_id
        )

    async def deduct_for_invoice(
        self, invoice_id: int, items: list[tuple[int, int]], actor: UserRecord
    ) -> None:
        """Deduct grouped invoice quantities inside the caller's transaction."""
        for medication_id, quantity in items:
            reference_key = f"invoice:{invoice_id}:medication:{medication_id}"
            if await self.repository.movement_by_reference(reference_key):
                continue
            row = await self.repository.medication(medication_id, lock=True)
            if row is None:
                raise NotFoundError("Medication not found for dispensing.")
            if row.stock_quantity < quantity:
                raise BusinessRuleError(f"Insufficient stock for medication {row.code}.")
            row.stock_quantity -= quantity
            await self.repository.save(row)
            await self.repository.dispense_movement(
                medication_id, actor.id, quantity, reference_key
            )
