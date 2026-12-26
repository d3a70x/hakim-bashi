"""Clinical examination, temperament, problem, and prescription API contracts."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.calendars import parse_api_date
from app.modules.clinical.models import (
    ExaminationStatus,
    Temperament,
)

ClinicalOptionKind = Literal["HISTORY", "SYMPTOM", "GROUP"]


class ClinicalOptionWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    active: bool = True


class ClinicalOptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    kind: ClinicalOptionKind
    name: str
    active: bool


class ProblemWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category_id: int = Field(gt=0)
    title: str = Field(min_length=1, max_length=200)
    anatomical_location: str | None = Field(default=None, max_length=200)
    spinal_region: str | None = None
    vertebrae: str | None = Field(default=None, max_length=40)
    severity: int | None = Field(default=None, ge=1, le=5)
    observations: str | None = None
    notes: str | None = None


class RecommendationWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    category: str = Field(min_length=1, max_length=32)
    text: str = Field(min_length=1, max_length=1000)
    template_id: int | None = Field(default=None, gt=0)


class ExaminationWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: int = Field(gt=0)
    appointment_id: int | None = Field(default=None, gt=0)
    visit_type: str = Field(pattern="^(IN_PERSON|TELEPHONE)$")
    visit_at: datetime
    reason: str | None = None
    medical_history: list[str] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    symptoms: list[str] = Field(default_factory=list)
    observations: str | None = None
    primary_temperament: Temperament | None = None
    secondary_temperament: Temperament | None = None
    temperament_notes: str | None = None
    diagnosis: str | None = None
    treatment_recommendations: list[RecommendationWrite] = Field(default_factory=list)
    follow_up_date: date | None = None
    private_notes: str | None = None
    problems: list[ProblemWrite] = Field(default_factory=list)

    @field_validator("follow_up_date", mode="before")
    @classmethod
    def parse_follow_up_date(cls, value: str | date | None) -> date | None:
        return None if value is None else parse_api_date(value)


class ExaminationAmendmentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=500)
    diagnosis: str | None = None
    treatment_recommendations: list[RecommendationWrite] | None = None


class ExaminationResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    doctor_id: int
    appointment_id: int | None
    visit_type: str
    visit_at: datetime
    reason: str | None
    medical_history: list[str]
    conditions: list[str]
    allergies: list[str]
    symptoms: list[str]
    observations: str | None
    primary_temperament: Temperament | None
    secondary_temperament: Temperament | None
    temperament_notes: str | None
    diagnosis: str | None
    treatment_recommendations: list[dict[str, str]]
    follow_up_date: date | None
    follow_up_date_jalali: str | None = None
    private_notes: str | None
    status: ExaminationStatus
    problems: list[dict[str, object]]
    created_at: datetime
    finalized_at: datetime | None


class PatientExaminationResponse(BaseModel):
    id: int
    visit_type: str
    visit_at: datetime
    doctor_name: str
    reason: str | None
    symptoms: list[str]
    observations: str | None
    primary_temperament: Temperament | None
    diagnosis: str | None
    treatment_recommendations: list[dict[str, str]]
    follow_up_date: date | None
    follow_up_date_jalali: str | None = None
    problems: list[dict[str, object]]


class TemplateWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temperament: Temperament
    category: str = Field(min_length=1, max_length=32)
    text: str = Field(min_length=1, max_length=1000)
    active: bool = True


class TemplatePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temperament: Temperament | None = None
    category: str | None = Field(default=None, min_length=1, max_length=32)
    text: str | None = Field(default=None, min_length=1, max_length=1000)
    active: bool | None = None


class TemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    temperament: Temperament
    category: str
    text: str
    active: bool


class ProblemCategoryWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    active: bool = True


class ProblemCategoryPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(default=None, min_length=1, max_length=120)
    active: bool | None = None


class ProblemCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    active: bool


class PrescriptionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    examination_id: int = Field(gt=0)
    notes: str | None = None


class PrescriptionItemWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    medication_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=10000)
    dosage: str | None = Field(default=None, max_length=200)
    frequency: str | None = Field(default=None, max_length=200)
    timing: str | None = Field(default=None, max_length=200)
    duration_days: int | None = Field(default=None, ge=1, le=3650)
    administration_method: str | None = Field(default=None, max_length=200)
    instructions: str | None = None


class PrescriptionItemPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    quantity: int | None = Field(default=None, ge=1, le=10000)
    dosage: str | None = Field(default=None, max_length=200)
    frequency: str | None = Field(default=None, max_length=200)
    timing: str | None = Field(default=None, max_length=200)
    duration_days: int | None = Field(default=None, ge=1, le=3650)
    administration_method: str | None = Field(default=None, max_length=200)
    instructions: str | None = None


class PrescriptionItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    medication_id: int
    medication_name: str
    quantity: int
    unit_price: Decimal
    dosage: str
    frequency: str
    timing: str | None
    duration_days: int | None
    administration_method: str | None
    instructions: str | None


class PrescriptionResponse(BaseModel):
    id: int
    prescription_number: str
    patient_id: int
    examination_id: int
    doctor_id: int
    status: str
    notes: str | None
    created_at: datetime
    finalized_at: datetime | None
    items: list[PrescriptionItemResponse]


class PrescriptionListItem(BaseModel):
    id: int
    prescription_number: str
    patient_id: int
    patient_name: str
    examination_id: int
    status: str
    created_at: datetime


class PatientPrescriptionResponse(BaseModel):
    id: int
    prescription_number: str
    created_at: datetime
    notes: str | None
    items: list["PatientPrescriptionItemResponse"]


class PatientPrescriptionItemResponse(BaseModel):
    id: int
    medication_id: int
    medication_name: str
    quantity: int
    dosage: str
    frequency: str
    timing: str | None
    duration_days: int | None
    administration_method: str | None
    instructions: str | None
