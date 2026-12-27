"""Database access for patient records and account review."""

from __future__ import annotations

from datetime import UTC, date, datetime
from secrets import token_hex
from typing import Any

from persiantools.jdatetime import JalaliDate
from tortoise.expressions import Q

from app.modules.auth.models import AccountStatus, AccountStatusEvent, Role, UserRecord
from app.modules.patients.models import MedicalRecord, PatientNotificationPreference


class PatientRepository:
    async def create(self, values: dict[str, Any]) -> MedicalRecord:
        jalali_year = JalaliDate.to_jalali(datetime.now(UTC).date()).year
        record = await MedicalRecord.create(record_number=f"TEMP-{token_hex(4).upper()}", **values)
        record.record_number = f"HK-{jalali_year}-{record.id:04d}"
        await record.save(update_fields=("record_number",))
        return record

    async def get(self, record_id: int, *, lock: bool = False) -> MedicalRecord | None:
        query = MedicalRecord.filter(id=record_id, archived_at=None)
        return await query.select_for_update().first() if lock else await query.first()

    async def get_any(self, record_id: int) -> MedicalRecord | None:
        return await MedicalRecord.get_or_none(id=record_id).select_related("account")

    async def list(
        self, *, search: str | None, archived: bool, limit: int, offset: int
    ) -> tuple[list[MedicalRecord], int]:
        query = MedicalRecord.all().select_related("account")
        query = query.filter(archived_at__isnull=not archived)
        for term in (search or "").split():
            query = query.filter(
                Q(first_name__icontains=term)
                | Q(last_name__icontains=term)
                | Q(mobile__icontains=term)
                | Q(record_number__icontains=term)
            )
        total = await query.count()
        rows = await query.order_by("-created_at").offset(offset).limit(limit)
        return rows, total

    async def update(self, record: MedicalRecord, values: dict[str, Any]) -> MedicalRecord:
        for name, value in values.items():
            setattr(record, name, value)
        await record.save()
        return record

    async def duplicate(
        self, values: dict[str, object], *, excluding_id: int | None = None
    ) -> bool:
        if values.get("birth_date") is None or values.get("mobile") is None:
            return False
        query = MedicalRecord.filter(
            first_name__iexact=str(values["first_name"]),
            last_name__iexact=str(values["last_name"]),
            birth_date=values["birth_date"],
            mobile=values["mobile"],
            archived_at=None,
        )
        if excluding_id is not None:
            query = query.exclude(id=excluding_id)
        return await query.exists()

    async def user(self, account_id: int, *, lock: bool = False) -> UserRecord | None:
        query = UserRecord.filter(id=account_id, role=Role.PATIENT)
        return await query.select_for_update().first() if lock else await query.first()

    async def link(self, record: MedicalRecord, user: UserRecord) -> None:
        record.account_id = user.id
        await record.save(update_fields=("account_id", "updated_at"))

    async def set_account_status(
        self, user: UserRecord, new_status: AccountStatus, actor: UserRecord, reason: str | None
    ) -> None:
        old_status = user.status
        user.status = new_status
        user.active = new_status != AccountStatus.SUSPENDED
        user.rejection_reason = (  # pyright: ignore[reportAttributeAccessIssue]
            reason if new_status == AccountStatus.REJECTED else None
        )
        await user.save(update_fields=("status", "active", "rejection_reason", "updated_at"))
        await AccountStatusEvent.create(
            account=user, actor=actor, old_status=old_status, new_status=new_status, reason=reason
        )

    async def account(self, user_id: int, *, lock: bool = False) -> UserRecord | None:
        query = UserRecord.filter(id=user_id, role=Role.PATIENT)
        return await query.select_for_update().first() if lock else await query.first()

    async def save_account_profile(self, user: UserRecord, values: dict[str, Any]) -> None:
        for field, value in values.items():
            setattr(user, field, value)
        await user.save(update_fields=(*values.keys(), "updated_at"))

    async def account_list(
        self, status: AccountStatus | None, search: str | None, limit: int, offset: int
    ) -> tuple[list[UserRecord], int]:
        query = UserRecord.filter(role=Role.PATIENT).select_related("medical_record")
        if status:
            query = query.filter(status=status)
        for term in (search or "").split():
            query = query.filter(
                Q(first_name__icontains=term)
                | Q(last_name__icontains=term)
                | Q(mobile__icontains=term)
                | Q(medical_record__record_number__icontains=term)
            )
        total = await query.count()
        rows = await query.order_by("-created_at").offset(offset).limit(limit)
        return rows, total

    async def account_history(self, user_id: int) -> list[AccountStatusEvent]:
        return (
            await AccountStatusEvent.filter(account_id=user_id)
            .select_related("actor")
            .order_by("created_at")
        )

    async def linked_record_for_account(self, user_id: int) -> MedicalRecord | None:
        return await MedicalRecord.get_or_none(account_id=user_id)

    async def preferences(self, account_id: int) -> PatientNotificationPreference:
        row, _ = await PatientNotificationPreference.get_or_create(account_id=account_id)
        return row


def age_on(birth_date: date | None, today: date | None = None) -> int | None:
    if birth_date is None:
        return None
    today = today or date.today()
    return (
        today.year
        - birth_date.year
        - ((today.month, today.day) < (birth_date.month, birth_date.day))
    )
