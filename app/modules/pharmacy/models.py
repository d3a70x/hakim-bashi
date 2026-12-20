"""Medication catalog, immutable price history, and stock ledger."""

from enum import StrEnum
from typing import TYPE_CHECKING

from tortoise import fields
from tortoise.indexes import Index
from tortoise.models import Model


class InventoryMovementType(StrEnum):
    PURCHASE = "PURCHASE"
    ADJUSTMENT = "ADJUSTMENT"
    DISPENSE = "DISPENSE"
    RETURN = "RETURN"


class MedicationCategory(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=100, unique=True)
    active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "medication_categories"


class Medication(Model):
    if TYPE_CHECKING:
        category_id: int

    id = fields.IntField(primary_key=True)
    code = fields.CharField(max_length=40, unique=True)
    name = fields.CharField(max_length=200, db_index=True)
    category = fields.ForeignKeyField("pharmacy.MedicationCategory", related_name="medications")
    pharmaceutical_form = fields.CharField(max_length=100)
    unit = fields.CharField(max_length=50)
    sale_price = fields.DecimalField(max_digits=14, decimal_places=0)
    stock_quantity = fields.IntField(default=0)
    low_stock_threshold = fields.IntField(default=0)
    description = fields.TextField(null=True)
    active = fields.BooleanField(default=True)
    default_dosage = fields.CharField(max_length=200)
    default_frequency = fields.CharField(max_length=200)
    default_timing = fields.CharField(max_length=200, null=True)
    default_duration_days = fields.IntField(null=True)
    default_method = fields.CharField(max_length=200, null=True)
    default_instructions = fields.TextField(null=True)
    additional_instructions = fields.TextField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "medications"
        indexes = (
            Index(fields=["category_id", "active"]),
            Index(fields=["stock_quantity", "low_stock_threshold"]),
        )


class MedicationPriceHistory(Model):
    if TYPE_CHECKING:
        medication_id: int
        changed_by_id: int

    id = fields.IntField(primary_key=True)
    medication = fields.ForeignKeyField("pharmacy.Medication", related_name="price_history")
    old_price = fields.DecimalField(max_digits=14, decimal_places=0)
    new_price = fields.DecimalField(max_digits=14, decimal_places=0)
    changed_by = fields.ForeignKeyField("users.UserRecord", related_name="price_changes")
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "medication_price_history"


class InventoryMovement(Model):
    if TYPE_CHECKING:
        medication_id: int
        actor_id: int | None

    id = fields.IntField(primary_key=True)
    medication = fields.ForeignKeyField("pharmacy.Medication", related_name="movements")
    actor = fields.ForeignKeyField(
        "users.UserRecord", related_name="inventory_movements", null=True
    )
    movement_type = fields.CharEnumField(InventoryMovementType, max_length=20)
    quantity_delta = fields.IntField()
    reference_key = fields.CharField(max_length=120, unique=True, null=True)
    note = fields.CharField(max_length=500, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "inventory_movements"
        indexes = (Index(fields=["medication_id", "created_at"]),)


__models__ = (MedicationCategory, Medication, MedicationPriceHistory, InventoryMovement)
