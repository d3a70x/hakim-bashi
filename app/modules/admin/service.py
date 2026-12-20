"""Clinic configuration, staff creation, and operational dashboard workflows."""

from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from app.core.config import Settings
from app.core.exceptions import ConflictError
from app.modules.admin.repository import AdminRepository
from app.modules.appointments.service import AppointmentService
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.auth.security import hash_password
from app.modules.auth.service import normalize_iranian_mobile


class AdminService:
    def __init__(
        self, repository: AdminRepository, settings: Settings, appointments: AppointmentService
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.appointments = appointments
        self.zone = ZoneInfo(settings.clinic_timezone)

    async def settings_record(self):
        return await self.repository.clinic_settings()

    async def update_settings(self, actor: UserRecord, values: dict[str, Any]):
        row = await self.repository.clinic_settings()
        for key, value in values.items():
            if value is not None:
                setattr(row, key, Decimal(value) if key == "consultation_fee" else value)
        row.updated_by_id = actor.id
        await row.save()
        await self.repository.audit(
            actor.id, "CLINIC_SETTINGS_UPDATED", "clinic_settings", "1", {"fields": list(values)}
        )
        return row

    async def dashboard(self):
        today = datetime.now(self.zone).date()
        start = datetime.combine(today, time.min, self.zone).astimezone(UTC)
        tomorrow = start + timedelta(days=1)
        week_end = start + timedelta(days=8)
        counts = await self.repository.dashboard(start, tomorrow, week_end)
        day = today.isoformat()
        availability = await self.appointments.availability_for_gregorian_range(day, 1)
        counts["available_slots_today"] = sum(len(item["slots"]) for item in availability)
        return counts

    async def create_staff(self, actor: UserRecord, values: dict[str, Any]):
        username = str(values["username"]).strip()
        if await UserRecord.filter(username=username).exists():
            raise ConflictError("A staff account already uses this username.")
        role = Role(str(values["role"]))
        password = str(values.pop("password"))
        if values.get("mobile"):
            values["mobile"] = normalize_iranian_mobile(str(values["mobile"]))
        user = await self.repository.create_staff(
            {
                **values,
                "username": username,
                "password_hash": hash_password(password),
                "role": role,
                "status": AccountStatus.APPROVED,
                "active": True,
            }
        )
        await self.repository.audit(
            actor.id, "STAFF_ACCOUNT_CREATED", "user", str(user.id), {"role": role.value}
        )
        return user

    async def staff(self):
        return await self.repository.staff()
