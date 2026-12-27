"""Doctor working time, blocked periods, and appointment history."""

from enum import StrEnum
from typing import TYPE_CHECKING

from tortoise import fields
from tortoise.indexes import Index
from tortoise.migrations.constraints import UniqueConstraint
from tortoise.models import Model


class VisitType(StrEnum):
    IN_PERSON = "IN_PERSON"
    TELEPHONE = "TELEPHONE"


class VisitPurpose(StrEnum):
    EXAMINATION = "EXAMINATION"
    MANUAL_THERAPY = "MANUAL_THERAPY"


class AppointmentStatus(StrEnum):
    PENDING = "PENDING"
    CONFIRMED = "CONFIRMED"
    CHECKED_IN = "CHECKED_IN"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    NO_SHOW = "NO_SHOW"


class SchedulePeriod(Model):
    if TYPE_CHECKING:
        doctor_id: int

    id = fields.IntField(primary_key=True)
    doctor = fields.ForeignKeyField("users.UserRecord", related_name="schedule_periods")
    weekday = fields.IntField(null=True)
    specific_date = fields.DateField(null=True)
    starts_at = fields.CharField(max_length=8)
    ends_at = fields.CharField(max_length=8)
    appointment_minutes = fields.IntField(default=30)
    visit_type = fields.CharEnumField(VisitType, max_length=20, default=VisitType.IN_PERSON)
    breaks = fields.JSONField(default=list)
    active = fields.BooleanField(default=True)

    class Meta(Model.Meta):
        table = "schedule_periods"
        indexes = (
            Index(fields=["doctor_id", "weekday"]),
            Index(fields=["doctor_id", "specific_date"]),
        )


class BlockedPeriod(Model):
    if TYPE_CHECKING:
        doctor_id: int | None

    id = fields.IntField(primary_key=True)
    doctor = fields.ForeignKeyField(
        "users.UserRecord", related_name="blocked_periods", null=True, on_delete=fields.CASCADE
    )
    starts_at = fields.DatetimeField()
    ends_at = fields.DatetimeField()
    reason = fields.CharField(max_length=200)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "blocked_periods"
        indexes = (Index(fields=["doctor_id", "starts_at"]),)


class Appointment(Model):
    if TYPE_CHECKING:
        patient_id: int
        doctor_id: int
        created_by_id: int | None

    id = fields.IntField(primary_key=True)
    patient = fields.ForeignKeyField("patients.MedicalRecord", related_name="appointments")
    doctor = fields.ForeignKeyField("users.UserRecord", related_name="appointments")
    starts_at = fields.DatetimeField()
    ends_at = fields.DatetimeField()
    visit_type = fields.CharEnumField(VisitType, max_length=20)
    purpose = fields.CharEnumField(VisitPurpose, max_length=20, null=True)
    status = fields.CharEnumField(
        AppointmentStatus, max_length=20, default=AppointmentStatus.PENDING
    )
    patient_note = fields.CharField(max_length=1000, null=True)
    created_by = fields.ForeignKeyField(
        "users.UserRecord", related_name="created_appointments", null=True
    )
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)
    reminder_sent_at = fields.DatetimeField(null=True)

    class Meta(Model.Meta):
        table = "appointments"
        constraints = (
            UniqueConstraint(
                fields=("doctor", "starts_at"),
                name="active_appointment_start",
                condition="status IN ('PENDING', 'CONFIRMED', 'CHECKED_IN')",
            ),
        )
        indexes = (
            Index(fields=["doctor_id", "starts_at"]),
            Index(fields=["patient_id", "starts_at"]),
            Index(fields=["status", "starts_at"]),
        )


class AppointmentEvent(Model):
    if TYPE_CHECKING:
        appointment_id: int
        actor_id: int | None

    id = fields.IntField(primary_key=True)
    appointment = fields.ForeignKeyField("appointments.Appointment", related_name="events")
    actor = fields.ForeignKeyField("users.UserRecord", related_name="appointment_events", null=True)
    event = fields.CharField(max_length=32)
    old_starts_at = fields.DatetimeField(null=True)
    new_starts_at = fields.DatetimeField(null=True)
    old_status = fields.CharField(max_length=20, null=True)
    new_status = fields.CharField(max_length=20, null=True)
    reason = fields.CharField(max_length=500, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "appointment_events"


__models__ = (SchedulePeriod, BlockedPeriod, Appointment, AppointmentEvent)
