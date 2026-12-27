"""Tortoise queries for medication categories, prices, and stock movements."""

from typing import Any

from tortoise.expressions import F, Q

from app.modules.pharmacy.models import (
    InventoryMovement,
    InventoryMovementType,
    Medication,
    MedicationCategory,
    MedicationPriceHistory,
)


class PharmacyRepository:
    async def categories(self):
        return await MedicationCategory.all().order_by("name")

    async def create_category(self, values: dict[str, Any]):
        return await MedicationCategory.create(**values)

    async def category(self, category_id: int, *, lock: bool = False):
        query = MedicationCategory.filter(id=category_id)
        return await (query.select_for_update() if lock else query).first()

    async def category_has_medications(self, category_id: int) -> bool:
        return await Medication.filter(category_id=category_id).exists()

    async def create_medication(self, values: dict[str, Any]):
        row = await Medication.create(**values)
        if row.stock_quantity:
            await InventoryMovement.create(
                medication=row,
                movement_type=InventoryMovementType.PURCHASE,
                quantity_delta=row.stock_quantity,
                reference_key=f"opening-stock:{row.id}",
                note="Opening stock",
            )
        result = await self.medication(row.id)
        assert result is not None
        return result

    async def medication(self, medication_id: int, *, lock: bool = False):
        query = Medication.filter(id=medication_id).select_related("category")
        if lock:
            return await query.select_for_update(of=(Medication._meta.db_table,)).first()
        return await query.first()

    async def list_medications(self, search, category_id, low_stock, active, limit, offset):
        query = Medication.all().select_related("category")
        if search:
            query = query.filter(Q(name__icontains=search) | Q(code__icontains=search))
        if category_id is not None:
            query = query.filter(category_id=category_id)
        if low_stock:
            query = query.filter(stock_quantity__lte=F("low_stock_threshold"))
        if active is not None:
            query = query.filter(active=active)
        total = await query.count()
        return await query.order_by("name").offset(offset).limit(limit), total

    async def save(self, row: Medication):
        await row.save()

    async def record_price(self, medication: Medication, old_price, new_price, actor_id: int):
        await MedicationPriceHistory.create(
            medication=medication, old_price=old_price, new_price=new_price, changed_by_id=actor_id
        )

    async def price_history(self, medication_id: int):
        return await MedicationPriceHistory.filter(medication_id=medication_id).order_by(
            "-created_at"
        )

    async def movements(self, medication_id: int):
        return await InventoryMovement.filter(medication_id=medication_id).order_by("-created_at")

    async def movement(self, medication_id, actor_id, quantity_delta, note, movement_type):
        return await InventoryMovement.create(
            medication_id=medication_id,
            actor_id=actor_id,
            quantity_delta=quantity_delta,
            note=note,
            movement_type=movement_type,
        )

    async def movement_by_reference(self, reference_key: str):
        return await InventoryMovement.get_or_none(reference_key=reference_key)

    async def dispense_movement(
        self, medication_id: int, actor_id: int, quantity: int, reference_key: str
    ):
        return await InventoryMovement.create(
            medication_id=medication_id,
            actor_id=actor_id,
            movement_type=InventoryMovementType.DISPENSE,
            quantity_delta=-quantity,
            reference_key=reference_key,
            note="Dispensed from invoice",
        )
