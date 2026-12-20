"""Operator commands for the clinic database."""

import argparse
import asyncio
import getpass
import re
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from app.core.config import Settings
from app.core.logging import configure_logging
from app.infrastructure.database.connection import open_database
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.auth.security import hash_password
from app.modules.clinic.registration import CLINIC_DATABASE_APPS
from app.modules.notifications.sms import create_sms_provider

_INITIAL_PROBLEM_CATEGORIES = (
    "مشکلات کبد",
    "مشکلات معده",
    "مشکلات گوارشی",
    "مشکلات ستون فقرات",
    "مشکلات مفاصل",
    "مشکلات پوستی",
    "سایر موارد",
)


async def _send_reminders() -> int:
    settings = Settings()
    if not settings.database_enabled:
        raise ValueError("Set DATABASE_ENABLED=true and apply clinic migrations first.")
    async with open_database(
        settings, CLINIC_DATABASE_APPS, configure_logging(settings), bind_context=True
    ):
        from app.modules.admin.models import ClinicSettings
        from app.modules.appointments.models import Appointment, AppointmentStatus
        from app.modules.patients.models import PatientNotificationPreference

        clinic = await ClinicSettings.get_or_none(id=1)
        if clinic is None or not clinic.sms_enabled:
            return 0
        now = datetime.now(UTC)
        due_before = now + timedelta(hours=clinic.sms_reminder_hours)
        rows = (
            await Appointment.filter(
                starts_at__gt=now,
                starts_at__lte=due_before,
                reminder_sent_at=None,
                status__in=(AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED),
            )
            .select_related("patient")
            .order_by("starts_at")
        )
        provider = create_sms_provider(settings)
        sent = 0
        for appointment in rows:
            mobile = appointment.patient.mobile
            account_id = appointment.patient.account_id
            preferences = (
                await PatientNotificationPreference.get_or_none(account_id=account_id)
                if account_id is not None
                else None
            )
            if not mobile or (preferences is not None and not preferences.appointment_reminders):
                appointment.reminder_sent_at = now
                await appointment.save(update_fields=("reminder_sent_at",))
                continue
            await provider.send(mobile, "یادآوری: برای نوبت خود با مطب حکیم‌باشی برنامه‌ریزی کنید.")
            appointment.reminder_sent_at = now
            await appointment.save(update_fields=("reminder_sent_at",))
            sent += 1
        return sent


async def _create_initial_admin(
    username: str, first_name: str, last_name: str, mobile: str | None, password: str
) -> int:
    settings = Settings()
    if not settings.database_enabled:
        raise ValueError("Set DATABASE_ENABLED=true and apply clinic migrations first.")
    async with open_database(
        settings, CLINIC_DATABASE_APPS, configure_logging(settings), bind_context=True
    ):
        if await UserRecord.filter(role=Role.SUPER_ADMIN).exists():
            raise ValueError("A super administrator already exists.")
        from app.modules.admin.models import ClinicSettings
        from app.modules.clinical.models import MedicalProblemCategory

        user = await UserRecord.create(
            username=username,
            mobile=mobile,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
            role=Role.SUPER_ADMIN,
            status=AccountStatus.APPROVED,
            active=True,
        )
        await ClinicSettings.get_or_create(id=1)
        for name in _INITIAL_PROBLEM_CATEGORIES:
            await MedicalProblemCategory.get_or_create(name=name)
        return user.id


async def _seed_demo() -> tuple[int, int]:
    settings = Settings()
    if not settings.database_enabled:
        raise ValueError("Set DATABASE_ENABLED=true and apply clinic migrations first.")
    if settings.app_env not in {"development", "testing"}:
        raise ValueError("Demo data can only be seeded when APP_ENV is development or testing.")
    async with open_database(
        settings, CLINIC_DATABASE_APPS, configure_logging(settings), bind_context=True
    ):
        from app.modules.admin.models import ClinicSettings
        from app.modules.clinical.models import MedicalProblemCategory
        from app.modules.patients.models import MedicalRecord
        from app.modules.pharmacy.models import Medication, MedicationCategory

        await ClinicSettings.get_or_create(id=1)
        for name in _INITIAL_PROBLEM_CATEGORIES:
            await MedicalProblemCategory.get_or_create(name=name)
        category, _ = await MedicationCategory.get_or_create(name="نمونه گیاهی")
        await MedicalRecord.get_or_create(
            record_number="HK-DEMO-0001",
            defaults={
                "first_name": "بیمار",
                "last_name": "آزمایشی",
                "mobile": None,
                "marital_status": "unspecified",
            },
        )
        await Medication.get_or_create(
            code="DEMO-TEA-001",
            defaults={
                "name": "محصول گیاهی نمونه",
                "category": category,
                "pharmaceutical_form": "نمونه",
                "unit": "بسته",
                "sale_price": Decimal(120_000),
                "stock_quantity": 0,
                "low_stock_threshold": 0,
                "description": "داده ساختگی برای توسعه؛ توصیه درمانی نیست.",
                "default_dosage": "نمونه",
                "default_frequency": "نمونه",
            },
        )
        return 1, 1


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    create_admin = subparsers.add_parser(
        "create-admin", help="create the first super administrator"
    )
    create_admin.add_argument("--username", required=True)
    subparsers.add_parser("send-reminders", help="send due appointment reminders")
    subparsers.add_parser("seed-demo", help="add fictional development patient and medication data")
    args = parser.parse_args()
    if args.command == "send-reminders":
        try:
            count = asyncio.run(_send_reminders())
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Sent {count} appointment reminders.")
        return
    if args.command == "seed-demo":
        try:
            patients, medications = asyncio.run(_seed_demo())
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Seeded {patients} fictional patient record and {medications} medication.")
        return
    if not sys.stdin.isatty():
        parser.error("create-admin requires an interactive terminal for password entry")
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,80}", args.username):
        parser.error("username must contain 3 to 80 letters, digits, dots, underscores, or hyphens")
    first_name = input("Admin first name: ").strip()
    last_name = input("Admin last name: ").strip()
    if not first_name or not last_name:
        parser.error("Administrator names cannot be blank")
    mobile = input("Admin mobile for password recovery (optional): ").strip() or None
    if mobile is not None:
        from app.modules.auth.service import normalize_iranian_mobile

        try:
            mobile = normalize_iranian_mobile(mobile)
        except ValueError as exc:
            parser.error(str(exc))
    password = getpass.getpass("Admin password (12+ characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12 or len(password) > 200:
        parser.error("Password must contain 12 to 200 characters")
    if password != confirmation:
        parser.error("Password confirmation does not match")
    try:
        user_id = asyncio.run(
            _create_initial_admin(args.username, first_name, last_name, mobile, password)
        )
    except ValueError as exc:
        parser.error(str(exc))
    print(f"Created super administrator {args.username} (id {user_id}).")


if __name__ == "__main__":
    main()
