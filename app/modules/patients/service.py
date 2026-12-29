"""Patient record and registration review workflows."""

from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime
from typing import Any

from app.core.exceptions import AuthorizationError, BusinessRuleError, ConflictError, NotFoundError
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.auth.service import AuthService, normalize_iranian_mobile
from app.modules.patients.models import MedicalRecord, PatientNotificationPreference
from app.modules.patients.repository import PatientRepository


class PatientService:
    def __init__(
        self,
        repository: PatientRepository,
        auth: AuthService,
        transaction: Callable[[], AbstractAsyncContextManager[object]],
    ) -> None:
        self.repository = repository
        self.auth = auth
        self.transaction = transaction

    async def create_record(self, values: dict[str, Any]) -> MedicalRecord:
        values = self._normalize_values(values)
        if await self.repository.duplicate(values):
            raise ConflictError("A matching patient record already exists.")
        return await self.repository.create(values)

    async def list_records(
        self, *, search: str | None, archived: bool, limit: int, offset: int
    ) -> tuple[list[MedicalRecord], int]:
        return await self.repository.list(
            search=search, archived=archived, limit=limit, offset=offset
        )

    async def update_record(
        self, record_id: int, values: dict[str, Any], actor: UserRecord
    ) -> MedicalRecord:
        record = await self.repository.get_any(record_id)
        if record is None:
            raise NotFoundError("Patient record not found.")
        if record.archived_at is not None and actor.role != Role.SUPER_ADMIN:
            raise AuthorizationError("Only administrators can edit archived records.")
        values = self._normalize_values(values)
        if await self.repository.duplicate(values, excluding_id=record.id):
            raise ConflictError("A matching patient record already exists.")
        return await self.repository.update(record, values)

    async def archive_record(self, record_id: int) -> None:
        record = await self.repository.get(record_id)
        if record is None:
            raise NotFoundError("Patient record not found.")
        record.archived_at = datetime.now(UTC)
        await record.save(update_fields=("archived_at", "updated_at"))

    async def delete_account(self, account_id: int) -> None:
        async with self.transaction():
            account = await self.repository.account(account_id, lock=True)
            if account is None:
                raise NotFoundError("Patient account not found.")
            record = await self.repository.linked_record_for_account(account_id, lock=True)
            if record is not None:
                await record.delete()
            await self.auth.delete_patient_account(account)

    async def delete_record(self, record_id: int) -> None:
        async with self.transaction():
            current = await self.repository.get_any(record_id)
            if current is None:
                raise NotFoundError("Patient record not found.")
            account = None
            # Keep the account-before-record lock order shared by linking and deletion.
            if current.account_id is not None:
                account = await self.repository.account(current.account_id, lock=True)
            record = await self.repository.get_any(record_id, lock=True)
            if record is None:
                raise NotFoundError("Patient record not found.")
            if record.account_id != current.account_id or (record.account_id and account is None):
                raise ConflictError("The linked account changed. Reload the record and try again.")
            await record.delete()
            if account is not None:
                await self.auth.delete_patient_account(account)

    async def get_record(self, record_id: int, actor: UserRecord) -> MedicalRecord:
        record = (
            await self.repository.get_any(record_id)
            if actor.role == Role.SUPER_ADMIN
            else await self.repository.get(record_id)
        )
        if record is None:
            raise NotFoundError("Patient record not found.")
        if actor.role == Role.PATIENT and record.account_id != actor.id:
            raise AuthorizationError("You do not have access to this patient record.")
        return record

    async def link_account(self, record_id: int, account_id: int) -> MedicalRecord:
        async with self.transaction():
            user = await self.repository.account(account_id, lock=True)
            record = await self.repository.get(record_id, lock=True)
            if record is None or user is None:
                raise NotFoundError("Patient record or account not found.")
            if record.account_id is not None or user.status != AccountStatus.APPROVED:
                raise ConflictError("Only an approved unlinked patient account can be linked.")
            if await self.repository.linked_record_for_account(account_id):
                raise ConflictError("The patient account is already linked to a medical record.")
            await self.repository.link(record, user)
        return record

    async def own_record(self, user: UserRecord) -> MedicalRecord:
        if user.role != Role.PATIENT:
            raise AuthorizationError("This endpoint is for patient accounts.")
        record = await self.repository.linked_record_for_account(user.id)
        if record is None or record.archived_at is not None:
            raise NotFoundError("No active medical record is linked to this account.")
        return record

    async def booking_record(self, user: UserRecord) -> MedicalRecord:
        if user.role != Role.PATIENT:
            raise AuthorizationError("Patient sign-in is required to book an appointment.")
        async with self.transaction():
            account = await self.repository.account(user.id, lock=True)
            if account is None or not account.active or account.status != AccountStatus.APPROVED:
                raise AuthorizationError("This account cannot book an appointment.")
            record = await self.repository.linked_record_for_account(account.id)
            if record is not None:
                if record.archived_at is not None:
                    raise ConflictError(
                        "The linked medical record is archived. Contact the clinic."
                    )
                return record
            values = {
                "first_name": account.first_name,
                "last_name": account.last_name,
                "mobile": account.mobile,
                "birth_date": account.birth_date,
                "marital_status": account.marital_status,
                "referrer_name": account.referrer_name,
            }
            if await self.repository.duplicate(values):
                raise ConflictError("Contact the clinic to link your existing medical record.")
            return await self.repository.create({**values, "account_id": account.id})

    async def update_profile(self, user: UserRecord, values: dict[str, Any]) -> MedicalRecord:
        record = await self.own_record(user)
        update = {
            key: value.strip() if isinstance(value, str) else value for key, value in values.items()
        }
        fields = ("first_name", "last_name", "marital_status", "referrer_name")
        for field in fields:
            value = update.get(field)
            if value is not None:
                setattr(user, field, value)
                setattr(record, field, value)
        await user.save(update_fields=(*fields, "updated_at"))
        await record.save(update_fields=(*fields, "updated_at"))
        return record

    async def update_account_profile(
        self, account_id: int, values: dict[str, Any]
    ) -> tuple[UserRecord, MedicalRecord | None]:
        values = {
            key: value.strip() if isinstance(value, str) else value for key, value in values.items()
        }
        for field in ("first_name", "last_name"):
            if field in values and not values[field]:
                raise BusinessRuleError("Patient name fields cannot be blank.")
        if not values:
            raise BusinessRuleError("No profile fields were provided.")
        async with self.transaction():
            user = await self.repository.account(account_id, lock=True)
            if user is None:
                raise NotFoundError("Patient account not found.")
            record = await self.repository.linked_record_for_account(account_id)
            if record is not None and record.archived_at is None:
                record_values = {
                    "first_name": record.first_name,
                    "last_name": record.last_name,
                    "birth_date": record.birth_date,
                    "mobile": record.mobile,
                    **values,
                }
                if await self.repository.duplicate(record_values, excluding_id=record.id):
                    raise ConflictError("A matching patient record already exists.")
                await self.repository.update(record, values)
            await self.repository.save_account_profile(user, values)
        return user, record

    async def preferences(self, user: UserRecord) -> PatientNotificationPreference:
        if user.role != Role.PATIENT:
            raise AuthorizationError("Patient sign-in is required.")
        return await self.repository.preferences(user.id)

    async def update_preferences(
        self, user: UserRecord, values: dict[str, object]
    ) -> PatientNotificationPreference:
        row = await self.preferences(user)
        for key, value in values.items():
            setattr(row, key, value)
        await row.save()
        return row

    async def list_accounts(
        self, status: AccountStatus | None, search: str | None, limit: int, offset: int
    ) -> tuple[list[UserRecord], int]:
        return await self.repository.account_list(status, search, limit, offset)

    async def account_history(self, user_id: int):
        if await self.repository.account(user_id) is None:
            raise NotFoundError("Patient account not found.")
        return await self.repository.account_history(user_id)

    async def change_account_status(
        self, account_id: int, status: AccountStatus, actor: UserRecord, reason: str | None
    ) -> UserRecord:
        async with self.transaction():
            user = await self.repository.account(account_id, lock=True)
            if user is None:
                raise NotFoundError("Patient account not found.")
            if status == AccountStatus.REJECTED and not reason:
                raise BusinessRuleError("A rejection reason is required.")
            if user.status == status:
                raise ConflictError("The patient account already has that status.")
            await self.repository.set_account_status(user, status, actor, reason)
        return user

    @staticmethod
    def _normalize_values(values: dict[str, object]) -> dict[str, object]:
        result = {
            key: (value.strip() if isinstance(value, str) else value)
            for key, value in values.items()
        }
        for name in ("first_name", "last_name"):
            if not result.get(name):
                raise BusinessRuleError("Patient name fields cannot be blank.")
        if result.get("mobile"):
            result["mobile"] = normalize_iranian_mobile(str(result["mobile"]))
        return result
