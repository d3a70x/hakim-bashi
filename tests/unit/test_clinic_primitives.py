"""Pure calendar, money, scheduling, password, and document checks."""

from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from pydantic import SecretStr, ValidationError

from app.core.calendars import jalali_date, normalize_digits, parse_api_date, parse_calendar_date
from app.core.config import Settings
from app.core.exceptions import BusinessRuleError
from app.modules.appointments.scheduling import TimeRange, generate_slots, iranian_weekday
from app.modules.auth.security import (
    create_access_token,
    hash_password,
    verify_access_token,
    verify_password,
)
from app.modules.billing.money import invoice_total, payment_status
from app.modules.documents.render import invoice_pdf, prescription_pdf


def test_jalali_round_trip_and_persian_digit_normalization() -> None:
    persian_date = "\u06f1\u06f4\u06f0\u06f5-\u06f0\u06f1-\u06f0\u06f1"
    assert normalize_digits(persian_date) == "1405-01-01"
    day = parse_calendar_date(persian_date, calendar="jalali")
    assert day == date(2026, 3, 21)
    assert jalali_date(day) == "1405-01-01"
    assert parse_api_date(persian_date) == day
    assert parse_calendar_date("1399-12-30", calendar="jalali") == date(2021, 3, 20)


def test_iranian_weekday_and_slot_boundaries() -> None:
    assert iranian_weekday(date(2026, 12, 19)) == 0  # Saturday
    zone = ZoneInfo("Asia/Tehran")
    day = date(2026, 12, 21)
    slots = generate_slots(
        day,
        time(9),
        time(11),
        30,
        [
            TimeRange(
                datetime(2026, 12, 21, 10, tzinfo=zone), datetime(2026, 12, 21, 10, 30, tzinfo=zone)
            )
        ],
        [],
        timezone=zone,
        now=datetime(2026, 12, 21, 8, tzinfo=zone),
    )
    assert [slot.start.hour * 60 + slot.start.minute for slot in slots] == [540, 570, 630]


@pytest.mark.db
def test_schedule_rejects_overlapping_breaks_and_accepts_jalali_override() -> None:
    from app.modules.appointments.schemas import SchedulePeriodWrite

    with pytest.raises(ValidationError):
        SchedulePeriodWrite.model_validate(
            {
                "doctor_id": 1,
                "weekday": 0,
                "starts_at": "09:00",
                "ends_at": "12:00",
                "breaks": [
                    {"starts_at": "10:00", "ends_at": "10:30"},
                    {"starts_at": "10:15", "ends_at": "10:45"},
                ],
            }
        )
    row = SchedulePeriodWrite.model_validate(
        {
            "doctor_id": 1,
            "specific_date": "\u06f1\u06f4\u06f0\u06f5-\u06f0\u06f1-\u06f0\u06f1",
            "starts_at": "09:00",
            "ends_at": "12:00",
        }
    )
    assert row.specific_date == date(2026, 3, 21)


def test_money_uses_whole_toman_and_rejects_invalid_discount() -> None:
    assert invoice_total(Decimal(1000), Decimal(250), Decimal(250)) == Decimal(1000)
    assert payment_status(Decimal(1000), Decimal(500)) == "PARTIALLY_PAID"
    with pytest.raises(BusinessRuleError):
        invoice_total(Decimal(1000), Decimal(250), Decimal(1251))


def test_password_and_access_token_primitives() -> None:
    password_hash = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", password_hash)
    assert not verify_password("wrong-password", password_hash)
    settings = Settings(
        app_env="testing",
        auth_token_secret=SecretStr("test-secret-with-more-than-thirty-two-characters"),
    )
    token = create_access_token(17, "PATIENT", settings)
    claims = verify_access_token(token, settings)
    assert claims["sub"] == "17"
    assert claims["role"] == "PATIENT"


def test_persian_documents_generate_pdf_bytes() -> None:
    prescription = prescription_pdf(
        clinic_name="مطب طب سنتی حکیم باشی",
        clinic_phone="021-00000000",
        clinic_address="تهران",
        paper_size="A5",
        patient_name="بیمار آزمایشی",
        record_number="HK-1405-0001",
        doctor_name="پزشک آزمایشی",
        issued_on=date(2026, 3, 21),
        prescription_number="RX-TEST",
        notes="راهنمای مصرف",
        items=[
            {
                "medication_name": "گیاه آزمایشی",
                "quantity": 1,
                "dosage": "روزانه",
                "frequency": "روزی یک بار",
            }
        ],
        recommendations=[{"category": "dietary", "text": "آب کافی"}],
    )
    invoice = invoice_pdf(
        clinic_name="مطب طب سنتی حکیم باشی",
        clinic_phone=None,
        clinic_address=None,
        paper_size="A4",
        patient_name="بیمار آزمایشی",
        record_number="HK-1405-0001",
        invoice_number="IN-TEST",
        issued_on=date(2026, 3, 21),
        items=[
            {"medication_name": "گیاه آزمایشی", "quantity": 1, "unit_price": 500, "line_total": 500}
        ],
        consultation_fee=1000,
        medication_subtotal=500,
        discount=100,
        total=1400,
        paid=1400,
        status="PAID",
    )
    assert prescription.startswith(b"%PDF-") and len(prescription) > 4000
    assert invoice.startswith(b"%PDF-") and len(invoice) > 4000
