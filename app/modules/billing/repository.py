"""Database operations for immutable invoice snapshots and payments."""

from typing import Any

from app.modules.billing.models import Invoice, InvoiceEvent, InvoiceItem, Payment
from app.modules.clinical.models import Prescription


class BillingRepository:
    async def prescription(self, prescription_id: int, *, lock: bool = False):
        query = (
            Prescription.filter(id=prescription_id)
            .select_related("patient", "examination", "doctor")
            .prefetch_related("items")
        )
        if lock:
            return await query.select_for_update(of=(Prescription._meta.db_table,)).first()
        return await query.first()

    async def invoice_for_prescription(self, prescription_id: int):
        return await Invoice.get_or_none(prescription_id=prescription_id)

    async def create_invoice(self, values: dict[str, Any]):
        return await Invoice.create(**values)

    async def create_item(self, values: dict[str, Any]):
        return await InvoiceItem.create(**values)

    async def invoice(self, invoice_id: int, *, lock: bool = False):
        query = (
            Invoice.filter(id=invoice_id)
            .select_related("patient", "examination", "prescription")
            .prefetch_related("items", "payments")
        )
        if lock:
            return await query.select_for_update(of=(Invoice._meta.db_table,)).first()
        return await query.first()

    async def list_invoices(
        self, patient_id: int | None, doctor_id: int | None, status, limit: int, offset: int
    ):
        query = Invoice.all().select_related("patient").prefetch_related("items", "payments")
        if patient_id is not None:
            query = query.filter(patient_id=patient_id)
        if doctor_id is not None:
            query = query.filter(examination__doctor_id=doctor_id)
        if status is not None:
            query = query.filter(status=status)
        count = await query.count()
        return await query.order_by("-created_at").offset(offset).limit(limit), count

    async def add_payment(self, values: dict[str, Any]):
        return await Payment.create(**values)

    async def existing_payment(self, key: str):
        return await Payment.get_or_none(idempotency_key=key)

    async def event(self, invoice_id: int, actor_id: int, event: str, reason: str | None):
        await InvoiceEvent.create(
            invoice_id=invoice_id, actor_id=actor_id, event=event, reason=reason
        )
