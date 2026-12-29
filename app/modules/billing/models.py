"""Invoices and append-only payment history."""

from enum import StrEnum
from typing import TYPE_CHECKING, Any

from tortoise import fields
from tortoise.models import Model


class PaymentMethod(StrEnum):
    CASH = "CASH"
    POS = "POS"
    BANK_TRANSFER = "BANK_TRANSFER"


class PaymentStatus(StrEnum):
    UNPAID = "UNPAID"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    REFUNDED = "REFUNDED"
    CANCELLED = "CANCELLED"


class PaymentKind(StrEnum):
    PAYMENT = "PAYMENT"
    REFUND = "REFUND"


class Invoice(Model):
    if TYPE_CHECKING:
        patient_id: int | None
        examination_id: int | None
        prescription_id: int | None
        created_by_id: int
        items: Any
        payments: Any

    id = fields.IntField(primary_key=True)
    invoice_number = fields.CharField(max_length=24, unique=True)
    patient = fields.ForeignKeyField(
        "patients.MedicalRecord", related_name="invoices", null=True, on_delete=fields.SET_NULL
    )
    examination = fields.ForeignKeyField(
        "clinical.Examination", related_name="invoices", null=True, on_delete=fields.SET_NULL
    )
    prescription = fields.OneToOneField(
        "clinical.Prescription", related_name="invoice", null=True, on_delete=fields.SET_NULL
    )
    patient_name = fields.CharField(max_length=201, default="")
    patient_record_number = fields.CharField(max_length=24, default="")
    doctor_id = fields.IntField(null=True)
    consultation_fee = fields.DecimalField(max_digits=14, decimal_places=0, default=0)
    medication_subtotal = fields.DecimalField(max_digits=14, decimal_places=0, default=0)
    discount = fields.DecimalField(max_digits=14, decimal_places=0, default=0)
    total = fields.DecimalField(max_digits=14, decimal_places=0)
    status = fields.CharEnumField(PaymentStatus, max_length=20, default=PaymentStatus.UNPAID)
    dispensed_at = fields.DatetimeField(null=True)
    cancelled_at = fields.DatetimeField(null=True)
    created_by = fields.ForeignKeyField("users.UserRecord", related_name="invoices_created")
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "invoices"


class InvoiceItem(Model):
    if TYPE_CHECKING:
        invoice_id: int
        medication_id: int

    id = fields.IntField(primary_key=True)
    invoice = fields.ForeignKeyField("billing.Invoice", related_name="items")
    medication = fields.ForeignKeyField("pharmacy.Medication", related_name="invoice_items")
    medication_name = fields.CharField(max_length=200)
    quantity = fields.IntField()
    unit_price = fields.DecimalField(max_digits=14, decimal_places=0)
    line_total = fields.DecimalField(max_digits=14, decimal_places=0)
    instructions = fields.TextField(null=True)

    class Meta(Model.Meta):
        table = "invoice_items"


class Payment(Model):
    if TYPE_CHECKING:
        invoice_id: int
        recorded_by_id: int

    id = fields.IntField(primary_key=True)
    invoice = fields.ForeignKeyField("billing.Invoice", related_name="payments")
    amount = fields.DecimalField(max_digits=14, decimal_places=0)
    method = fields.CharEnumField(PaymentMethod, max_length=20)
    kind = fields.CharEnumField(PaymentKind, max_length=10, default=PaymentKind.PAYMENT)
    reference = fields.CharField(max_length=120, null=True)
    idempotency_key = fields.CharField(max_length=120, unique=True, null=True)
    recorded_by = fields.ForeignKeyField("users.UserRecord", related_name="payments_recorded")
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "payments"


class InvoiceEvent(Model):
    if TYPE_CHECKING:
        invoice_id: int
        actor_id: int

    id = fields.IntField(primary_key=True)
    invoice = fields.ForeignKeyField("billing.Invoice", related_name="events")
    actor = fields.ForeignKeyField("users.UserRecord", related_name="invoice_events")
    event = fields.CharField(max_length=40)
    reason = fields.CharField(max_length=500, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "invoice_events"


__models__ = (Invoice, InvoiceItem, Payment, InvoiceEvent)
