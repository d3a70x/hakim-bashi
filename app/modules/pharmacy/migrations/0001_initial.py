from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.indexes import Index
from tortoise.migrations import operations as ops

from app.modules.pharmacy.models import InventoryMovementType


class Migration(migrations.Migration):
    initial = True
    dependencies = [("users", "0001_initial")]

    operations = [
        ops.CreateModel(
            name="MedicationCategory",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("name", fields.CharField(unique=True, max_length=100)),
                ("active", fields.BooleanField(default=True)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "medication_categories", "app": "pharmacy", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="Medication",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("code", fields.CharField(unique=True, max_length=40)),
                ("name", fields.CharField(db_index=True, max_length=200)),
                (
                    "category",
                    fields.ForeignKeyField(
                        "pharmacy.MedicationCategory",
                        source_field="category_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="medications",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("pharmaceutical_form", fields.CharField(max_length=100)),
                ("unit", fields.CharField(max_length=50)),
                ("sale_price", fields.DecimalField(max_digits=14, decimal_places=0)),
                ("stock_quantity", fields.IntField(default=0)),
                ("low_stock_threshold", fields.IntField(default=0)),
                ("description", fields.TextField(null=True, unique=False)),
                ("active", fields.BooleanField(default=True)),
                ("default_dosage", fields.CharField(max_length=200)),
                ("default_frequency", fields.CharField(max_length=200)),
                ("default_timing", fields.CharField(null=True, max_length=200)),
                ("default_duration_days", fields.IntField(null=True)),
                ("default_method", fields.CharField(null=True, max_length=200)),
                ("default_instructions", fields.TextField(null=True, unique=False)),
                ("additional_instructions", fields.TextField(null=True, unique=False)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={
                "table": "medications",
                "app": "pharmacy",
                "indexes": [
                    Index(fields=["category_id", "active"]),
                    Index(fields=["stock_quantity", "low_stock_threshold"]),
                ],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="InventoryMovement",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "medication",
                    fields.ForeignKeyField(
                        "pharmacy.Medication",
                        source_field="medication_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="movements",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "actor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="actor_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="inventory_movements",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "movement_type",
                    fields.CharEnumField(
                        description="PURCHASE: PURCHASE\nADJUSTMENT: ADJUSTMENT\nDISPENSE: DISPENSE\nRETURN: RETURN",
                        enum_type=InventoryMovementType,
                        max_length=20,
                    ),
                ),
                ("quantity_delta", fields.IntField()),
                ("reference_key", fields.CharField(null=True, unique=True, max_length=120)),
                ("note", fields.CharField(null=True, max_length=500)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={
                "table": "inventory_movements",
                "app": "pharmacy",
                "indexes": [Index(fields=["medication_id", "created_at"])],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="MedicationPriceHistory",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "medication",
                    fields.ForeignKeyField(
                        "pharmacy.Medication",
                        source_field="medication_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="price_history",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("old_price", fields.DecimalField(max_digits=14, decimal_places=0)),
                ("new_price", fields.DecimalField(max_digits=14, decimal_places=0)),
                (
                    "changed_by",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="changed_by_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="price_changes",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "medication_price_history", "app": "pharmacy", "pk_attr": "id"},
            bases=["Model"],
        ),
    ]
