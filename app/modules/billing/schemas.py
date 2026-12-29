"""Invoice and payment request/response contracts in integer Toman."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.modules.billing.models import PaymentMethod, PaymentStatus


class InvoiceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prescription_id: int = Field(gt=0)
    consultation_fee: int | None = Field(default=None, ge=0, le=9_000_000_000_000)
    discount: int = Field(default_factory=int, ge=0, le=9_000_000_000_000)


class InvoiceDefaults(BaseModel):
    consultation_fee: int


class PaymentWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: int = Field(ge=0, le=9_000_000_000_000)
    discount: int | None = Field(default=None, ge=0, le=9_000_000_000_000)
    method: PaymentMethod
    reference: str | None = Field(default=None, max_length=120)
    idempotency_key: str = Field(min_length=8, max_length=120)


class InvoiceItemResponse(BaseModel):
    id: int
    medication_id: int
    medication_name: str
    quantity: int
    unit_price: int
    line_total: int
    instructions: str | None


class PaymentResponse(BaseModel):
    id: int
    amount: int
    method: PaymentMethod
    kind: str
    reference: str | None
    created_at: datetime


class InvoiceResponse(BaseModel):
    patient_name: str
    id: int
    invoice_number: str
    patient_id: int | None
    examination_id: int | None
    prescription_id: int | None
    consultation_fee: int
    medication_subtotal: int
    discount: int
    total: int
    paid: int
    balance: int
    status: PaymentStatus
    dispensed_at: datetime | None
    created_at: datetime
    items: list[InvoiceItemResponse]
    payments: list[PaymentResponse]


class InvoiceCancel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=500)


class RefundWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    amount: int = Field(gt=0, le=9_000_000_000_000)
    reason: str = Field(min_length=1, max_length=500)
    idempotency_key: str = Field(min_length=8, max_length=120)
