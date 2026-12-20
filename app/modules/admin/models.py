"""Clinic configuration and security-sensitive audit events."""

from tortoise import fields
from tortoise.indexes import Index
from tortoise.models import Model


class ClinicSettings(Model):
    id = fields.IntField(primary_key=True)
    clinic_name = fields.CharField(max_length=200, default="مطب طب سنتی حکیم باشی")
    phone = fields.CharField(max_length=32, null=True)
    address = fields.TextField(null=True)
    working_schedule = fields.JSONField(default=dict)
    appointment_duration_minutes = fields.IntField(default=30)
    cancellation_hours = fields.IntField(default=24)
    rescheduling_hours = fields.IntField(default=24)
    consultation_fee = fields.DecimalField(max_digits=14, decimal_places=0, default=0)
    sms_enabled = fields.BooleanField(default=False)
    sms_reminder_hours = fields.IntField(default=24)
    document_paper_size = fields.CharField(max_length=2, default="A4")
    updated_by = fields.ForeignKeyField(
        "users.UserRecord", related_name="settings_updates", null=True
    )
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "clinic_settings"


class AuditEvent(Model):
    id = fields.IntField(primary_key=True)
    actor = fields.ForeignKeyField("users.UserRecord", related_name="audit_events", null=True)
    action = fields.CharField(max_length=80)
    target_type = fields.CharField(max_length=80)
    target_id = fields.CharField(max_length=80)
    detail = fields.JSONField(default=dict)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "audit_events"
        indexes = (
            Index(fields=["target_type", "target_id"]),
            Index(fields=["actor_id", "created_at"]),
        )


__models__ = (ClinicSettings, AuditEvent)
