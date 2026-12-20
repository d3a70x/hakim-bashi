"""Tortoise queries for clinic settings, dashboard counts, staff, and audit events."""

from datetime import datetime
from typing import Any

from tortoise.expressions import F

from app.modules.admin.models import AuditEvent, ClinicSettings
from app.modules.appointments.models import Appointment, AppointmentStatus
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.billing.models import Payment, PaymentKind
from app.modules.patients.models import MedicalRecord
from app.modules.pharmacy.models import Medication


class AdminRepository:
    async def clinic_settings(self) -> ClinicSettings:
        row, _ = await ClinicSettings.get_or_create(id=1)
        return row

    async def dashboard(self, today_start: datetime, tomorrow: datetime, week_end: datetime):
        today = Appointment.filter(starts_at__gte=today_start, starts_at__lt=tomorrow)
        payments = await Payment.filter(
            created_at__gte=today_start,
            created_at__lt=tomorrow,
            kind=PaymentKind.PAYMENT,
        )
        return {
            "today_appointments": await today.count(),
            "upcoming_appointments": await Appointment.filter(
                starts_at__gte=tomorrow,
                starts_at__lt=week_end,
                status__in=(AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED),
            ).count(),
            "total_patients": await MedicalRecord.filter(archived_at=None).count(),
            "new_medical_records_today": await MedicalRecord.filter(
                created_at__gte=today_start, created_at__lt=tomorrow
            ).count(),
            "pending_registrations": await UserRecord.filter(
                role=Role.PATIENT, status=AccountStatus.PENDING
            ).count(),
            "completed_visits_today": await today.filter(
                status=AppointmentStatus.COMPLETED
            ).count(),
            "cancelled_appointments_today": await today.filter(
                status=AppointmentStatus.CANCELLED
            ).count(),
            "payments_received_today": sum((int(item.amount) for item in payments), 0),
            "low_stock_medications": await Medication.filter(
                active=True, stock_quantity__lte=F("low_stock_threshold")
            ).count(),
        }

    async def active_doctor_ids(self) -> list[int]:
        rows = (
            await UserRecord.filter(role=Role.DOCTOR, active=True, status=AccountStatus.APPROVED)
            .order_by("id")
            .values("id")
        )
        return [int(row["id"]) for row in rows]

    async def create_staff(self, values: dict[str, Any]) -> UserRecord:
        return await UserRecord.create(**values)

    async def staff(self) -> list[UserRecord]:
        return await UserRecord.filter(
            role__in=(Role.SUPER_ADMIN, Role.DOCTOR, Role.RECEPTIONIST)
        ).order_by("role", "last_name")

    async def audit(
        self,
        actor_id: int,
        action: str,
        target_type: str,
        target_id: str,
        detail: dict[str, object],
    ):
        await AuditEvent.create(
            actor_id=actor_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            detail=detail,
        )

    async def audit_events(self, limit: int):
        return await AuditEvent.all().select_related("actor").order_by("-created_at").limit(limit)
