"""Tortoise persistence for schedules and appointment lifecycle events."""

from datetime import datetime, time
from typing import Any

from tortoise.expressions import Q

from app.modules.appointments.models import (
    Appointment,
    AppointmentEvent,
    AppointmentStatus,
    BlockedPeriod,
    SchedulePeriod,
)
from app.modules.auth.models import UserRecord


class AppointmentRepository:
    async def bookable_doctors(self) -> list[UserRecord]:
        doctors = await UserRecord.filter(role="DOCTOR", active=True, status="APPROVED").order_by(
            "last_name", "first_name", "id"
        )
        if doctors:
            return doctors
        return await UserRecord.filter(role="CLINIC", active=True, status="APPROVED").order_by("id")

    async def doctor(self, doctor_id: int, *, lock: bool = False) -> UserRecord | None:
        query = UserRecord.filter(
            id=doctor_id, role__in=("DOCTOR", "CLINIC"), active=True, status="APPROVED"
        )
        if lock:
            return await query.select_for_update().first()
        return await query.first()

    async def lock_doctors(self, doctor_id: int | None) -> None:
        query = UserRecord.filter(
            role__in=("DOCTOR", "CLINIC"), active=True, status="APPROVED"
        ).order_by("id")
        if doctor_id is not None:
            query = query.filter(id=doctor_id)
        await query.select_for_update().values_list("id", flat=True)

    async def overlapping_period(
        self, *, doctor_id: int, weekday: int | None, specific_date, starts_at: time, ends_at: time
    ) -> bool:
        return await SchedulePeriod.filter(
            doctor_id=doctor_id,
            weekday=weekday,
            specific_date=specific_date,
            active=True,
            starts_at__lt=ends_at.isoformat(timespec="seconds"),
            ends_at__gt=starts_at.isoformat(timespec="seconds"),
        ).exists()

    async def active_doctor_ids(self) -> list[int]:
        return [row.id for row in await self.bookable_doctors()]

    async def periods_for_day(self, doctor_id: int, day, weekday: int) -> list[SchedulePeriod]:
        overrides = await SchedulePeriod.filter(
            doctor_id=doctor_id, specific_date=day, active=True
        ).order_by("starts_at")
        if overrides:
            return overrides
        return await SchedulePeriod.filter(
            doctor_id=doctor_id, weekday=weekday, active=True
        ).order_by("starts_at")

    async def schedule_periods(self, doctor_id: int | None) -> list[SchedulePeriod]:
        query = SchedulePeriod.all().order_by("specific_date", "weekday", "starts_at")
        if doctor_id is not None:
            query = query.filter(doctor_id=doctor_id)
        return await query

    async def create_period(self, values: dict[str, Any]) -> SchedulePeriod:
        values["starts_at"] = values["starts_at"].isoformat(timespec="seconds")
        values["ends_at"] = values["ends_at"].isoformat(timespec="seconds")
        return await SchedulePeriod.create(**values)

    async def delete_period(self, period_id: int, owner_id: int | None) -> int:
        query = SchedulePeriod.filter(id=period_id)
        if owner_id is not None:
            query = query.filter(doctor_id=owner_id)
        return await query.delete()

    async def blocked(self, start: datetime, end: datetime, doctor_id: int) -> list[BlockedPeriod]:
        return (
            await BlockedPeriod.filter(starts_at__lt=end, ends_at__gt=start)
            .filter(Q(doctor_id=doctor_id) | Q(doctor_id=None))
            .order_by("starts_at")
        )

    async def add_blocked(
        self, doctor_id: int | None, start: datetime, end: datetime, reason: str
    ) -> BlockedPeriod:
        return await BlockedPeriod.create(
            doctor_id=doctor_id, starts_at=start, ends_at=end, reason=reason
        )

    async def closures(self, doctor_id: int | None) -> list[BlockedPeriod]:
        query = BlockedPeriod.all()
        if doctor_id is not None:
            query = query.filter(Q(doctor_id=doctor_id) | Q(doctor_id=None))
        return await query.order_by("-starts_at").limit(200)

    async def delete_closure(self, closure_id: int, owner_id: int | None) -> int:
        query = BlockedPeriod.filter(id=closure_id)
        if owner_id is not None:
            query = query.filter(doctor_id=owner_id)
        return await query.delete()

    async def overlapping_appointments(
        self, start: datetime, end: datetime, doctor_id: int | None
    ) -> list[Appointment]:
        query = Appointment.filter(
            starts_at__lt=end,
            ends_at__gt=start,
            status__in=(
                AppointmentStatus.PENDING,
                AppointmentStatus.CONFIRMED,
                AppointmentStatus.CHECKED_IN,
            ),
        ).select_related("patient", "doctor")
        if doctor_id is not None:
            query = query.filter(doctor_id=doctor_id)
        return await query.order_by("starts_at")

    async def appointments_for_day(
        self, day_start: datetime, day_end: datetime, doctor_id: int | None
    ) -> list[Appointment]:
        return await self.overlapping_appointments(day_start, day_end, doctor_id)

    async def create(self, values: dict[str, Any]) -> Appointment:
        return await Appointment.create(**values)

    async def get(self, appointment_id: int, *, lock: bool = False) -> Appointment | None:
        query = Appointment.filter(id=appointment_id).select_related("patient", "doctor")
        return (
            await query.select_for_update(of=(Appointment._meta.db_table,)).first()
            if lock
            else await query.first()
        )

    async def list(
        self,
        *,
        patient_id: int | None,
        doctor_id: int | None,
        status: AppointmentStatus | None,
        start: datetime | None,
        end: datetime | None,
        limit: int,
        offset: int,
        newest_first: bool = False,
    ) -> tuple[list[Appointment], int]:
        query = Appointment.all().select_related("patient", "doctor")
        if patient_id is not None:
            query = query.filter(patient_id=patient_id)
        if doctor_id is not None:
            query = query.filter(doctor_id=doctor_id)
        if status is not None:
            query = query.filter(status=status)
        if start is not None:
            query = query.filter(starts_at__gte=start)
        if end is not None:
            query = query.filter(starts_at__lt=end)
        total = await query.count()
        ordering = ("-created_at", "-id") if newest_first else ("starts_at", "id")
        rows = await query.order_by(*ordering).offset(offset).limit(limit)
        return rows, total

    async def add_event(
        self,
        appointment: Appointment,
        actor_id: int | None,
        event: str,
        old_status: AppointmentStatus | None,
        new_status: AppointmentStatus | None,
        old_start: datetime | None,
        new_start: datetime | None,
        reason: str | None,
    ) -> None:
        await AppointmentEvent.create(
            appointment=appointment,
            actor_id=actor_id,
            event=event,
            old_status=old_status,
            new_status=new_status,
            old_starts_at=old_start,
            new_starts_at=new_start,
            reason=reason,
        )
