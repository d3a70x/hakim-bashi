"""Schedule and appointment API contracts."""

from __future__ import annotations

from datetime import date, datetime, time
from itertools import pairwise
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.core.calendars import parse_api_date
from app.modules.appointments.models import AppointmentStatus, VisitPurpose, VisitType


class BreakPeriod(BaseModel):
    model_config = ConfigDict(extra="forbid")
    starts_at: time
    ends_at: time

    @model_validator(mode="after")
    def valid_order(self) -> BreakPeriod:
        if self.ends_at <= self.starts_at:
            raise ValueError("Break end must be after its start")
        return self


class SchedulePeriodWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doctor_id: int = Field(gt=0)
    weekday: int | None = Field(default=None, ge=0, le=6)
    specific_date: date | None = None
    starts_at: time
    ends_at: time
    appointment_minutes: int = Field(default=30, ge=5, le=240)
    visit_type: VisitType = VisitType.IN_PERSON
    breaks: list[BreakPeriod] = Field(default_factory=list)

    @model_validator(mode="after")
    def valid_schedule(self) -> SchedulePeriodWrite:
        if (self.weekday is None) == (self.specific_date is None):
            raise ValueError("Set exactly one of weekday or specific_date")
        if self.ends_at <= self.starts_at:
            raise ValueError("Schedule end must be after its start")
        for item in self.breaks:
            if item.starts_at < self.starts_at or item.ends_at > self.ends_at:
                raise ValueError("Breaks must fit inside the working period")
        ordered = sorted(self.breaks, key=lambda row: row.starts_at)
        if any(current.starts_at < previous.ends_at for previous, current in pairwise(ordered)):
            raise ValueError("Breaks cannot overlap")
        return self

    @field_validator("specific_date", mode="before")
    @classmethod
    def parse_specific_date(cls, value: str | date | None) -> date | None:
        return None if value is None else parse_api_date(value)


class SchedulePeriodResponse(BaseModel):
    id: int
    doctor_id: int
    weekday: int | None
    specific_date: date | None
    starts_at: time
    ends_at: time
    appointment_minutes: int
    visit_type: VisitType
    breaks: list[dict[str, str]]
    active: bool


class AvailabilitySlot(BaseModel):
    starts_at: datetime
    ends_at: datetime
    visit_type: VisitType


class BookableDoctor(BaseModel):
    id: int
    name: str


class AvailableDay(BaseModel):
    date_iso: str
    date_jalali: str
    weekday: int
    slots: list[AvailabilitySlot]
    states: dict[VisitType, Literal["AVAILABLE", "FULL", "CLOSED", "UNAVAILABLE", "PAST"]]


class AvailabilityResponse(BaseModel):
    doctor_id: int
    calendar: Literal["gregorian", "jalali"]
    days: list[AvailableDay]


class AppointmentWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: int = Field(gt=0)
    doctor_id: int = Field(gt=0)
    starts_at: datetime
    visit_type: VisitType = VisitType.IN_PERSON
    purpose: VisitPurpose | None = None
    patient_note: str | None = Field(default=None, max_length=1000)


class PatientAppointmentWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doctor_id: int = Field(gt=0)
    starts_at: datetime
    visit_type: VisitType = VisitType.IN_PERSON
    purpose: VisitPurpose | None = None
    patient_note: str | None = Field(default=None, max_length=1000)


class AppointmentStatusChange(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str | None = Field(default=None, max_length=500)


class RescheduleRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    starts_at: datetime
    reason: str | None = Field(default=None, max_length=500)


class AppointmentResponse(BaseModel):
    id: int
    patient_id: int
    patient_record_number: str
    patient_name: str
    doctor_id: int
    doctor_name: str
    starts_at: datetime
    ends_at: datetime
    visit_type: VisitType
    purpose: VisitPurpose | None
    status: AppointmentStatus
    patient_note: str | None


class AppointmentPage(BaseModel):
    items: list[AppointmentResponse]
    total: int
    limit: int
    offset: int


class CloseDayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    doctor_id: int | None = Field(default=None, gt=0)
    date: str
    calendar: Literal["gregorian", "jalali"] = "jalali"
    starts_at: time | None = None
    ends_at: time | None = None
    appointment_ids: list[int] = Field(default_factory=list)
    reason: str = Field(min_length=1, max_length=200, pattern=r".*\S.*")

    @model_validator(mode="after")
    def valid_times(self) -> CloseDayRequest:
        if (self.starts_at is None) != (self.ends_at is None):
            raise ValueError("Set both closure times or neither")
        if self.starts_at is not None and self.ends_at is not None:
            if self.starts_at.tzinfo or self.ends_at.tzinfo or self.ends_at <= self.starts_at:
                raise ValueError("Closure times must be local and end after the start")
        return self


class ClosureResponse(BaseModel):
    id: int
    doctor_id: int | None
    starts_at: datetime
    ends_at: datetime
    reason: str


class CloseDayConflicts(BaseModel):
    date_iso: str
    date_jalali: str
    appointments: list[AppointmentResponse]
