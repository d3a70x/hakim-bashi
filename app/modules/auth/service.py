"""Authentication workflows and account-state enforcement."""

import hmac
import re
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime, timedelta

from app.core.config import Settings
from app.core.exceptions import (
    AuthenticationError,
    BusinessRuleError,
    ConflictError,
    RateLimitError,
)
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.auth.repository import AuthRepository
from app.modules.auth.schemas import PatientRegistration, TokenPair
from app.modules.auth.security import (
    create_access_token,
    hash_password,
    identifier_digest,
    new_otp,
    opaque_token,
    otp_digest,
    token_digest,
    verify_password,
)
from app.modules.notifications.sms import SmsProvider


def normalize_iranian_mobile(value: str) -> str:
    digits = value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    digits = re.sub(r"[\s()-]", "", digits)
    if digits.startswith("0098"):
        digits = "+98" + digits[4:]
    elif digits.startswith("98") and not digits.startswith("+98"):
        digits = "+" + digits
    elif digits.startswith("09"):
        digits = "+98" + digits[1:]
    if not re.fullmatch(r"\+989\d{9}", digits):
        raise BusinessRuleError("Enter a valid Iranian mobile number.")
    return digits


class AuthService:
    def __init__(
        self,
        repository: AuthRepository,
        settings: Settings,
        sms: SmsProvider,
        transaction: Callable[[], AbstractAsyncContextManager[object]],
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.sms = sms
        self.transaction = transaction

    async def delete_patient_account(self, user: UserRecord) -> None:
        if user.role != Role.PATIENT:
            raise BusinessRuleError("Only patient accounts can be deleted here.")
        await self.repository.delete_patient(
            user, identifier_digest(user.mobile) if user.mobile else None
        )

    async def register_patient(self, payload: PatientRegistration) -> UserRecord:
        mobile = normalize_iranian_mobile(payload.mobile)
        if payload.password.get_secret_value() != payload.password_confirmation.get_secret_value():
            raise BusinessRuleError("Password confirmation does not match.")
        if await self.repository.has_mobile(mobile):
            raise ConflictError("An account already exists for this mobile number.")
        async with self.transaction():
            if await self.consume_code(mobile, "registration", payload.code):
                return await self.repository.create_patient(
                    {
                        "mobile": mobile,
                        "password_hash": hash_password(payload.password.get_secret_value()),
                        "first_name": payload.first_name,
                        "last_name": payload.last_name,
                        "referrer_name": payload.referrer_name,
                        "role": Role.PATIENT,
                        "status": AccountStatus.PENDING,
                    }
                )
        raise AuthenticationError("The verification code is invalid or expired.")

    async def request_code(self, mobile_value: str, purpose: str) -> None:
        mobile = normalize_iranian_mobile(mobile_value)
        latest = await self.repository.latest_challenge(mobile, purpose)
        if latest is not None and datetime.now(UTC) - _utc(latest.created_at) < timedelta(
            seconds=60
        ):
            raise RateLimitError("Wait before requesting another verification code.")
        code = new_otp()
        await self.repository.create_challenge(
            mobile,
            purpose,
            otp_digest(mobile, code, self.settings),
            datetime.now(UTC) + timedelta(minutes=self.settings.password_reset_otp_minutes),
        )
        await self.sms.send_code(mobile, code)

    async def consume_code(self, mobile: str, purpose: str, code: str) -> bool:
        # Caller holds a transaction and commits failed attempts before raising.
        challenge = await self.repository.lock_latest_challenge(mobile, purpose)
        if (
            challenge is None
            or challenge.consumed_at is not None
            or _utc(challenge.expires_at) <= datetime.now(UTC)
            or challenge.attempts >= 5
        ):
            return False
        if not hmac.compare_digest(challenge.code_hash, otp_digest(mobile, code, self.settings)):
            challenge.attempts += 1
            await challenge.save(update_fields=("attempts",))
            return False
        challenge.consumed_at = datetime.now(UTC)
        await challenge.save(update_fields=("consumed_at",))
        return True

    async def request_registration(self, mobile_value: str) -> None:
        mobile = normalize_iranian_mobile(mobile_value)
        if await self.repository.has_mobile(mobile):
            raise ConflictError("An account already exists for this mobile number.")
        await self.request_code(mobile, "registration")

    async def login(self, identifier: str, password: str, *, admin: bool) -> TokenPair:
        identifier = identifier.strip() if admin else normalize_iranian_mobile(identifier)
        digest = identifier_digest(identifier)
        if await self.repository.recent_attempt_count(digest) >= 10:
            raise RateLimitError("Too many login attempts. Try again later.")
        user = (
            await self.repository.find_admin(identifier)
            if admin
            else await self.repository.find_patient(identifier)
        )
        valid = user is not None and verify_password(password, user.password_hash)
        await self.repository.record_attempt(digest, valid)
        if not valid or user is None:
            raise AuthenticationError("Invalid credentials.")
        if (admin and user.role == Role.PATIENT) or (not admin and user.role != Role.PATIENT):
            raise AuthenticationError("Invalid credentials.")
        if not user.active or user.status in {AccountStatus.SUSPENDED, AccountStatus.REJECTED}:
            raise AuthenticationError("This account cannot sign in.")
        if user.status == AccountStatus.PENDING:
            raise AuthenticationError("This account is awaiting approval.")
        return await self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenPair:
        async with self.transaction():
            session = await self.repository.get_refresh_session(
                token_digest(refresh_token), lock=True
            )
            now = datetime.now(UTC)
            if session is None:
                raise AuthenticationError("The refresh token is invalid or expired.")
            if (
                session.revoked_at is not None
                or _utc(session.expires_at) <= now
                or not session.user.active
                or session.user.status != AccountStatus.APPROVED
            ):
                raise AuthenticationError("The refresh token is invalid or expired.")
            pair = await self._issue_tokens(session.user)
            replacement = await self.repository.get_refresh_session(
                token_digest(pair.refresh_token)
            )
            session.revoked_at = now
            session.replaced_by = replacement.id if replacement else None
            await session.save(update_fields=("revoked_at", "replaced_by"))
            return pair

    async def logout(self, refresh_token: str, user_id: int) -> None:
        session = await self.repository.get_refresh_session(token_digest(refresh_token))
        if session is not None and session.user_id == user_id and session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)
            await session.save(update_fields=("revoked_at",))

    async def change_password(self, user: UserRecord, current: str, new: str) -> None:
        if not verify_password(current, user.password_hash):
            raise AuthenticationError("Current password is incorrect.")
        if current == new:
            raise BusinessRuleError("New password must be different.")
        user.password_hash = hash_password(new)
        await user.save(update_fields=("password_hash", "updated_at"))
        await self.repository.revoke_sessions(user.id)

    async def request_recovery(self, mobile_value: str) -> None:
        mobile = normalize_iranian_mobile(mobile_value)
        user = await self.repository.find_recovery_account(mobile)
        if user is None or user.status != AccountStatus.APPROVED or not user.active:
            return
        await self.request_code(mobile, "password-recovery")

    async def complete_recovery(self, mobile_value: str, code: str, new_password: str) -> None:
        mobile = normalize_iranian_mobile(mobile_value)
        async with self.transaction():
            user = await self.repository.find_recovery_account(mobile)
            if user is not None and await self.consume_code(mobile, "password-recovery", code):
                user.password_hash = hash_password(new_password)
                await user.save(update_fields=("password_hash", "updated_at"))
                await self.repository.revoke_sessions(user.id)
                return
        raise AuthenticationError("The verification code is invalid or expired.")

    async def start_mobile_change(self, user: UserRecord, mobile_value: str) -> None:
        mobile = normalize_iranian_mobile(mobile_value)
        if mobile == user.mobile:
            raise BusinessRuleError("The new mobile number must differ from the current number.")
        if await self.repository.has_mobile(mobile):
            raise ConflictError("An account already uses this mobile number.")
        purpose = f"mobile-change-{user.id}"
        latest = await self.repository.latest_challenge(mobile, purpose)
        if latest is not None and datetime.now(UTC) - _utc(latest.created_at) < timedelta(
            seconds=60
        ):
            raise RateLimitError("Wait before requesting another verification code.")
        code = new_otp()
        await self.repository.create_challenge(
            mobile,
            purpose,
            otp_digest(mobile, code, self.settings),
            datetime.now(UTC) + timedelta(minutes=self.settings.password_reset_otp_minutes),
        )
        await self.sms.send_code(mobile, code)

    async def complete_mobile_change(self, user: UserRecord, code: str) -> None:
        purpose = f"mobile-change-{user.id}"
        challenge = await self.repository.latest_unconsumed_challenge_for_purpose(purpose)
        if challenge is None:
            raise AuthenticationError("The verification code is invalid or expired.")
        if (
            _utc(challenge.expires_at) <= datetime.now(UTC)
            or challenge.attempts >= 5
            or challenge.code_hash != otp_digest(challenge.mobile, code, self.settings)
        ):
            challenge.attempts += 1
            await challenge.save(update_fields=("attempts",))
            raise AuthenticationError("The verification code is invalid or expired.")
        async with self.transaction():
            if await self.repository.has_mobile(challenge.mobile):
                raise ConflictError("An account already uses this mobile number.")
            challenge.consumed_at = datetime.now(UTC)
            await challenge.save(update_fields=("consumed_at",))
            await self.repository.set_mobile(user, challenge.mobile)

    async def _issue_tokens(self, user: UserRecord) -> TokenPair:
        refresh = opaque_token()
        expiry = datetime.now(UTC) + timedelta(days=self.settings.refresh_token_days)
        await self.repository.create_refresh_session(user, token_digest(refresh), expiry)
        return TokenPair(
            access_token=create_access_token(user.id, user.role.value, self.settings),
            refresh_token=refresh,
            expires_in=self.settings.access_token_minutes * 60,
        )


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)
