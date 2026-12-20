from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.indexes import Index
from tortoise.migrations import operations as ops


class Migration(migrations.Migration):
    initial = True
    dependencies = [("users", "0001_initial")]

    operations = [
        ops.CreateModel(
            name="MedicalRecord",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("record_number", fields.CharField(unique=True, max_length=24)),
                (
                    "account",
                    fields.OneToOneField(
                        "users.UserRecord",
                        source_field="account_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="medical_record",
                        on_delete=OnDelete.SET_NULL,
                    ),
                ),
                ("first_name", fields.CharField(max_length=100)),
                ("last_name", fields.CharField(max_length=100)),
                ("mobile", fields.CharField(null=True, db_index=True, max_length=16)),
                ("birth_date", fields.DateField(null=True)),
                ("marital_status", fields.CharField(null=True, max_length=20)),
                ("referrer_name", fields.CharField(null=True, max_length=200)),
                (
                    "archived_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={
                "table": "medical_records",
                "app": "patients",
                "unique_together": (("first_name", "last_name", "birth_date", "mobile"),),
                "indexes": [Index(fields=["last_name", "first_name"])],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="PatientNotificationPreference",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "account",
                    fields.OneToOneField(
                        "users.UserRecord",
                        source_field="account_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="notification_preferences",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("appointment_reminders", fields.BooleanField(default=True)),
                ("prescription_updates", fields.BooleanField(default=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={
                "table": "patient_notification_preferences",
                "app": "patients",
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
    ]
