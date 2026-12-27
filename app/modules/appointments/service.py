"""Schedule availability and transactional appointment workflows."""

from __future__ import annotations

import logging
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Literal
from zoneinfo import ZoneInfo

from app.core.calendars import jalali_date, localize, parse_calendar_date
from app.core.config import Settings
from app.core.exceptions import AuthorizationError, BusinessRuleError, ConflictError, NotFoundError
from app.modules.admin.models import ClinicSettings
from app.modules.appointments.models import (
    Appointment,
    AppointmentStatus,
    BlockedPeriod,
    SchedulePeriod,
    VisitPurpose,
    VisitType,
)
from app.modules.appointments.repository import AppointmentRepository
from app.modules.appointments.scheduling import TimeRange, generate_slots, iranian_weekday
from app.modules.auth.models import Role, UserRecord
from app.modules.notifications.sms import SmsProvider
from app.modules.patients.models import MedicalRecord, PatientNotificationPreference


@dataclass(frozen=True)
class DefaultPeriod:
    starts_at: str = "15:00:00"
    ends_at: str = "21:00:00"
    appointment_minutes: int = 45
    visit_type: VisitType = VisitType.IN_PERSON
    breaks: tuple[dict[str, str], ...] = ()


class AppointmentService:
    def __init__(
        self,
        repository: AppointmentRepository,
        settings: Settings,
        transaction: Callable[[], AbstractAsyncContextManager[object]],
        sms: SmsProvider,
    ) -> None:
        self.repository = repository
        self.settings = settings
        self.transaction = transaction
        self.sms = sms
        self.zone = ZoneInfo(settings.clinic_timezone)

    async def bookable_doctors(self) -> list[UserRecord]:
        return await self.repository.bookable_doctors()

    async def create_period(self, values: dict[str, Any]) -> SchedulePeriod:
        doctor_id = int(values["doctor_id"])
        async with self.transaction():
            if await self.repository.doctor(doctor_id, lock=True) is None:
                raise NotFoundError("Active doctor not found.")
            if await self.repository.overlapping_period(
                doctor_id=doctor_id,
                weekday=values.get("weekday"),
                specific_date=values.get("specific_date"),
                starts_at=values["starts_at"],
                ends_at=values["ends_at"],
            ):
                raise ConflictError("Working periods for this day cannot overlap.")
            return await self.repository.create_period(values)

    async def periods(self, doctor_id: int | None) -> list[SchedulePeriod]:
        return await self.repository.schedule_periods(doctor_id)

    async def delete_period(self, period_id: int, owner_id: int | None) -> None:
        if await self.repository.delete_period(period_id, owner_id) != 1:
            raise NotFoundError("Schedule period not found.")

    async def _periods_for_day(
        self, doctor_id: int, day: date
    ) -> list[SchedulePeriod | DefaultPeriod]:
        weekday = iranian_weekday(day)
        periods = await self.repository.periods_for_day(doctor_id, day, weekday)
        if periods:
            return list(periods)
        return [] if weekday == 6 else [DefaultPeriod()]

    async def closures(self, doctor_id: int | None) -> list[BlockedPeriod]:
        return await self.repository.closures(doctor_id)

    async def delete_closure(self, closure_id: int, owner_id: int | None) -> None:
        if await self.repository.delete_closure(closure_id, owner_id) != 1:
            raise NotFoundError("Closure not found.")

    def closure_range(
        self, day: date, starts_at: time | None = None, ends_at: time | None = None
    ) -> tuple[datetime, datetime]:
        if (starts_at is None) != (ends_at is None):
            raise BusinessRuleError("Set both closure times or neither.")
        if starts_at is None or ends_at is None:
            return self.local_datetime(day), self.local_datetime(day + timedelta(days=1))
        if starts_at.tzinfo or ends_at.tzinfo or ends_at <= starts_at:
            raise BusinessRuleError("Closure times must be local and end after the start.")
        return (
            datetime.combine(day, starts_at, self.zone).astimezone(UTC),
            datetime.combine(day, ends_at, self.zone).astimezone(UTC),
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
        if start is not None and end is not None and start >= end:
            raise BusinessRuleError("The appointment date range is invalid.")
        return await self.repository.list(
            patient_id=patient_id,
            doctor_id=doctor_id,
            status=status,
            start=start,
            end=end,
            limit=limit,
            offset=offset,
            newest_first=newest_first,
        )

    async def get(self, appointment_id: int, actor: UserRecord) -> Appointment:
        appointment = await self.repository.get(appointment_id)
        if appointment is None:
            raise NotFoundError("Appointment not found.")
        if actor.role == Role.PATIENT:
            record = await MedicalRecord.get_or_none(account_id=actor.id)
            if record is None or appointment.patient_id != record.id:
                raise AuthorizationError("You do not have access to this appointment.")
        elif actor.role == Role.DOCTOR and appointment.doctor_id != actor.id:
            raise AuthorizationError("You do not have access to this appointment.")
        return appointment

    def local_datetime(self, day: date) -> datetime:
        return datetime.combine(day, time.min, self.zone).astimezone(UTC)

    async def availability(
        self, doctor_id: int, start_date: str, days: int, calendar: Literal["gregorian", "jalali"]
    ) -> list[dict[str, Any]]:
        if days < 1 or days > 90:
            raise BusinessRuleError("Availability range must be between 1 and 90 days.")
        if await self.repository.doctor(doctor_id) is None:
            raise NotFoundError("Active doctor not found.")
        first_day = parse_calendar_date(start_date, calendar=calendar)
        now = datetime.now(UTC)
        result: list[dict[str, Any]] = []
        for offset in range(days):
            day = first_day + timedelta(days=offset)
            day_start = datetime.combine(day, time.min, self.zone)
            day_end = day_start + timedelta(days=1)
            busy = await self.repository.overlapping_appointments(
                day_start.astimezone(UTC), day_end.astimezone(UTC), doctor_id
            )
            blocks = await self.repository.blocked(
                day_start.astimezone(UTC), day_end.astimezone(UTC), doctor_id
            )
            blocked_ranges = [
                TimeRange(localize(row.starts_at, self.zone), localize(row.ends_at, self.zone))
                for row in blocks
            ]
            occupied = [
                TimeRange(localize(row.starts_at, self.zone), localize(row.ends_at, self.zone))
                for row in busy
            ]
            periods = await self._periods_for_day(doctor_id, day)
            slots = []
            potential = set()
            for period in periods:
                period_start = time.fromisoformat(period.starts_at)
                period_end = time.fromisoformat(period.ends_at)
                breaks = [
                    TimeRange(
                        datetime.combine(day, time.fromisoformat(item["starts_at"]), self.zone),
                        datetime.combine(day, time.fromisoformat(item["ends_at"]), self.zone),
                    )
                    for item in period.breaks
                ]
                for slot in generate_slots(
                    day,
                    period_start,
                    period_end,
                    period.appointment_minutes,
                    breaks,
                    blocked_ranges,
                    timezone=self.zone,
                    now=now,
                ):
                    potential.add(period.visit_type)
                    if any(item.overlaps(slot.start, slot.end) for item in occupied):
                        continue
                    slots.append(
                        {
                            "starts_at": slot.start,
                            "ends_at": slot.end,
                            "visit_type": period.visit_type,
                        }
                    )
            available = {item["visit_type"] for item in slots}
            past = day < now.astimezone(self.zone).date()
            closed = not periods or any(
                item.start <= day_start and item.end >= day_end for item in blocked_ranges
            )
            states = {}
            for visit_type in VisitType:
                if past:
                    state = "PAST"
                elif visit_type in available:
                    state = "AVAILABLE"
                elif visit_type in potential:
                    state = "FULL"
                elif closed:
                    state = "CLOSED"
                else:
                    state = "UNAVAILABLE"
                states[visit_type.value] = state
            result.append(
                {
                    "date_iso": day.isoformat(),
                    "date_jalali": jalali_date(day),
                    "weekday": iranian_weekday(day),
                    "slots": slots,
                    "states": states,
                }
            )
        return result

    async def availability_for_gregorian_range(
        self, start_date: str, days: int
    ) -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for doctor_id in await self.repository.active_doctor_ids():
            result.extend(await self.availability(doctor_id, start_date, days, "gregorian"))
        return result

    async def book(
        self,
        *,
        patient_id: int,
        doctor_id: int,
        starts_at: datetime,
        visit_type: VisitType,
        patient_note: str | None,
        purpose: VisitPurpose | None = None,
        actor: UserRecord,
        manual: bool,
    ) -> Appointment:
        if (
            visit_type == VisitType.IN_PERSON
            and purpose == VisitPurpose.MANUAL_THERAPY
            and not (patient_note or "").strip()
        ):
            raise BusinessRuleError("Manual therapy requires a description.")
        if starts_at.tzinfo is None:
            raise BusinessRuleError("Appointment start time must include a timezone offset.")
        start_local = starts_at.astimezone(self.zone)
        doctor = await self.repository.doctor(doctor_id)
        patient = await MedicalRecord.get_or_none(id=patient_id, archived_at=None)
        if doctor is None or patient is None:
            raise NotFoundError("Active doctor or patient record not found.")
        if doctor.role == Role.CLINIC and not any(
            row.id == doctor_id for row in await self.repository.bookable_doctors()
        ):
            raise ConflictError("Select an available doctor to book this appointment.")
        duration = await self._duration_for(
            doctor_id, start_local.date(), start_local.time().replace(tzinfo=None), visit_type
        )
        end_local = start_local + timedelta(minutes=duration)
        start_utc = start_local.astimezone(UTC)
        end_utc = end_local.astimezone(UTC)
        async with self.transaction():
            doctor = await self.repository.doctor(doctor_id, lock=True)
            if doctor is None:
                raise NotFoundError("Active doctor not found.")
            await self._assert_available(doctor_id, start_local, end_local, visit_type, duration)
            appointment = await self.repository.create(
                {
                    "patient_id": patient_id,
                    "doctor_id": doctor_id,
                    "starts_at": start_utc,
                    "ends_at": end_utc,
                    "visit_type": visit_type,
                    "patient_note": patient_note,
                    "purpose": (purpose or VisitPurpose.EXAMINATION)
                    if visit_type == VisitType.IN_PERSON
                    else None,
                    "created_by_id": actor.id,
                    "status": AppointmentStatus.CONFIRMED if manual else AppointmentStatus.PENDING,
                }
            )
            await self.repository.add_event(
                appointment,
                actor.id,
                "CREATED",
                None,
                appointment.status,
                None,
                start_utc,
                None,
            )
        result = await self.repository.get(appointment.id)
        assert result is not None
        await self._send_patient_notification(
            result,
            "نوبت شما با مطب حکیم‌باشی ثبت شد."
            if not manual
            else "نوبت شما با مطب حکیم‌باشی تأیید شد.",
        )
        return result

    async def change_status(
        self,
        appointment_id: int,
        new_status: AppointmentStatus,
        actor: UserRecord,
        reason: str | None,
    ) -> Appointment:
        async with self.transaction():
            appointment = await self.repository.get(appointment_id, lock=True)
            if appointment is None:
                raise NotFoundError("Appointment not found.")
            allowed = {
                AppointmentStatus.PENDING: {
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.CANCELLED,
                },
                AppointmentStatus.CONFIRMED: {
                    AppointmentStatus.CHECKED_IN,
                    AppointmentStatus.CANCELLED,
                },
                AppointmentStatus.CHECKED_IN: {
                    AppointmentStatus.COMPLETED,
                    AppointmentStatus.NO_SHOW,
                },
            }
            if new_status not in allowed.get(appointment.status, set()):
                raise ConflictError("Appointment status cannot be changed in this state.")
            old = appointment.status
            appointment.status = new_status
            await appointment.save(update_fields=("status", "updated_at"))
            await self.repository.add_event(
                appointment, actor.id, "STATUS_CHANGED", old, new_status, None, None, reason
            )
        result = await self.repository.get(appointment.id)
        assert result is not None
        if new_status == AppointmentStatus.CONFIRMED:
            await self._send_patient_notification(result, "نوبت شما با مطب حکیم‌باشی تأیید شد.")
        elif new_status == AppointmentStatus.CANCELLED:
            await self._send_patient_notification(result, "نوبت شما با مطب حکیم‌باشی لغو شد.")
        return result

    async def reschedule(
        self, appointment_id: int, starts_at: datetime, actor: UserRecord, reason: str | None
    ) -> Appointment:
        appointment = await self.repository.get(appointment_id)
        if appointment is None:
            raise NotFoundError("Appointment not found.")
        if appointment.status not in {AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED}:
            raise ConflictError("Only pending or confirmed appointments can be rescheduled.")
        if actor.role == Role.PATIENT:
            record = await MedicalRecord.get_or_none(account_id=actor.id)
            if record is None or record.id != appointment.patient_id:
                raise AuthorizationError("You do not have access to this appointment.")
            clinic = await ClinicSettings.get_or_none(id=1)
            cutoff_hours = clinic.rescheduling_hours if clinic else 24
            if appointment.starts_at <= datetime.now(UTC) + timedelta(hours=cutoff_hours):
                raise BusinessRuleError("The appointment is inside the clinic rescheduling window.")
        elif actor.role == Role.DOCTOR and appointment.doctor_id != actor.id:
            raise AuthorizationError("You do not have access to this appointment.")
        if starts_at.tzinfo is None:
            raise BusinessRuleError("Appointment start time must include a timezone offset.")
        target = starts_at.astimezone(self.zone)
        duration = int((appointment.ends_at - appointment.starts_at).total_seconds() // 60)
        new_end = target + timedelta(minutes=duration)
        async with self.transaction():
            if await self.repository.doctor(appointment.doctor_id, lock=True) is None:
                raise NotFoundError("Active doctor not found.")
            await self._assert_available(
                appointment.doctor_id,
                target,
                new_end,
                appointment.visit_type,
                duration,
                exclude_id=appointment.id,
            )
            old_start = appointment.starts_at
            appointment.starts_at = target.astimezone(UTC)
            appointment.ends_at = new_end.astimezone(UTC)
            appointment.reminder_sent_at = None
            await appointment.save(
                update_fields=("starts_at", "ends_at", "reminder_sent_at", "updated_at")
            )
            await self.repository.add_event(
                appointment,
                actor.id,
                "RESCHEDULED",
                appointment.status,
                appointment.status,
                old_start,
                appointment.starts_at,
                reason,
            )
        result = await self.repository.get(appointment.id)
        assert result is not None
        await self._send_patient_notification(result, "زمان نوبت شما با مطب حکیم‌باشی تغییر کرد.")
        return result

    async def cancel_patient(
        self, appointment_id: int, actor: UserRecord, reason: str | None
    ) -> Appointment:
        appointment = await self.repository.get(appointment_id)
        if appointment is None:
            raise NotFoundError("Appointment not found.")
        record = await MedicalRecord.get_or_none(account_id=actor.id)
        if record is None or record.id != appointment.patient_id:
            from app.core.exceptions import AuthorizationError

            raise AuthorizationError("You do not have access to this appointment.")
        clinic = await ClinicSettings.get_or_none(id=1)
        cutoff_hours = clinic.cancellation_hours if clinic else 24
        if appointment.starts_at <= datetime.now(UTC) + timedelta(hours=cutoff_hours):
            raise BusinessRuleError("The appointment is inside the clinic cancellation window.")
        return await self.change_status(appointment_id, AppointmentStatus.CANCELLED, actor, reason)

    async def reschedule_patient(
        self, appointment_id: int, starts_at: datetime, actor: UserRecord, reason: str | None
    ) -> Appointment:
        return await self.reschedule(appointment_id, starts_at, actor, reason)

    async def close_day(
        self,
        day: date,
        doctor_id: int | None,
        appointment_ids: list[int],
        reason: str,
        starts_at: time | None = None,
        ends_at: time | None = None,
    ) -> list[Appointment]:
        start, end = self.closure_range(day, starts_at, ends_at)
        async with self.transaction():
            if doctor_id is not None and await self.repository.doctor(doctor_id) is None:
                raise NotFoundError("Active doctor not found.")
            await self.repository.lock_doctors(doctor_id)
            conflicts = await self.repository.appointments_for_day(start, end, doctor_id)
            expected_ids = {row.id for row in conflicts}
            if expected_ids and set(appointment_ids) != expected_ids:
                raise ConflictError(
                    "Appointments conflict with this closure. Resubmit with the complete appointment_ids list to cancel them."
                )
            if not expected_ids and appointment_ids:
                raise BusinessRuleError(
                    "appointment_ids must be empty when no appointments conflict."
                )
            for appointment in conflicts:
                old = appointment.status
                appointment.status = AppointmentStatus.CANCELLED
                await appointment.save(update_fields=("status", "updated_at"))
                await self.repository.add_event(
                    appointment,
                    None,
                    "CANCELLED_BY_CLOSURE",
                    old,
                    AppointmentStatus.CANCELLED,
                    None,
                    None,
                    reason,
                )
            await self.repository.add_blocked(doctor_id, start, end, reason)
        for appointment in conflicts:
            await self._send_patient_notification(
                appointment, "نوبت شما با مطب حکیم‌باشی به‌دلیل تعطیلی لغو شد."
            )
        return conflicts

    async def close_day_conflicts(
        self,
        day: date,
        doctor_id: int | None,
        starts_at: time | None = None,
        ends_at: time | None = None,
    ) -> list[Appointment]:
        start, end = self.closure_range(day, starts_at, ends_at)
        return await self.repository.appointments_for_day(start, end, doctor_id)

    async def _duration_for(
        self, doctor_id: int, day: date, start: time, visit_type: VisitType
    ) -> int:
        periods = await self._periods_for_day(doctor_id, day)
        for period in periods:
            period_start = time.fromisoformat(period.starts_at)
            period_end = time.fromisoformat(period.ends_at)
            if (
                period.visit_type == visit_type
                and start.second == 0
                and start.microsecond == 0
                and period_start <= start < period_end
                and start.hour * 60 + start.minute + period.appointment_minutes
                <= period_end.hour * 60 + period_end.minute
                and (
                    start.hour * 60 + start.minute - (period_start.hour * 60 + period_start.minute)
                )
                % period.appointment_minutes
                == 0
            ):
                return period.appointment_minutes
        raise BusinessRuleError("The requested time is not an available appointment slot.")

    async def _assert_available(
        self,
        doctor_id: int,
        start: datetime,
        end: datetime,
        visit_type: VisitType,
        duration: int,
        *,
        exclude_id: int | None = None,
    ) -> None:
        if start <= datetime.now(self.zone):
            raise BusinessRuleError("Past appointment slots cannot be booked.")
        expected = await self._duration_for(
            doctor_id, start.date(), start.time().replace(tzinfo=None), visit_type
        )
        if expected != duration:
            raise BusinessRuleError("Appointment duration does not match the working schedule.")
        if exclude_id is not None:
            conflicts = (
                await Appointment.filter(
                    doctor_id=doctor_id,
                    starts_at__lt=end.astimezone(UTC),
                    ends_at__gt=start.astimezone(UTC),
                    status__in=(
                        AppointmentStatus.PENDING,
                        AppointmentStatus.CONFIRMED,
                        AppointmentStatus.CHECKED_IN,
                    ),
                )
                .exclude(id=exclude_id)
                .exists()
            )
        else:
            conflicts = await Appointment.filter(
                doctor_id=doctor_id,
                starts_at__lt=end.astimezone(UTC),
                ends_at__gt=start.astimezone(UTC),
                status__in=(
                    AppointmentStatus.PENDING,
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.CHECKED_IN,
                ),
            ).exists()
        blocked = await self.repository.blocked(
            start.astimezone(UTC), end.astimezone(UTC), doctor_id
        )
        if conflicts or blocked:
            raise ConflictError("The appointment time is no longer available.")
        period = next(
            (
                row
                for row in await self._periods_for_day(doctor_id, start.date())
                if row.visit_type == visit_type
                and time.fromisoformat(row.starts_at) <= start.time().replace(tzinfo=None)
                and end.time().replace(tzinfo=None) <= time.fromisoformat(row.ends_at)
            ),
            None,
        )
        if period:
            for item in period.breaks:
                break_start = datetime.combine(
                    start.date(), time.fromisoformat(item["starts_at"]), self.zone
                )
                break_end = datetime.combine(
                    start.date(), time.fromisoformat(item["ends_at"]), self.zone
                )
                if break_start < end and start < break_end:
                    raise BusinessRuleError("The requested time overlaps a working break.")

    async def _send_patient_notification(self, appointment: Appointment, message: str) -> None:
        clinic = await ClinicSettings.get_or_none(id=1)
        mobile = appointment.patient.mobile
        if clinic is None or not clinic.sms_enabled or not mobile:
            return
        account_id = appointment.patient.account_id
        if account_id is not None:
            preferences = await PatientNotificationPreference.get_or_none(account_id=account_id)
            if preferences is not None and not preferences.appointment_reminders:
                return
        try:
            await self.sms.send(mobile, message)
        except Exception:
            logging.getLogger("app").warning("Appointment SMS delivery failed")
