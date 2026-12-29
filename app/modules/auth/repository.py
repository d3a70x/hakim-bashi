"""Tortoise queries for accounts, tokens, login attempts, and OTP challenges."""

from datetime import UTC, datetime, timedelta
from typing import Any

from tortoise.expressions import Q

from app.modules.auth.models import (
    AccountStatus,
    LoginAttempt,
    OtpChallenge,
    RefreshSession,
    Role,
    UserRecord,
)


class AuthRepository:
    async def delete_patient(self, user: UserRecord, identifier_hash: str | None) -> None:
        await OtpChallenge.filter(purpose=f"mobile-change-{user.id}").delete()
        if user.mobile:
            await OtpChallenge.filter(
                mobile=user.mobile, purpose__in=("password-recovery", "registration")
            ).delete()
        if identifier_hash is not None:
            await LoginAttempt.filter(identifier_hash=identifier_hash).delete()
        await user.delete()

    async def find_admin(self, username: str) -> UserRecord | None:
        return await UserRecord.get_or_none(
            username=username, role__in=("SUPER_ADMIN", "DOCTOR", "RECEPTIONIST")
        )

    async def find_patient(self, mobile: str) -> UserRecord | None:
        return await UserRecord.get_or_none(mobile=mobile, role="PATIENT")

    async def find_recovery_account(self, mobile: str) -> UserRecord | None:
        return await UserRecord.get_or_none(
            Q(status=AccountStatus.APPROVED) | Q(status=AccountStatus.PENDING, role=Role.PATIENT),
            mobile=mobile,
            active=True,
        )

    async def create_patient(self, values: dict[str, Any]) -> UserRecord:
        return await UserRecord.create(**values)

    async def has_mobile(self, mobile: str) -> bool:
        return await UserRecord.filter(mobile=mobile).exists()

    async def recent_attempt_count(self, identifier_hash: str) -> int:
        since = datetime.now(UTC) - timedelta(minutes=15)
        return await LoginAttempt.filter(
            identifier_hash=identifier_hash, created_at__gte=since
        ).count()

    async def record_attempt(self, identifier_hash: str, successful: bool) -> None:
        await LoginAttempt.create(identifier_hash=identifier_hash, successful=successful)

    async def create_refresh_session(
        self, user: UserRecord, token_hash: str, expires_at: datetime
    ) -> RefreshSession:
        return await RefreshSession.create(user=user, token_hash=token_hash, expires_at=expires_at)

    async def get_refresh_session(
        self, token_hash: str, *, lock: bool = False
    ) -> RefreshSession | None:
        query = RefreshSession.filter(token_hash=token_hash).select_related("user")
        return (
            await query.select_for_update(of=(RefreshSession._meta.db_table,)).first()
            if lock
            else await query.first()
        )

    async def revoke_sessions(self, user_id: int) -> None:
        await RefreshSession.filter(user_id=user_id, revoked_at=None).update(
            revoked_at=datetime.now(UTC)
        )

    async def latest_challenge(self, mobile: str, purpose: str) -> OtpChallenge | None:
        return (
            await OtpChallenge.filter(mobile=mobile, purpose=purpose)
            .order_by("-created_at")
            .first()
        )

    async def lock_latest_challenge(self, mobile: str, purpose: str) -> OtpChallenge | None:
        return (
            await OtpChallenge.filter(mobile=mobile, purpose=purpose)
            .order_by("-created_at", "-id")
            .select_for_update()
            .first()
        )

    async def create_challenge(
        self, mobile: str, purpose: str, code_hash: str, expires_at: datetime
    ) -> OtpChallenge:
        return await OtpChallenge.create(
            mobile=mobile, purpose=purpose, code_hash=code_hash, expires_at=expires_at
        )

    async def latest_unconsumed_challenge(self, mobile: str, purpose: str) -> OtpChallenge | None:
        return (
            await OtpChallenge.filter(mobile=mobile, purpose=purpose, consumed_at=None)
            .order_by("-created_at")
            .first()
        )

    async def latest_unconsumed_challenge_for_purpose(self, purpose: str) -> OtpChallenge | None:
        return (
            await OtpChallenge.filter(purpose=purpose, consumed_at=None)
            .order_by("-created_at")
            .first()
        )

    async def set_mobile(self, user: UserRecord, mobile: str) -> None:
        user.mobile = mobile
        await user.save(update_fields=("mobile", "updated_at"))
        from app.modules.patients.models import MedicalRecord

        await MedicalRecord.filter(account_id=user.id).update(mobile=mobile)
