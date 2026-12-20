import functools
from json import dumps, loads

from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.indexes import Index
from tortoise.migrations import operations as ops

from app.modules.appointments.models import AppointmentStatus, VisitType


class Migration(migrations.Migration):
    initial = True
    dependencies = [("users", "0001_initial"), ("patients", "0001_initial")]

    operations = [
        ops.CreateModel(
            name="Appointment",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "patient",
                    fields.ForeignKeyField(
                        "patients.MedicalRecord",
                        source_field="patient_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="appointments",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "doctor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="doctor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="appointments",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("starts_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                ("ends_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                (
                    "visit_type",
                    fields.CharEnumField(
                        description="IN_PERSON: IN_PERSON\nTELEPHONE: TELEPHONE",
                        enum_type=VisitType,
                        max_length=20,
                    ),
                ),
                (
                    "status",
                    fields.CharEnumField(
                        default=AppointmentStatus.PENDING,
                        description="PENDING: PENDING\nCONFIRMED: CONFIRMED\nCHECKED_IN: CHECKED_IN\nCOMPLETED: COMPLETED\nCANCELLED: CANCELLED\nNO_SHOW: NO_SHOW",
                        enum_type=AppointmentStatus,
                        max_length=20,
                    ),
                ),
                ("patient_note", fields.CharField(null=True, max_length=1000)),
                (
                    "created_by",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="created_by_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="created_appointments",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
                (
                    "reminder_sent_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
            ],
            options={
                "table": "appointments",
                "app": "appointments",
                "unique_together": (("doctor", "starts_at"),),
                "indexes": [
                    Index(fields=["doctor_id", "starts_at"]),
                    Index(fields=["patient_id", "starts_at"]),
                    Index(fields=["status", "starts_at"]),
                ],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="AppointmentEvent",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "appointment",
                    fields.ForeignKeyField(
                        "appointments.Appointment",
                        source_field="appointment_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="events",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "actor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="actor_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="appointment_events",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("event", fields.CharField(max_length=32)),
                (
                    "old_starts_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                (
                    "new_starts_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                ("old_status", fields.CharField(null=True, max_length=20)),
                ("new_status", fields.CharField(null=True, max_length=20)),
                ("reason", fields.CharField(null=True, max_length=500)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "appointment_events", "app": "appointments", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="BlockedPeriod",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "doctor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="doctor_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="blocked_periods",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("starts_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                ("ends_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                ("reason", fields.CharField(max_length=200)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={
                "table": "blocked_periods",
                "app": "appointments",
                "indexes": [Index(fields=["doctor_id", "starts_at"])],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="SchedulePeriod",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "doctor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="doctor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="schedule_periods",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("weekday", fields.IntField(null=True)),
                ("specific_date", fields.DateField(null=True)),
                ("starts_at", fields.CharField(max_length=8)),
                ("ends_at", fields.CharField(max_length=8)),
                ("appointment_minutes", fields.IntField(default=30)),
                (
                    "visit_type",
                    fields.CharEnumField(
                        default=VisitType.IN_PERSON,
                        description="IN_PERSON: IN_PERSON\nTELEPHONE: TELEPHONE",
                        enum_type=VisitType,
                        max_length=20,
                    ),
                ),
                (
                    "breaks",
                    fields.JSONField(
                        default=list,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                ("active", fields.BooleanField(default=True)),
            ],
            options={
                "table": "schedule_periods",
                "app": "appointments",
                "indexes": [
                    Index(fields=["doctor_id", "weekday"]),
                    Index(fields=["doctor_id", "specific_date"]),
                ],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
    ]
