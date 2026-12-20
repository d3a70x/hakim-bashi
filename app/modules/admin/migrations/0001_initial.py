import functools
from json import dumps, loads

from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.indexes import Index
from tortoise.migrations import operations as ops


class Migration(migrations.Migration):
    initial = True
    dependencies = [("users", "0001_initial")]

    operations = [
        ops.CreateModel(
            name="AuditEvent",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "actor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="actor_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="audit_events",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("action", fields.CharField(max_length=80)),
                ("target_type", fields.CharField(max_length=80)),
                ("target_id", fields.CharField(max_length=80)),
                (
                    "detail",
                    fields.JSONField(
                        default=dict,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={
                "table": "audit_events",
                "app": "admin",
                "indexes": [
                    Index(fields=["target_type", "target_id"]),
                    Index(fields=["actor_id", "created_at"]),
                ],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="ClinicSettings",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("clinic_name", fields.CharField(default="مطب طب سنتی حکیم باشی", max_length=200)),
                ("phone", fields.CharField(null=True, max_length=32)),
                ("address", fields.TextField(null=True, unique=False)),
                (
                    "working_schedule",
                    fields.JSONField(
                        default=dict,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                ("appointment_duration_minutes", fields.IntField(default=30)),
                ("cancellation_hours", fields.IntField(default=24)),
                ("rescheduling_hours", fields.IntField(default=24)),
                (
                    "consultation_fee",
                    fields.DecimalField(default=0, max_digits=14, decimal_places=0),
                ),
                ("sms_enabled", fields.BooleanField(default=False)),
                ("sms_reminder_hours", fields.IntField(default=24)),
                ("document_paper_size", fields.CharField(default="A4", max_length=2)),
                (
                    "updated_by",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="updated_by_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="settings_updates",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={"table": "clinic_settings", "app": "admin", "pk_attr": "id"},
            bases=["Model"],
        ),
    ]
