from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.indexes import Index
from tortoise.migrations import operations as ops

from app.modules.auth.models import AccountStatus, Role


class Migration(migrations.Migration):
    initial = True

    operations = [
        ops.CreateModel(
            name="LoginAttempt",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("identifier_hash", fields.CharField(db_index=True, max_length=64)),
                ("successful", fields.BooleanField(default=False)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "login_attempts", "app": "users", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="OtpChallenge",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("mobile", fields.CharField(db_index=True, max_length=16)),
                ("purpose", fields.CharField(max_length=32)),
                ("code_hash", fields.CharField(max_length=64)),
                ("expires_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                (
                    "consumed_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                ("attempts", fields.IntField(default=0)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "otp_challenges", "app": "users", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="UserRecord",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("username", fields.CharField(null=True, unique=True, max_length=80)),
                ("mobile", fields.CharField(null=True, unique=True, max_length=16)),
                ("password_hash", fields.CharField(max_length=256)),
                ("first_name", fields.CharField(max_length=100)),
                ("last_name", fields.CharField(max_length=100)),
                ("birth_date", fields.DateField(null=True)),
                ("marital_status", fields.CharField(null=True, max_length=20)),
                ("referrer_name", fields.CharField(null=True, max_length=200)),
                (
                    "role",
                    fields.CharEnumField(
                        description="SUPER_ADMIN: SUPER_ADMIN\nDOCTOR: DOCTOR\nRECEPTIONIST: RECEPTIONIST\nPATIENT: PATIENT",
                        enum_type=Role,
                        max_length=20,
                    ),
                ),
                (
                    "status",
                    fields.CharEnumField(
                        default=AccountStatus.PENDING,
                        description="PENDING: PENDING\nAPPROVED: APPROVED\nREJECTED: REJECTED\nSUSPENDED: SUSPENDED",
                        enum_type=AccountStatus,
                        max_length=20,
                    ),
                ),
                ("active", fields.BooleanField(default=True)),
                ("rejection_reason", fields.TextField(null=True, unique=False)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={
                "table": "user_accounts",
                "app": "users",
                "indexes": [Index(fields=["role", "status"])],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="AccountStatusEvent",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "account",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="account_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="status_events",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "actor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="actor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="account_events_created",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "old_status",
                    fields.CharEnumField(
                        description="PENDING: PENDING\nAPPROVED: APPROVED\nREJECTED: REJECTED\nSUSPENDED: SUSPENDED",
                        enum_type=AccountStatus,
                        max_length=20,
                    ),
                ),
                (
                    "new_status",
                    fields.CharEnumField(
                        description="PENDING: PENDING\nAPPROVED: APPROVED\nREJECTED: REJECTED\nSUSPENDED: SUSPENDED",
                        enum_type=AccountStatus,
                        max_length=20,
                    ),
                ),
                ("reason", fields.CharField(null=True, max_length=500)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "account_status_events", "app": "users", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="RefreshSession",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "user",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="user_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="refresh_sessions",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("token_hash", fields.CharField(unique=True, max_length=64)),
                ("expires_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                ("revoked_at", fields.DatetimeField(null=True, auto_now=False, auto_now_add=False)),
                ("replaced_by", fields.IntField(null=True)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={
                "table": "refresh_sessions",
                "app": "users",
                "indexes": [Index(fields=["user_id", "revoked_at"])],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
    ]
