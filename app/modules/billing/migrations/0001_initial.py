from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.migrations import operations as ops

from app.modules.billing.models import PaymentKind, PaymentMethod, PaymentStatus


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("users", "0001_initial"),
        ("patients", "0001_initial"),
        ("clinical", "0001_initial"),
        ("pharmacy", "0001_initial"),
    ]

    operations = [
        ops.CreateModel(
            name="Invoice",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("invoice_number", fields.CharField(unique=True, max_length=24)),
                (
                    "patient",
                    fields.ForeignKeyField(
                        "patients.MedicalRecord",
                        source_field="patient_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="invoices",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "examination",
                    fields.ForeignKeyField(
                        "clinical.Examination",
                        source_field="examination_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="invoices",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "prescription",
                    fields.OneToOneField(
                        "clinical.Prescription",
                        source_field="prescription_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="invoice",
                        on_delete=OnDelete.RESTRICT,
                    ),
                ),
                (
                    "consultation_fee",
                    fields.DecimalField(default=0, max_digits=14, decimal_places=0),
                ),
                (
                    "medication_subtotal",
                    fields.DecimalField(default=0, max_digits=14, decimal_places=0),
                ),
                ("discount", fields.DecimalField(default=0, max_digits=14, decimal_places=0)),
                ("total", fields.DecimalField(max_digits=14, decimal_places=0)),
                (
                    "status",
                    fields.CharEnumField(
                        default=PaymentStatus.UNPAID,
                        description="UNPAID: UNPAID\nPARTIALLY_PAID: PARTIALLY_PAID\nPAID: PAID\nREFUNDED: REFUNDED\nCANCELLED: CANCELLED",
                        enum_type=PaymentStatus,
                        max_length=20,
                    ),
                ),
                (
                    "dispensed_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                (
                    "cancelled_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                (
                    "created_by",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="created_by_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="invoices_created",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "invoices", "app": "billing", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="InvoiceEvent",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "invoice",
                    fields.ForeignKeyField(
                        "billing.Invoice",
                        source_field="invoice_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="events",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "actor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="actor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="invoice_events",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("event", fields.CharField(max_length=40)),
                ("reason", fields.CharField(null=True, max_length=500)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "invoice_events", "app": "billing", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="InvoiceItem",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "invoice",
                    fields.ForeignKeyField(
                        "billing.Invoice",
                        source_field="invoice_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="items",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "medication",
                    fields.ForeignKeyField(
                        "pharmacy.Medication",
                        source_field="medication_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="invoice_items",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("medication_name", fields.CharField(max_length=200)),
                ("quantity", fields.IntField()),
                ("unit_price", fields.DecimalField(max_digits=14, decimal_places=0)),
                ("line_total", fields.DecimalField(max_digits=14, decimal_places=0)),
                ("instructions", fields.TextField(null=True, unique=False)),
            ],
            options={"table": "invoice_items", "app": "billing", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="Payment",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "invoice",
                    fields.ForeignKeyField(
                        "billing.Invoice",
                        source_field="invoice_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="payments",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("amount", fields.DecimalField(max_digits=14, decimal_places=0)),
                (
                    "method",
                    fields.CharEnumField(
                        description="CASH: CASH\nPOS: POS\nBANK_TRANSFER: BANK_TRANSFER",
                        enum_type=PaymentMethod,
                        max_length=20,
                    ),
                ),
                (
                    "kind",
                    fields.CharEnumField(
                        default=PaymentKind.PAYMENT,
                        description="PAYMENT: PAYMENT\nREFUND: REFUND",
                        enum_type=PaymentKind,
                        max_length=10,
                    ),
                ),
                ("reference", fields.CharField(null=True, max_length=120)),
                ("idempotency_key", fields.CharField(null=True, unique=True, max_length=120)),
                (
                    "recorded_by",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="recorded_by_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="payments_recorded",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "payments", "app": "billing", "pk_attr": "id"},
            bases=["Model"],
        ),
    ]
