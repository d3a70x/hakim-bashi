"""Invoice generation, payment recording, and idempotent inventory dispensing."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime
from decimal import Decimal
from secrets import token_hex
from typing import Any

from app.core.exceptions import AuthorizationError, BusinessRuleError, ConflictError, NotFoundError
from app.modules.auth.models import Role, UserRecord
from app.modules.billing.models import Invoice, PaymentKind, PaymentStatus
from app.modules.billing.money import invoice_total, payment_status
from app.modules.billing.ports import InventoryDispensing
from app.modules.billing.repository import BillingRepository
from app.modules.clinical.models import PrescriptionStatus
from app.modules.patients.models import MedicalRecord


class BillingService:
    def __init__(
        self,
        repository: BillingRepository,
        dispensing: InventoryDispensing,
        transaction: Callable[[], AbstractAsyncContextManager[object]],
    ) -> None:
        self.repository = repository
        self.dispensing = dispensing
        self.transaction = transaction

    async def create_invoice(
        self, actor: UserRecord, prescription_id: int, consultation_fee: int, discount: int
    ):
        async with self.transaction():
            prescription = await self.repository.prescription(prescription_id, lock=True)
            if prescription is None or prescription.status != PrescriptionStatus.FINALIZED:
                raise NotFoundError("Finalized prescription not found.")
            if actor.role == Role.DOCTOR and prescription.examination.doctor_id != actor.id:
                raise AuthorizationError("You do not have access to this invoice.")
            if await self.repository.invoice_for_prescription(prescription_id):
                raise ConflictError("An invoice already exists for this prescription.")
            subtotal = sum(
                (item.unit_price * item.quantity for item in prescription.items), Decimal(0)
            )
            total = invoice_total(Decimal(consultation_fee), subtotal, Decimal(discount))
            invoice = await self.repository.create_invoice(
                {
                    "invoice_number": f"IN-{datetime.now(UTC):%y%m}-{token_hex(4).upper()}",
                    "patient_id": prescription.patient_id,
                    "patient_name": f"{prescription.patient.first_name} {prescription.patient.last_name}",
                    "patient_record_number": prescription.patient.record_number,
                    "doctor_id": prescription.examination.doctor_id,
                    "examination_id": prescription.examination_id,
                    "prescription_id": prescription.id,
                    "consultation_fee": Decimal(consultation_fee),
                    "medication_subtotal": subtotal,
                    "discount": Decimal(discount),
                    "total": total,
                    "created_by_id": actor.id,
                }
            )
            for item in prescription.items:
                await self.repository.create_item(
                    {
                        "invoice_id": invoice.id,
                        "medication_id": item.medication_id,
                        "medication_name": item.medication_name,
                        "quantity": item.quantity,
                        "unit_price": item.unit_price,
                        "line_total": item.unit_price * item.quantity,
                        "instructions": item.instructions,
                    }
                )
        return await self.get_invoice(invoice.id, actor)

    async def add_payment(self, invoice_id: int, actor: UserRecord, values: dict[str, Any]):
        async with self.transaction():
            invoice = await self.repository.invoice(invoice_id, lock=True)
            if invoice is None:
                raise NotFoundError("Invoice not found.")
            self._check_doctor(invoice, actor)
            if invoice.status in {PaymentStatus.CANCELLED, PaymentStatus.REFUNDED}:
                raise ConflictError("This invoice cannot accept a payment.")
            existing = await self.repository.existing_payment(str(values["idempotency_key"]))
            if existing:
                if existing.invoice_id != invoice.id or existing.kind != PaymentKind.PAYMENT:
                    raise ConflictError("This payment idempotency key was already used.")
                return await self.get_invoice(invoice_id, actor)
            paid = await self._paid(invoice_id)
            discount = values.pop("discount", None)
            if discount is not None and Decimal(discount) != invoice.discount:
                if invoice.payments:
                    raise ConflictError("Discount cannot change after a payment is recorded.")
                invoice.total = invoice_total(
                    invoice.consultation_fee, invoice.medication_subtotal, Decimal(discount)
                )
                invoice.discount = Decimal(discount)
                await invoice.save(update_fields=("discount", "total"))
                await self.repository.event(invoice.id, actor.id, "DISCOUNT_UPDATED", str(discount))
            amount = Decimal(int(values["amount"]))
            if amount == 0 and invoice.total != 0:
                raise BusinessRuleError(
                    "Payment must be positive unless the invoice total is zero."
                )
            if paid + amount > invoice.total:
                raise BusinessRuleError("Payment cannot exceed the remaining invoice balance.")
            values.update({"invoice_id": invoice.id, "recorded_by_id": actor.id})
            await self.repository.add_payment(values)
            invoice.status = (
                PaymentStatus.PAID
                if invoice.total == 0
                else PaymentStatus(payment_status(invoice.total, paid + amount))
            )
            await invoice.save(update_fields=("status",))
            await self.repository.event(invoice.id, actor.id, "PAYMENT_RECORDED", None)
        return await self.get_invoice(invoice_id, actor)

    async def refund(
        self, invoice_id: int, actor: UserRecord, amount: int, reason: str, idempotency_key: str
    ):
        async with self.transaction():
            invoice = await self.repository.invoice(invoice_id, lock=True)
            if invoice is None:
                raise NotFoundError("Invoice not found.")
            self._check_doctor(invoice, actor)
            if invoice.dispensed_at is not None:
                raise ConflictError("A dispensed invoice cannot be refunded from this endpoint.")
            existing = await self.repository.existing_payment(idempotency_key)
            if existing is not None:
                if existing.invoice_id != invoice.id or existing.kind != PaymentKind.REFUND:
                    raise ConflictError("This payment idempotency key was already used.")
                return await self.get_invoice(invoice_id, actor)
            paid = await self._paid(invoice_id)
            if amount <= 0 or Decimal(amount) > paid:
                raise BusinessRuleError(
                    "Refund must be positive and no greater than the paid amount."
                )
            await self.repository.add_payment(
                {
                    "invoice_id": invoice.id,
                    "amount": Decimal(amount),
                    "method": "CASH",
                    "kind": PaymentKind.REFUND,
                    "reference": reason,
                    "recorded_by_id": actor.id,
                    "idempotency_key": idempotency_key,
                }
            )
            invoice.status = PaymentStatus(
                payment_status(
                    invoice.total, paid - Decimal(amount), refunded=paid == Decimal(amount)
                )
            )
            await invoice.save(update_fields=("status",))
            await self.repository.event(invoice.id, actor.id, "REFUNDED", reason)
        return await self.get_invoice(invoice_id, actor)

    async def dispense(self, invoice_id: int, actor: UserRecord):
        async with self.transaction():
            invoice = await self.repository.invoice(invoice_id, lock=True)
            if invoice is None:
                raise NotFoundError("Invoice not found.")
            self._check_doctor(invoice, actor)
            if invoice.status == PaymentStatus.CANCELLED:
                raise ConflictError("Cancelled invoices cannot be dispensed.")
            if invoice.dispensed_at is not None:
                return await self.get_invoice(invoice_id, actor)
            if await self._paid(invoice_id) < invoice.total:
                raise ConflictError("The invoice must be fully paid before dispensing.")
            grouped: dict[int, int] = {}
            for item in invoice.items:
                grouped[item.medication_id] = grouped.get(item.medication_id, 0) + item.quantity
            await self.dispensing.deduct_for_invoice(
                invoice.id,
                [(medication_id, quantity) for medication_id, quantity in grouped.items()],
                actor,
            )
            invoice.dispensed_at = datetime.now(UTC)
            await invoice.save(update_fields=("dispensed_at",))
            await self.repository.event(invoice.id, actor.id, "DISPENSED", None)
        return await self.get_invoice(invoice_id, actor)

    async def get_invoice(self, invoice_id: int, actor: UserRecord):
        invoice = await self.repository.invoice(invoice_id)
        if invoice is None:
            raise NotFoundError("Invoice not found.")
        if actor.role == Role.PATIENT:
            record = await MedicalRecord.get_or_none(account_id=actor.id)
            if record is None or record.id != invoice.patient_id:
                raise AuthorizationError("You do not have access to this invoice.")
        self._check_doctor(invoice, actor)
        return invoice

    @staticmethod
    def _check_doctor(invoice: Invoice, actor: UserRecord) -> None:
        if actor.role == Role.DOCTOR and invoice.doctor_id != actor.id:
            raise AuthorizationError("You do not have access to this invoice.")

    async def list_invoices(self, actor: UserRecord, status, limit: int, offset: int):
        patient_id = None
        if actor.role == Role.PATIENT:
            record = await MedicalRecord.get_or_none(account_id=actor.id)
            patient_id = record.id if record else -1
        doctor_id = actor.id if actor.role == Role.DOCTOR else None
        return await self.repository.list_invoices(patient_id, doctor_id, status, limit, offset)

    async def cancel(self, invoice_id: int, actor: UserRecord, reason: str):
        async with self.transaction():
            invoice = await self.repository.invoice(invoice_id, lock=True)
            if invoice is None:
                raise NotFoundError("Invoice not found.")
            self._check_doctor(invoice, actor)
            if invoice.status != PaymentStatus.UNPAID or invoice.dispensed_at:
                raise ConflictError("Only unpaid, undispensed invoices can be cancelled.")
            invoice.status = PaymentStatus.CANCELLED
            invoice.cancelled_at = datetime.now(UTC)
            await invoice.save(update_fields=("status", "cancelled_at"))
            await self.repository.event(invoice.id, actor.id, "CANCELLED", reason)
        return await self.get_invoice(invoice_id, actor)

    async def _paid(self, invoice_id: int) -> Decimal:
        invoice = await self.repository.invoice(invoice_id)
        assert invoice is not None
        payments = invoice.payments
        return sum(
            (row.amount if row.kind == PaymentKind.PAYMENT else -row.amount for row in payments),
            Decimal(0),
        )
