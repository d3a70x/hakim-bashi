"""Patient records that may exist without a portal account."""

from typing import TYPE_CHECKING

from tortoise import fields
from tortoise.models import Model


class MedicalRecord(Model):
    if TYPE_CHECKING:
        account_id: int | None

    id = fields.IntField(primary_key=True)
    record_number = fields.CharField(max_length=24, unique=True)
    account = fields.OneToOneField(
        "users.UserRecord", related_name="medical_record", null=True, on_delete=fields.SET_NULL
    )
    first_name = fields.CharField(max_length=100)
    last_name = fields.CharField(max_length=100)
    mobile = fields.CharField(max_length=16, null=True, db_index=True)
    birth_date = fields.DateField(null=True)
    marital_status = fields.CharField(max_length=20, null=True)
    referrer_name = fields.CharField(max_length=200, null=True)
    archived_at = fields.DatetimeField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "medical_records"
        unique_together = (("first_name", "last_name", "birth_date", "mobile"),)
        indexes = (("last_name", "first_name"),)


class PatientNotificationPreference(Model):
    if TYPE_CHECKING:
        account_id: int

    id = fields.IntField(primary_key=True)
    account = fields.OneToOneField("users.UserRecord", related_name="notification_preferences")
    appointment_reminders = fields.BooleanField(default=True)
    prescription_updates = fields.BooleanField(default=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "patient_notification_preferences"


__models__ = (MedicalRecord, PatientNotificationPreference)
