"""Patient record input/output contracts."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.calendars import parse_api_date


class PatientRecordWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    mobile: str | None = Field(default=None, max_length=16)
    birth_date: date | None = None
    marital_status: str | None = Field(default=None, max_length=20)
    referrer_name: str | None = Field(default=None, max_length=200)

    @field_validator("birth_date", mode="before")
    @classmethod
    def parse_birth_date(cls, value: str | date | None) -> date | None:
        return None if value is None else parse_api_date(value)

    @field_validator("first_name", "last_name")
    @classmethod
    def _strip(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name cannot be blank")
        return value


class PatientRecordResponse(BaseModel):
    id: int
    record_number: str
    first_name: str
    last_name: str
    mobile: str | None
    birth_date: date | None
    birth_date_jalali: str | None = None
    age: int | None
    marital_status: str | None
    referrer_name: str | None
    account_id: int | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class PatientRecordPage(BaseModel):
    items: list[PatientRecordResponse]
    limit: int
    offset: int
    total: int


class AccountLink(BaseModel):
    model_config = ConfigDict(extra="forbid")
    account_id: int = Field(gt=0)


class StatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str | None = Field(default=None, max_length=500)


class AccountResponse(BaseModel):
    id: int
    first_name: str
    last_name: str
    mobile: str | None
    role: str
    status: str
    active: bool
    rejection_reason: str | None
    record_id: int | None = None
    record_number: str | None = None
    birth_date: date | None = None
    birth_date_jalali: str | None = None
    marital_status: str | None = None
    referrer_name: str | None = None
    created_at: datetime


class AccountStatusEventResponse(BaseModel):
    old_status: str
    new_status: str
    reason: str | None
    actor_id: int
    created_at: datetime


class PatientProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    marital_status: str | None = Field(default=None, max_length=20)
    referrer_name: str | None = Field(default=None, max_length=200)


class PatientNotificationPreferenceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    appointment_reminders: bool
    prescription_updates: bool


class PatientNotificationPreferenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    appointment_reminders: bool
    prescription_updates: bool
