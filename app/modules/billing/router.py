"""Invoice, payment, refund, and dispensing endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.core.error_handlers import problem_documentation
from app.modules.admin.dependencies import AdminServiceDependency
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.auth.models import Role, UserRecord
from app.modules.billing.dependencies import BillingServiceDependency
from app.modules.billing.models import Invoice, PaymentStatus
from app.modules.billing.schemas import (
    InvoiceCancel,
    InvoiceCreate,
    InvoiceDefaults,
    InvoiceItemResponse,
    InvoiceResponse,
    PaymentResponse,
    PaymentWrite,
    RefundWrite,
)
from app.modules.documents.render import invoice_pdf

router = APIRouter(prefix="/billing")
InvoiceID = Annotated[int, Path(ge=1)]
Staff = Annotated[
    UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR, Role.RECEPTIONIST))
]
Manager = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]
Administrator = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN))]


def invoice_response(row: Invoice) -> InvoiceResponse:
    paid = sum(
        (
            payment.amount if payment.kind.value == "PAYMENT" else -payment.amount
            for payment in row.payments
        ),
        start=0,
    )
    paid = max(paid, 0)
    return InvoiceResponse(
        id=row.id,
        invoice_number=row.invoice_number,
        patient_id=row.patient_id,
        patient_name=f"{row.patient.first_name} {row.patient.last_name}",
        examination_id=row.examination_id,
        prescription_id=row.prescription_id,
        consultation_fee=int(row.consultation_fee),
        medication_subtotal=int(row.medication_subtotal),
        discount=int(row.discount),
        total=int(row.total),
        paid=int(paid),
        balance=int(max(row.total - paid, 0)),
        status=row.status,
        dispensed_at=row.dispensed_at,
        created_at=row.created_at,
        items=[
            InvoiceItemResponse(
                id=item.id,
                medication_id=item.medication_id,
                medication_name=item.medication_name,
                quantity=item.quantity,
                unit_price=int(item.unit_price),
                line_total=int(item.line_total),
                instructions=item.instructions,
            )
            for item in row.items
        ],
        payments=[
            PaymentResponse(
                id=payment.id,
                amount=int(payment.amount),
                method=payment.method,
                kind=payment.kind.value,
                reference=payment.reference,
                created_at=payment.created_at,
            )
            for payment in row.payments
        ],
    )


@router.get("/invoice-defaults", tags=["Admin Billing"])
async def invoice_defaults(service: AdminServiceDependency, _: Staff) -> InvoiceDefaults:
    settings = await service.settings_record()
    return InvoiceDefaults(consultation_fee=int(settings.consultation_fee))


@router.post(
    "/invoices",
    tags=["Admin Billing"],
    response_model=InvoiceResponse,
    status_code=201,
    responses=problem_documentation(404, 409),
)
async def create_invoice(
    payload: InvoiceCreate,
    service: BillingServiceDependency,
    actor: Staff,
    admin_service: AdminServiceDependency,
) -> InvoiceResponse:
    fee = payload.consultation_fee
    if fee is None:
        fee = int((await admin_service.settings_record()).consultation_fee)
    row = await service.create_invoice(actor, payload.prescription_id, fee, payload.discount)
    return invoice_response(row)


@router.get(
    "/invoices", tags=["Admin Billing", "User Billing"], response_model=list[InvoiceResponse]
)
async def list_invoices(
    service: BillingServiceDependency,
    actor: CurrentUser,
    invoice_status: Annotated[PaymentStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> list[InvoiceResponse]:
    rows, _ = await service.list_invoices(actor, invoice_status, limit, offset)
    return [invoice_response(row) for row in rows]


@router.get(
    "/invoices/{invoice_id}", tags=["Admin Billing", "User Billing"], response_model=InvoiceResponse
)
async def get_invoice(
    invoice_id: InvoiceID, service: BillingServiceDependency, actor: CurrentUser
) -> InvoiceResponse:
    return invoice_response(await service.get_invoice(invoice_id, actor))


@router.post(
    "/invoices/{invoice_id}/payments", tags=["Admin Billing"], response_model=InvoiceResponse
)
async def add_payment(
    invoice_id: InvoiceID,
    payload: PaymentWrite,
    service: BillingServiceDependency,
    actor: Staff,
) -> InvoiceResponse:
    return invoice_response(await service.add_payment(invoice_id, actor, payload.model_dump()))


@router.post(
    "/invoices/{invoice_id}/refund", tags=["Admin Billing"], response_model=InvoiceResponse
)
async def refund(
    invoice_id: InvoiceID,
    payload: RefundWrite,
    service: BillingServiceDependency,
    actor: Administrator,
) -> InvoiceResponse:
    return invoice_response(
        await service.refund(
            invoice_id, actor, payload.amount, payload.reason, payload.idempotency_key
        )
    )


@router.post(
    "/invoices/{invoice_id}/dispense", tags=["Admin Billing"], response_model=InvoiceResponse
)
async def dispense(
    invoice_id: InvoiceID, service: BillingServiceDependency, actor: Staff
) -> InvoiceResponse:
    return invoice_response(await service.dispense(invoice_id, actor))


@router.post(
    "/invoices/{invoice_id}/cancel", tags=["Admin Billing"], response_model=InvoiceResponse
)
async def cancel_invoice(
    invoice_id: InvoiceID,
    payload: InvoiceCancel,
    service: BillingServiceDependency,
    actor: Manager,
) -> InvoiceResponse:
    return invoice_response(await service.cancel(invoice_id, actor, payload.reason))


@router.get("/invoices/{invoice_id}/pdf", tags=["Admin Billing", "User Billing"])
async def download_invoice_pdf(
    invoice_id: InvoiceID,
    service: BillingServiceDependency,
    admin_service: AdminServiceDependency,
    actor: CurrentUser,
) -> Response:
    row = await service.get_invoice(invoice_id, actor)
    clinic = await admin_service.settings_record()
    data = invoice_pdf(
        clinic_name=clinic.clinic_name,
        clinic_phone=clinic.phone,
        clinic_address=clinic.address,
        paper_size=clinic.document_paper_size,
        patient_name=f"{row.patient.first_name} {row.patient.last_name}",
        record_number=row.patient.record_number,
        invoice_number=row.invoice_number,
        issued_on=row.created_at.date(),
        items=[
            {
                "medication_name": item.medication_name,
                "quantity": item.quantity,
                "unit_price": int(item.unit_price),
                "line_total": int(item.line_total),
                "instructions": item.instructions,
            }
            for item in row.items
        ],
        consultation_fee=int(row.consultation_fee),
        medication_subtotal=int(row.medication_subtotal),
        discount=int(row.discount),
        total=int(row.total),
        paid=int(
            sum(
                (
                    payment.amount if payment.kind.value == "PAYMENT" else -payment.amount
                    for payment in row.payments
                ),
                start=0,
            )
        ),
        status=row.status.value,
    )
    return Response(
        data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{row.invoice_number}.pdf"'},
    )
