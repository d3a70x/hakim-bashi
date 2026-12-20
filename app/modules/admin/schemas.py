"""Clinic configuration, dashboard, and staff management contracts."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ClinicSettingsPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    clinic_name: str | None = Field(default=None, min_length=1, max_length=200)
    phone: str | None = Field(default=None, max_length=32)
    address: str | None = None
    working_schedule: dict[str, object] | None = None
    appointment_duration_minutes: int | None = Field(default=None, ge=5, le=240)
    cancellation_hours: int | None = Field(default=None, ge=0, le=720)
    rescheduling_hours: int | None = Field(default=None, ge=0, le=720)
    consultation_fee: int | None = Field(default=None, ge=0, le=9_000_000_000_000)
    sms_enabled: bool | None = None
    sms_reminder_hours: int | None = Field(default=None, ge=1, le=168)
    document_paper_size: str | None = Field(default=None, pattern="^(A4|A5)$")


class ClinicSettingsResponse(BaseModel):
    id: int
    clinic_name: str
    phone: str | None
    address: str | None
    working_schedule: dict[str, object]
    appointment_duration_minutes: int
    cancellation_hours: int
    rescheduling_hours: int
    consultation_fee: int
    sms_enabled: bool
    sms_reminder_hours: int
    document_paper_size: str
    updated_at: datetime


class DashboardResponse(BaseModel):
    today_appointments: int
    upcoming_appointments: int
    total_patients: int
    new_medical_records_today: int
    pending_registrations: int
    completed_visits_today: int
    cancelled_appointments_today: int
    available_slots_today: int
    payments_received_today: int
    low_stock_medications: int


class StaffCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=3, max_length=80, pattern="^[A-Za-z0-9._-]+$")
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    role: str = Field(pattern="^(DOCTOR|RECEPTIONIST)$")
    mobile: str | None = Field(default=None, min_length=10, max_length=16)
    password: SecretStr = Field(min_length=12, max_length=200)


class StaffResponse(BaseModel):
    id: int
    username: str
    first_name: str
    last_name: str
    role: str
    mobile: str | None
    active: bool
    created_at: datetime
