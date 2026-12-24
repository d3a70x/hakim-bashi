"""Identity, session, and verification records."""

from enum import StrEnum
from typing import TYPE_CHECKING

from tortoise import fields
from tortoise.indexes import Index
from tortoise.models import Model


class Role(StrEnum):
    SUPER_ADMIN = "SUPER_ADMIN"
    DOCTOR = "DOCTOR"
    RECEPTIONIST = "RECEPTIONIST"
    PATIENT = "PATIENT"
    CLINIC = "CLINIC"


class AccountStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    SUSPENDED = "SUSPENDED"


class UserRecord(Model):
    id = fields.IntField(primary_key=True)
    username = fields.CharField(max_length=80, unique=True, null=True)
    mobile = fields.CharField(max_length=16, unique=True, null=True)
    password_hash = fields.CharField(max_length=256)
    first_name = fields.CharField(max_length=100)
    last_name = fields.CharField(max_length=100)
    birth_date = fields.DateField(null=True)
    marital_status = fields.CharField(max_length=20, null=True)
    referrer_name = fields.CharField(max_length=200, null=True)
    role = fields.CharEnumField(Role, max_length=20)
    status = fields.CharEnumField(AccountStatus, max_length=20, default=AccountStatus.PENDING)
    active = fields.BooleanField(default=True)
    rejection_reason = fields.TextField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "user_accounts"
        indexes = (("role", "status"),)


class RefreshSession(Model):
    if TYPE_CHECKING:
        user_id: int

    id = fields.IntField(primary_key=True)
    user = fields.ForeignKeyField("users.UserRecord", related_name="refresh_sessions")
    token_hash = fields.CharField(max_length=64, unique=True)
    expires_at = fields.DatetimeField()
    revoked_at = fields.DatetimeField(null=True)
    replaced_by = fields.IntField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "refresh_sessions"
        indexes = (Index(fields=["user_id", "revoked_at"]),)


class OtpChallenge(Model):
    id = fields.IntField(primary_key=True)
    mobile = fields.CharField(max_length=16, db_index=True)
    purpose = fields.CharField(max_length=32)
    code_hash = fields.CharField(max_length=64)
    expires_at = fields.DatetimeField()
    consumed_at = fields.DatetimeField(null=True)
    attempts = fields.IntField(default=0)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "otp_challenges"


class LoginAttempt(Model):
    id = fields.IntField(primary_key=True)
    identifier_hash = fields.CharField(max_length=64, db_index=True)
    successful = fields.BooleanField(default=False)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "login_attempts"


class AccountStatusEvent(Model):
    if TYPE_CHECKING:
        account_id: int
        actor_id: int

    id = fields.IntField(primary_key=True)
    account = fields.ForeignKeyField("users.UserRecord", related_name="status_events")
    actor = fields.ForeignKeyField("users.UserRecord", related_name="account_events_created")
    old_status = fields.CharEnumField(AccountStatus, max_length=20)
    new_status = fields.CharEnumField(AccountStatus, max_length=20)
    reason = fields.CharField(max_length=500, null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "account_status_events"


__models__ = (UserRecord, RefreshSession, OtpChallenge, LoginAttempt, AccountStatusEvent)
