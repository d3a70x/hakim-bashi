"""Medication catalog and inventory API contracts; all prices are whole Toman."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MedicationCategoryWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=100)
    active: bool = True


class MedicationCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    active: bool


class MedicationWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=200)
    category_id: int = Field(gt=0)
    pharmaceutical_form: str = Field(min_length=1, max_length=100)
    unit: str = Field(min_length=1, max_length=50)
    sale_price: int = Field(ge=0, le=9_000_000_000_000)
    stock_quantity: int = Field(default=0, ge=0)
    low_stock_threshold: int = Field(default=0, ge=0)
    description: str | None = None
    default_dosage: str = Field(min_length=1, max_length=200)
    default_frequency: str = Field(min_length=1, max_length=200)
    default_timing: str | None = Field(default=None, max_length=200)
    default_duration_days: int | None = Field(default=None, ge=1, le=3650)
    default_method: str | None = Field(default=None, max_length=200)
    default_instructions: str | None = None
    additional_instructions: str | None = None


class MedicationResponse(BaseModel):
    id: int
    code: str
    name: str
    category_id: int
    category_name: str
    pharmaceutical_form: str
    unit: str
    sale_price: int
    stock_quantity: int
    low_stock_threshold: int
    description: str | None
    active: bool
    default_dosage: str
    default_frequency: str
    default_timing: str | None
    default_duration_days: int | None
    default_method: str | None
    default_instructions: str | None
    additional_instructions: str | None
    created_at: datetime
    updated_at: datetime


class MedicationPage(BaseModel):
    items: list[MedicationResponse]
    total: int
    limit: int
    offset: int


class PriceChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    sale_price: int = Field(ge=0, le=9_000_000_000_000)


class BulkPriceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    medication_id: int = Field(gt=0)
    sale_price: int = Field(ge=0, le=9_000_000_000_000)


class BulkPriceChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[BulkPriceItem] = Field(min_length=1, max_length=500)

    @field_validator("items")
    @classmethod
    def medication_ids_are_unique(cls, value: list[BulkPriceItem]) -> list[BulkPriceItem]:
        ids = [item.medication_id for item in value]
        if len(set(ids)) != len(ids):
            raise ValueError("Medication IDs must be unique")
        return value


class InventoryAdjustment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quantity_delta: int = Field(ge=-100000, le=100000)
    note: str = Field(min_length=1, max_length=500)

    @field_validator("quantity_delta")
    @classmethod
    def reject_zero_adjustment(cls, value: int) -> int:
        if value == 0:
            raise ValueError("quantity_delta must not be zero")
        return value


class InventoryMovementResponse(BaseModel):
    id: int
    medication_id: int
    movement_type: str
    quantity_delta: int
    note: str | None
    created_at: datetime


class PriceHistoryResponse(BaseModel):
    id: int
    old_price: int
    new_price: int
    changed_by_id: int
    created_at: datetime
