"""Exercise the clinic API against migrated storage without patient fixtures."""

import os
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from persiantools.jdatetime import JalaliDate
from pydantic import SecretStr

from app.core.config import Settings
from app.factory import create_app
from app.modules.auth.security import hash_password
from tests.helpers import running_client

pytestmark = pytest.mark.db


@pytest.mark.asyncio
async def test_admin_can_edit_archived_record(clinic_database: tuple[Settings, Path]) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        login = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        body = {"first_name": "بیمار", "last_name": "نمونه"}
        created = await client.post("/api/v1/patients", headers=headers, json=body)
        path = f"/api/v1/patients/{created.json()['id']}"
        assert (await client.delete(path, headers=headers)).status_code == 204
        assert (await client.get(path, headers=headers)).json()["archived_at"]
        edited = await client.put(path, headers=headers, json={**body, "last_name": "ویرایش"})
        assert edited.status_code == 200
        assert edited.json()["last_name"] == "ویرایش"
        assert edited.json()["archived_at"]
        exam = await client.post(
            "/api/v1/examinations",
            headers=headers,
            json={
                "patient_id": created.json()["id"],
                "visit_type": "IN_PERSON",
                "visit_at": datetime.now(UTC).isoformat(),
            },
        )
        assert exam.status_code == 404


@pytest.mark.asyncio
async def test_patient_books_clinic_calendar_without_a_named_doctor(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        admin = await client.post(
            "/api/v1/auth/admin/login",
            json={
                "username": "rootadmin",
                "password": "test-admin-password-2026",
            },
        )
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        assert (
            await client.post(
                "/api/v1/auth/patients/register/request", json={"mobile": "09123456789"}
            )
        ).status_code == 202
        assert (
            await client.post(
                "/api/v1/auth/patients/register",
                json={
                    "first_name": "بیمار",
                    "last_name": "رزرو",
                    "mobile": "09123456789",
                    "password": "test",
                    "password_confirmation": "test",
                    "code": "999999",
                },
            )
        ).status_code == 401
        registration = await client.post(
            "/api/v1/auth/patients/register",
            json={
                "first_name": "بیمار",
                "last_name": "رزرو",
                "mobile": "09123456789",
                "password": "patient-test-password-2026",
                "password_confirmation": "patient-test-password-2026",
                "code": "123456",
            },
        )
        assert registration.status_code == 201, registration.text
        account_id = registration.json()["user"]["id"]
        approved = await client.post(
            f"/api/v1/patients/accounts/{account_id}/approve", headers=admin_headers
        )
        assert approved.status_code == 200
        login = await client.post(
            "/api/v1/auth/patients/login",
            json={
                "mobile": "09123456789",
                "password": "patient-test-password-2026",
            },
        )
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        doctors = await client.get("/api/v1/appointments/doctors")
        assert len(doctors.json()) == 1
        clinic_id = doctors.json()[0]["id"]
        zone = ZoneInfo("Asia/Tehran")
        today = datetime.now(zone).date()
        saturday = today + timedelta(days=(5 - today.weekday()) % 7 or 7)
        available = await client.get(
            "/api/v1/appointments/availability",
            params={
                "doctor_id": clinic_id,
                "start_date": saturday.isoformat(),
                "calendar": "gregorian",
                "days": 1,
            },
        )
        assert available.status_code == 200, available.text
        slots = available.json()["days"][0]["slots"]
        assert len(slots) == 8
        body = {
            "doctor_id": clinic_id,
            "starts_at": slots[0]["starts_at"],
            "visit_type": "IN_PERSON",
            "purpose": "MANUAL_THERAPY",
        }
        missing_description = await client.post(
            "/api/v1/appointments/me", headers=headers, json=body
        )
        assert missing_description.status_code == 422
        body["patient_note"] = "درخواست ماساژ"
        booked = await client.post("/api/v1/appointments/me", headers=headers, json=body)
        assert booked.status_code == 201, booked.text
        assert booked.json()["doctor_name"] == "نوبت عمومی مطب"
        assert booked.json()["purpose"] == "MANUAL_THERAPY"
        assert booked.json()["patient_note"] == "درخواست ماساژ"
        detail = await client.get(
            f"/api/v1/appointments/{booked.json()['id']}", headers=admin_headers
        )
        assert detail.status_code == 200, detail.text
        assert detail.json()["purpose"] == "MANUAL_THERAPY"
        assert (
            await client.post("/api/v1/appointments/me", headers=headers, json=body)
        ).status_code == 409
        later = await client.post(
            "/api/v1/appointments/me",
            headers=headers,
            json={
                "doctor_id": clinic_id,
                "starts_at": slots[1]["starts_at"],
                "visit_type": "IN_PERSON",
            },
        )
        assert later.status_code == 201, later.text
        listing = await client.get(
            "/api/v1/appointments", headers=admin_headers, params={"limit": 2}
        )
        assert listing.status_code == 200
        assert [row["id"] for row in listing.json()["items"]] == [
            later.json()["id"],
            booked.json()["id"],
        ]
        confirmed = await client.post(
            f"/api/v1/appointments/{booked.json()['id']}/confirm", headers=admin_headers
        )
        assert confirmed.status_code == 200, confirmed.text
        assert confirmed.json()["status"] == "CONFIRMED"
        profile = await client.get("/api/v1/patients/me/profile", headers=headers)
        assert profile.status_code == 200, profile.text
        assert profile.json()["id"] == booked.json()["patient_id"]
        updated = await client.patch(
            f"/api/v1/patients/accounts/{account_id}/profile",
            headers=admin_headers,
            json={"first_name": "نام تازه", "referrer_name": "معرف آزمایشی"},
        )
        assert updated.status_code == 200, updated.text
        assert updated.json()["first_name"] == "نام تازه"
        linked = await client.get("/api/v1/patients/me/profile", headers=headers)
        assert linked.json()["first_name"] == "نام تازه"
        account_path = f"/api/v1/patients/accounts/{account_id}"
        record_path = f"/api/v1/patients/{profile.json()['id']}"
        assert (await client.delete(account_path, headers=headers)).status_code == 403
        assert (await client.delete(f"{record_path}/permanent", headers=headers)).status_code == 403
        assert (
            await client.post("/api/v1/auth/recovery/request", json={"mobile": "09123456789"})
        ).status_code == 202
        assert (
            await client.post(
                "/api/v1/auth/mobile-change/request",
                headers=headers,
                json={"mobile": "09123456780"},
            )
        ).status_code == 202
        deleted = await client.delete(account_path, headers=admin_headers)
        assert deleted.status_code == 204, deleted.text
        assert (await client.get(record_path, headers=admin_headers)).status_code == 404
        assert (
            await client.get(f"/api/v1/appointments/{booked.json()['id']}", headers=admin_headers)
        ).status_code == 404
        assert (await client.get("/api/v1/patients/me/profile", headers=headers)).status_code == 401
        assert (
            await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": login.json()["refresh_token"]}
            )
        ).status_code == 401
        assert (
            await client.get(f"{account_path}/history", headers=admin_headers)
        ).status_code == 404
        with sqlite3.connect(clinic_database[1]) as db:
            assert db.execute("SELECT COUNT(*) FROM otp_challenges").fetchone() == (0,)
            assert db.execute("SELECT COUNT(*) FROM appointment_events").fetchone() == (0,)


@pytest.mark.asyncio
async def test_default_hours_and_timed_closure(clinic_database: tuple[Settings, Path]) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        login = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        doctor = await client.post(
            "/api/v1/admin/staff",
            headers=headers,
            json={
                "username": "default.doctor",
                "first_name": "پزشک",
                "last_name": "آزمون",
                "role": "DOCTOR",
                "password": "doctor-test-password-2026",
            },
        )
        assert doctor.status_code == 201, doctor.text
        doctor_id = doctor.json()["id"]
        patient = await client.post(
            "/api/v1/patients", headers=headers, json={"first_name": "بیمار", "last_name": "آزمون"}
        )
        assert patient.status_code == 201, patient.text
        zone = ZoneInfo("Asia/Tehran")
        today = datetime.now(zone).date()
        saturday = today + timedelta(days=(5 - today.weekday()) % 7 or 7)
        friday = saturday + timedelta(days=6)

        async def availability(day):
            response = await client.get(
                "/api/v1/appointments/availability",
                params={
                    "doctor_id": doctor_id,
                    "start_date": day.isoformat(),
                    "calendar": "gregorian",
                    "days": 1,
                },
            )
            assert response.status_code == 200, response.text
            return response.json()["days"][0]["slots"]

        slots = await availability(saturday)
        assert len(slots) == 8
        assert datetime.fromisoformat(slots[0]["starts_at"]).astimezone(zone).time() == time(15)
        assert datetime.fromisoformat(slots[-1]["ends_at"]).astimezone(zone).time() == time(21)
        assert await availability(friday) == []
        booking = {
            "doctor_id": doctor_id,
            "patient_id": patient.json()["id"],
            "starts_at": slots[2]["starts_at"],
            "visit_type": "IN_PERSON",
        }
        booked = await client.post("/api/v1/appointments", headers=headers, json=booking)
        assert booked.status_code == 201, booked.text
        closure = {
            "date": saturday.isoformat(),
            "calendar": "gregorian",
            "starts_at": "16:15",
            "ends_at": "17:15",
            "reason": "تعطیلی ساعتی",
            "appointment_ids": [],
        }
        conflicts = await client.get(
            "/api/v1/appointments/schedule/close-day/conflicts",
            headers=headers,
            params={k: closure[k] for k in ("calendar", "starts_at", "ends_at")}
            | {"day": closure["date"]},
        )
        assert [row["id"] for row in conflicts.json()["appointments"]] == [booked.json()["id"]]
        assert (
            await client.post(
                "/api/v1/appointments/schedule/close-day", headers=headers, json=closure
            )
        ).status_code == 409
        closure["appointment_ids"] = [booked.json()["id"]]
        assert (
            await client.post(
                "/api/v1/appointments/schedule/close-day", headers=headers, json=closure
            )
        ).status_code == 204
        remaining = await availability(saturday)
        assert len(remaining) == 6
        assert (
            await client.post("/api/v1/appointments", headers=headers, json=booking)
        ).status_code == 409
        second_closure = await client.post(
            "/api/v1/appointments/schedule/close-day",
            headers=headers,
            json={
                **closure,
                "starts_at": "19:00",
                "ends_at": "20:00",
                "reason": "جلسه دوم",
                "appointment_ids": [],
            },
        )
        assert second_closure.status_code == 204, second_closure.text
        assert len(await availability(saturday)) == 4
        saved = await client.get("/api/v1/appointments/schedule/closures", headers=headers)
        assert {row["reason"] for row in saved.json()} == {"تعطیلی ساعتی", "جلسه دوم"}
        first = next(row for row in saved.json() if row["reason"] == "تعطیلی ساعتی")
        deleted = await client.delete(
            f"/api/v1/appointments/schedule/closures/{first['id']}", headers=headers
        )
        assert deleted.status_code == 204
        assert len(await availability(saturday)) == 6
        second = next(row for row in saved.json() if row["reason"] == "جلسه دوم")
        assert (
            await client.delete(
                f"/api/v1/appointments/schedule/closures/{second['id']}", headers=headers
            )
        ).status_code == 204
        assert len(await availability(saturday)) == 8
        rebooked = await client.post("/api/v1/appointments", headers=headers, json=booking)
        assert rebooked.status_code == 201, rebooked.text


def clinic_app(settings: Settings):
    from app.modules.admin.router import router as admin_router
    from app.modules.appointments.router import router as appointments_router
    from app.modules.auth.router import router as auth_router
    from app.modules.billing.router import router as billing_router
    from app.modules.clinic.registration import CLINIC_DATABASE_APPS
    from app.modules.clinical.router import router as clinical_router
    from app.modules.patients.router import router as patients_router
    from app.modules.pharmacy.router import router as pharmacy_router
    from app.modules.shop.router import router as shop_router

    app = create_app(
        settings,
        api_routers=(
            auth_router,
            patients_router,
            appointments_router,
            clinical_router,
            pharmacy_router,
            shop_router,
            billing_router,
            admin_router,
        ),
        database_apps=CLINIC_DATABASE_APPS,
    )
    return app


@pytest.fixture
def clinic_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Settings, Path]:
    monkeypatch.setattr("app.modules.auth.service.new_otp", lambda: "123456")
    database_path = tmp_path / "clinic.sqlite3"
    url = f"sqlite://{database_path}"
    env = {
        **os.environ,
        "PYTHONPATH": str(Path(__file__).resolve().parents[2]),
        "DATABASE_ENABLED": "true",
        "DATABASE_URL": url,
        "AUTH_TOKEN_SECRET": "local-test-secret-012345678901234567890123456789",
    }
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "tortoise",
            "-c",
            "app.modules.clinic.migration_config.TORTOISE_ORM",
            "migrate",
        ],
        cwd=Path(__file__).resolve().parents[2],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr

    connection = sqlite3.connect(database_path)
    now = datetime.now(UTC).replace(tzinfo=None).isoformat(sep=" ")
    connection.execute(
        """INSERT INTO user_accounts
        (username, mobile, password_hash, first_name, last_name, role, status,
         active, created_at, updated_at)
        VALUES (?, NULL, ?, ?, ?, 'SUPER_ADMIN', 'APPROVED', 1, ?, ?)""",
        ("rootadmin", hash_password("test-admin-password-2026"), "آزمایشی", "مدیر", now, now),
    )
    connection.commit()
    connection.close()
    settings = Settings(
        app_env="testing",
        database_enabled=True,
        database_url=SecretStr(url),
        auth_token_secret=SecretStr("local-test-secret-012345678901234567890123456789"),
        sms_mode="mock",
    )
    return settings, database_path


@pytest.mark.asyncio
async def test_patient_registration_approval_and_record_ownership(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    app = clinic_app(settings)
    async with running_client(app) as client:
        admin_response = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        assert admin_response.status_code == 200, admin_response.text
        admin_headers = {"Authorization": f"Bearer {admin_response.json()['access_token']}"}
        accounts = await client.get("/api/v1/patients/accounts", headers=admin_headers)
        assert accounts.status_code == 200, accounts.text

        assert (
            await client.post(
                "/api/v1/auth/patients/register/request", json={"mobile": "09123456789"}
            )
        ).status_code == 202
        registration = await client.post(
            "/api/v1/auth/patients/register",
            json={
                "first_name": "بیمار",
                "last_name": "آزمایشی",
                "mobile": "\u06f0\u06f9\u06f1\u06f2\u06f3\u06f4\u06f5\u06f6\u06f7\u06f8\u06f9",
                "password": "patient-test-password-2026",
                "password_confirmation": "patient-test-password-2026",
                "code": "123456",
            },
        )
        assert registration.status_code == 201, registration.text
        account_id = registration.json()["user"]["id"]
        rejected_login = await client.post(
            "/api/v1/auth/patients/login",
            json={"mobile": "09123456789", "password": "patient-test-password-2026"},
        )
        assert rejected_login.status_code == 401

        pending_accounts = await client.get(
            "/api/v1/patients/accounts",
            params={"status": "PENDING"},
            headers=admin_headers,
        )
        assert pending_accounts.status_code == 200, pending_accounts.text
        assert account_id in {account["id"] for account in pending_accounts.json()}

        approved = await client.post(
            f"/api/v1/patients/accounts/{account_id}/approve", headers=admin_headers
        )
        assert approved.status_code == 200, approved.text
        record = await client.post(
            "/api/v1/patients",
            headers=admin_headers,
            json={
                "first_name": "بیمار",
                "last_name": "آزمایشی",
                "mobile": "09123456789",
                "birth_date": "1405-01-01",
                "marital_status": "single",
            },
        )
        assert record.status_code == 201, record.text
        assert record.json()["birth_date"] == "2026-03-21"
        assert record.json()["birth_date_jalali"] == "1405-01-01"
        found = await client.get(
            "/api/v1/patients", params={"search": "بیمار آزمایشی"}, headers=admin_headers
        )
        assert [item["id"] for item in found.json()["items"]] == [record.json()["id"]]
        linked = await client.post(
            f"/api/v1/patients/{record.json()['id']}/link-account",
            headers=admin_headers,
            json={"account_id": account_id},
        )
        assert linked.status_code == 200, linked.text
        examination = await client.post(
            "/api/v1/examinations",
            headers=admin_headers,
            json={
                "patient_id": record.json()["id"],
                "visit_type": "IN_PERSON",
                "visit_at": datetime.now(UTC).isoformat(),
                "private_notes": "یادداشت محرمانه پزشک",
            },
        )
        assert examination.status_code == 201, examination.text
        assert "patient_notes" not in examination.json()
        rejected_note = await client.post(
            "/api/v1/examinations",
            headers=admin_headers,
            json={
                "patient_id": record.json()["id"],
                "visit_type": "IN_PERSON",
                "visit_at": datetime.now(UTC).isoformat(),
                "patient_notes": "یادداشت",
            },
        )
        assert rejected_note.status_code == 422
        finalized = await client.post(
            f"/api/v1/examinations/{examination.json()['id']}/finalize",
            headers=admin_headers,
        )
        assert finalized.status_code == 200, finalized.text

        login = await client.post(
            "/api/v1/auth/patients/login",
            json={"mobile": "09123456789", "password": "patient-test-password-2026"},
        )
        assert login.status_code == 200, login.text
        patient_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
        profile = await client.get("/api/v1/patients/me/profile", headers=patient_headers)
        assert profile.status_code == 200
        assert profile.json()["record_number"].startswith("HK-")
        visits = await client.get("/api/v1/examinations/me", headers=patient_headers)
        assert visits.status_code == 200
        assert len(visits.json()) == 1
        assert "private_notes" not in visits.json()[0]
        assert "patient_notes" not in visits.json()[0]

        updated_profile = await client.patch(
            "/api/v1/patients/me/profile",
            headers=patient_headers,
            json={"first_name": "نام ویرایش‌شده"},
        )
        assert updated_profile.status_code == 200, updated_profile.text
        assert updated_profile.json()["first_name"] == "نام ویرایش‌شده"
        preferences = await client.put(
            "/api/v1/patients/me/preferences",
            headers=patient_headers,
            json={"appointment_reminders": False, "prescription_updates": True},
        )
        assert preferences.status_code == 200, preferences.text
        assert preferences.json() == {
            "appointment_reminders": False,
            "prescription_updates": True,
        }

        changed_password = await client.post(
            "/api/v1/auth/change-password",
            headers=patient_headers,
            json={
                "current_password": "patient-test-password-2026",
                "new_password": "patient-new-password-2026",
            },
        )
        assert changed_password.status_code == 204, changed_password.text
        assert (
            await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": login.json()["refresh_token"]}
            )
        ).status_code == 401
        assert (
            await client.post(
                "/api/v1/auth/patients/login",
                json={"mobile": "09123456789", "password": "patient-test-password-2026"},
            )
        ).status_code == 401
        new_login = await client.post(
            "/api/v1/auth/patients/login",
            json={"mobile": "09123456789", "password": "patient-new-password-2026"},
        )
        assert new_login.status_code == 200, new_login.text
        new_patient_headers = {"Authorization": f"Bearer {new_login.json()['access_token']}"}
        logout = await client.post(
            "/api/v1/auth/logout",
            headers=new_patient_headers,
            json={"refresh_token": new_login.json()["refresh_token"]},
        )
        assert logout.status_code == 204
        refreshed = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": new_login.json()["refresh_token"]},
        )
        assert refreshed.status_code == 401

        suspended = await client.post(
            f"/api/v1/patients/accounts/{account_id}/suspend",
            headers=admin_headers,
            json={"reason": "تعلیق آزمایشی"},
        )
        assert suspended.status_code == 200, suspended.text
        assert (
            await client.post(
                "/api/v1/auth/patients/login",
                json={"mobile": "09123456789", "password": "patient-new-password-2026"},
            )
        ).status_code == 401
        reactivated = await client.post(
            f"/api/v1/patients/accounts/{account_id}/reactivate", headers=admin_headers
        )
        assert reactivated.status_code == 200, reactivated.text
        status_history = await client.get(
            f"/api/v1/patients/accounts/{account_id}/history", headers=admin_headers
        )
        assert [event["new_status"] for event in status_history.json()] == [
            "APPROVED",
            "SUSPENDED",
            "APPROVED",
        ]


@pytest.mark.asyncio
@pytest.mark.parametrize("pending", [False, True], ids=["approved", "pending"])
async def test_password_recovery_rate_limit_otp_and_session_revocation(
    clinic_database: tuple[Settings, Path],
    pending: bool,
) -> None:
    from tortoise.transactions import in_transaction

    from app.modules.auth.dependencies_provider import get_auth_service
    from app.modules.auth.repository import AuthRepository
    from app.modules.auth.service import AuthService

    settings, _ = clinic_database
    app = clinic_app(settings)

    class CaptureSms:
        def __init__(self) -> None:
            self.codes: list[tuple[str, str]] = []

        async def send(self, mobile: str, message: str) -> None:
            del mobile, message

        async def send_code(self, mobile: str, code: str) -> None:
            self.codes.append((mobile, code))

    sms = CaptureSms()

    async def auth_service_override() -> AuthService:
        return AuthService(AuthRepository(), settings, sms, in_transaction)

    app.dependency_overrides[get_auth_service] = auth_service_override
    async with running_client(app) as client:
        admin = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        assert (
            await client.post(
                "/api/v1/auth/patients/register/request", json={"mobile": "09130000000"}
            )
        ).status_code == 202
        registration = await client.post(
            "/api/v1/auth/patients/register",
            json={
                "first_name": "بیمار",
                "last_name": "بازیابی",
                "mobile": "09130000000",
                "password": "patient-recovery-password-2026",
                "password_confirmation": "patient-recovery-password-2026",
                "code": "123456",
            },
        )
        assert registration.status_code == 201, registration.text
        account_id = registration.json()["user"]["id"]
        old_token = None
        if not pending:
            approved = await client.post(
                f"/api/v1/patients/accounts/{account_id}/approve", headers=admin_headers
            )
            assert approved.status_code == 200, approved.text
            old_login = await client.post(
                "/api/v1/auth/patients/login",
                json={"mobile": "09130000000", "password": "patient-recovery-password-2026"},
            )
            assert old_login.status_code == 200, old_login.text
            old_token = old_login.json()["refresh_token"]

        sms.codes.clear()
        request = await client.post("/api/v1/auth/recovery/request", json={"mobile": "09130000000"})
        assert request.status_code == 202
        assert len(sms.codes) == 1
        recipient, code = sms.codes[0]
        assert recipient == "+989130000000"
        rate_limited = await client.post(
            "/api/v1/auth/recovery/request", json={"mobile": "09130000000"}
        )
        assert rate_limited.status_code == 429
        invalid_code = "000000" if code != "000000" else "999999"
        new_password = "\u06f1" if pending else "آ" * 201
        invalid = await client.post(
            "/api/v1/auth/recovery/complete",
            json={
                "mobile": "09130000000",
                "code": invalid_code,
                "new_password": new_password,
            },
        )
        assert invalid.status_code == 401
        recovered = await client.post(
            "/api/v1/auth/recovery/complete",
            json={
                "mobile": "09130000000",
                "code": code,
                "new_password": new_password,
            },
        )
        assert recovered.status_code == 204, recovered.text
        if old_token is not None:
            invalidated = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": old_token}
            )
            assert invalidated.status_code == 401
        new_login = await client.post(
            "/api/v1/auth/patients/login",
            json={"mobile": "09130000000", "password": new_password},
        )
        if pending:
            assert new_login.status_code == 401, new_login.text
            assert new_login.json()["detail"] == "This account is awaiting approval."
        else:
            assert new_login.status_code == 200, new_login.text


@pytest.mark.asyncio
async def test_clinic_openapi_and_health_probes(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    app = clinic_app(settings)
    async with running_client(app) as client:
        schema = (await client.get("/openapi.json")).json()
        assert "/api/v1/auth/admin/login" in schema["paths"]
        assert "/api/v1/appointments/availability" in schema["paths"]
        assert (await client.get("/health")).status_code == 200
        assert (await client.get("/ready")).status_code == 200
        assert "delete" in schema["paths"]["/api/v1/patients/{record_id}/permanent"]
        assert "delete" in schema["paths"]["/api/v1/patients/accounts/{account_id}"]


@pytest.mark.asyncio
async def test_jalali_availability_booking_and_day_closure(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        admin = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        doctor_response = await client.post(
            "/api/v1/admin/staff",
            headers=headers,
            json={
                "username": "doctor.one",
                "first_name": "پزشک",
                "last_name": "آزمایشی",
                "role": "DOCTOR",
                "password": "doctor-test-password-2026",
            },
        )
        assert doctor_response.status_code == 201, doctor_response.text
        doctor_id = doctor_response.json()["id"]
        doctors = await client.get("/api/v1/appointments/doctors")
        assert doctors.status_code == 200
        assert doctors.json() == [{"id": doctor_id, "name": "پزشک آزمایشی"}]
        record = await client.post(
            "/api/v1/patients",
            headers=headers,
            json={"first_name": "پرونده", "last_name": "آزمایشی"},
        )
        assert record.status_code == 201, record.text

        zone = ZoneInfo("Asia/Tehran")
        day = (datetime.now(zone) + timedelta(days=2)).date()
        schedule = await client.post(
            "/api/v1/appointments/schedule",
            headers=headers,
            json={
                "doctor_id": doctor_id,
                "specific_date": day.isoformat(),
                "starts_at": "09:00",
                "ends_at": "10:00",
                "appointment_minutes": 30,
                "visit_type": "IN_PERSON",
            },
        )
        assert schedule.status_code == 201, schedule.text
        jalali = JalaliDate.to_jalali(day).isoformat()
        availability = await client.get(
            "/api/v1/appointments/availability",
            params={"doctor_id": doctor_id, "start_date": jalali, "days": 1},
        )
        assert availability.status_code == 200, availability.text
        assert availability.json()["days"][0]["date_iso"] == day.isoformat()
        assert len(availability.json()["days"][0]["slots"]) == 2
        assert availability.json()["days"][0]["states"] == {
            "IN_PERSON": "AVAILABLE",
            "TELEPHONE": "UNAVAILABLE",
        }

        starts_at = datetime.combine(day, time(9), zone).isoformat()
        booking_body = {
            "patient_id": record.json()["id"],
            "doctor_id": doctor_id,
            "starts_at": starts_at,
            "visit_type": "IN_PERSON",
        }
        booked = await client.post("/api/v1/appointments", headers=headers, json=booking_body)
        assert booked.status_code == 201, booked.text
        duplicate = await client.post("/api/v1/appointments", headers=headers, json=booking_body)
        assert duplicate.status_code == 409
        second = await client.post(
            "/api/v1/appointments",
            headers=headers,
            json={
                **booking_body,
                "starts_at": datetime.combine(day, time(9, 30), zone).isoformat(),
            },
        )
        assert second.status_code == 201, second.text
        full = await client.get(
            "/api/v1/appointments/availability",
            params={"doctor_id": doctor_id, "start_date": jalali, "days": 1},
        )
        assert full.json()["days"][0]["states"]["IN_PERSON"] == "FULL"

        conflicts = await client.get(
            "/api/v1/appointments/schedule/close-day/conflicts",
            headers=headers,
            params={"day": jalali, "doctor_id": doctor_id},
        )
        assert conflicts.status_code == 200
        appointment_ids = [item["id"] for item in conflicts.json()["appointments"]]
        assert set(appointment_ids) == {booked.json()["id"], second.json()["id"]}
        close_payload = {
            "doctor_id": doctor_id,
            "date": jalali,
            "reason": "تعطیلی آزمایشی",
            "appointment_ids": [],
        }
        unresolved = await client.post(
            "/api/v1/appointments/schedule/close-day", headers=headers, json=close_payload
        )
        assert unresolved.status_code == 409
        close_payload["appointment_ids"] = appointment_ids
        closed = await client.post(
            "/api/v1/appointments/schedule/close-day", headers=headers, json=close_payload
        )
        assert closed.status_code == 204
        unavailable = await client.get(
            "/api/v1/appointments/availability",
            params={"doctor_id": doctor_id, "start_date": jalali, "days": 1},
        )
        assert unavailable.json()["days"][0]["states"]["IN_PERSON"] == "CLOSED"


@pytest.mark.asyncio
async def test_doctors_only_see_their_examinations_and_draft_prescriptions_have_no_pdf(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        admin = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        doctor_ids: list[int] = []
        doctor_headers: list[dict[str, str]] = []
        for username in ("doctor.alpha", "doctor.beta"):
            created = await client.post(
                "/api/v1/admin/staff",
                headers=admin_headers,
                json={
                    "username": username,
                    "first_name": "پزشک",
                    "last_name": username.rsplit(".", maxsplit=1)[-1],
                    "role": "DOCTOR",
                    "password": f"{username.replace('.', '')}-password-2026",
                },
            )
            assert created.status_code == 201, created.text
            doctor_ids.append(created.json()["id"])
            login = await client.post(
                "/api/v1/auth/admin/login",
                json={
                    "username": username,
                    "password": f"{username.replace('.', '')}-password-2026",
                },
            )
            assert login.status_code == 200, login.text
            doctor_headers.append({"Authorization": f"Bearer {login.json()['access_token']}"})

        patient = await client.post(
            "/api/v1/patients",
            headers=admin_headers,
            json={"first_name": "پرونده", "last_name": "بالینی"},
        )
        assert patient.status_code == 201, patient.text
        exam_payload = {
            "patient_id": patient.json()["id"],
            "visit_type": "IN_PERSON",
            "visit_at": datetime.now(UTC).isoformat(),
        }
        first_exam = await client.post(
            "/api/v1/examinations", headers=doctor_headers[0], json=exam_payload
        )
        second_exam = await client.post(
            "/api/v1/examinations", headers=doctor_headers[1], json=exam_payload
        )
        assert first_exam.status_code == 201, first_exam.text
        assert second_exam.status_code == 201, second_exam.text

        own_records = await client.get("/api/v1/examinations", headers=doctor_headers[0])
        assert own_records.status_code == 200
        assert [row["id"] for row in own_records.json()] == [first_exam.json()["id"]]

        finalized = await client.post(
            f"/api/v1/examinations/{first_exam.json()['id']}/finalize",
            headers=doctor_headers[0],
        )
        assert finalized.status_code == 200, finalized.text
        prescription = await client.post(
            "/api/v1/prescriptions",
            headers=doctor_headers[0],
            json={"examination_id": first_exam.json()["id"]},
        )
        assert prescription.status_code == 201, prescription.text
        listed = await client.get(
            "/api/v1/prescription-list",
            headers=doctor_headers[0],
            params={"patient_id": patient.json()["id"]},
        )
        assert listed.status_code == 200, listed.text
        assert listed.json()[0]["patient_name"] == "پرونده بالینی"
        assert listed.json()[0]["id"] == prescription.json()["id"]
        other = await client.get(
            "/api/v1/prescription-list", headers=doctor_headers[0], params={"patient_id": 999999}
        )
        assert other.json() == []
        another_doctor = await client.get("/api/v1/prescription-list", headers=doctor_headers[1])
        assert another_doctor.json() == []
        draft_pdf = await client.get(
            f"/api/v1/prescriptions/{prescription.json()['id']}/pdf",
            headers=doctor_headers[0],
        )
        assert draft_pdf.status_code == 404


@pytest.mark.asyncio
async def test_prescription_invoice_payment_and_idempotent_dispensing(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        admin = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        doctor = await client.post(
            "/api/v1/admin/staff",
            headers=admin_headers,
            json={
                "username": "doctor.pharmacy",
                "first_name": "پزشک",
                "last_name": "نسخه",
                "role": "DOCTOR",
                "password": "doctor-pharmacy-password-2026",
            },
        )
        assert doctor.status_code == 201, doctor.text
        doctor_login = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "doctor.pharmacy", "password": "doctor-pharmacy-password-2026"},
        )
        doctor_headers = {"Authorization": f"Bearer {doctor_login.json()['access_token']}"}
        patient = await client.post(
            "/api/v1/patients",
            headers=admin_headers,
            json={"first_name": "مراجع", "last_name": "داروخانه"},
        )
        assert patient.status_code == 201, patient.text

        category = await client.post(
            "/api/v1/pharmacy/categories", headers=admin_headers, json={"name": "گیاهی"}
        )
        assert category.status_code == 201, category.text
        unused = await client.post(
            "/api/v1/pharmacy/categories", headers=admin_headers, json={"name": "آزمایشی"}
        )
        unused_path = f"/api/v1/pharmacy/categories/{unused.json()['id']}"
        renamed = await client.put(unused_path, headers=admin_headers, json={"name": "جدید"})
        assert renamed.status_code == 200, renamed.text
        assert renamed.json()["name"] == "جدید"
        assert (await client.delete(unused_path, headers=admin_headers)).status_code == 204
        medication = await client.post(
            "/api/v1/pharmacy/medications",
            headers=admin_headers,
            json={
                "name": "داروی نمونه",
                "category_id": category.json()["id"],
                "pharmaceutical_form": "پودر",
                "unit": "بسته",
                "sale_price": 1500,
                "stock_quantity": 3,
                "low_stock_threshold": 1,
                "default_dosage": "یک پیمانه",
                "default_frequency": "روزانه",
                "default_timing": "پس از غذا",
                "default_duration_days": 5,
            },
        )
        assert medication.status_code == 201, medication.text
        assert (
            await client.delete(
                f"/api/v1/pharmacy/categories/{category.json()['id']}", headers=admin_headers
            )
        ).status_code == 409
        assert len(medication.json()["code"]) == 32
        bulk_price = await client.post(
            "/api/v1/pharmacy/medications/bulk-price",
            headers=admin_headers,
            json={"items": [{"medication_id": medication.json()["id"], "sale_price": 1700}]},
        )
        assert bulk_price.status_code == 200, bulk_price.text
        price_change = await client.post(
            f"/api/v1/pharmacy/medications/{medication.json()['id']}/price",
            headers=admin_headers,
            json={"sale_price": 1800},
        )
        assert price_change.status_code == 200, price_change.text
        price_history = await client.get(
            f"/api/v1/pharmacy/medications/{medication.json()['id']}/history",
            headers=admin_headers,
        )
        assert [row["new_price"] for row in price_history.json()["prices"]] == [1800, 1700]
        problem_category = await client.post(
            "/api/v1/problem-categories",
            headers=doctor_headers,
            json={"name": "دسته‌بندی نمونه"},
        )
        assert problem_category.status_code == 201, problem_category.text
        for kind in ("HISTORY", "SYMPTOM"):
            option = await client.post(
                f"/api/v1/clinical-options/{kind}", headers=admin_headers, json={"name": "نمونه"}
            )
            assert option.status_code == 201, option.text
            option_id = option.json()["id"]
            edited = await client.put(
                f"/api/v1/clinical-options/{kind}/{option_id}",
                headers=admin_headers,
                json={"name": "نمونه ویرایش‌شده"},
            )
            assert edited.status_code == 200, edited.text
            removed = await client.delete(
                f"/api/v1/clinical-options/{kind}/{option_id}", headers=admin_headers
            )
            assert removed.status_code == 204
            assert (
                await client.get(f"/api/v1/clinical-options/{kind}", headers=admin_headers)
            ).json() == []
        group = await client.post(
            "/api/v1/clinical-options/GROUP", headers=admin_headers, json={"name": "گروه نمونه"}
        )
        assert group.status_code == 201, group.text
        group_key = f"GROUP_{group.json()['id']}"
        template_text = "توصیه پایه " * 100 + "\n\nEND OF TEMPLATE"
        custom_text = "توصیه اختصاصی " * 100 + "\n\nEND OF RECOMMENDATION"
        template = await client.post(
            "/api/v1/temperament-templates",
            headers=doctor_headers,
            json={"temperament": "DAMAVI", "category": group_key, "text": template_text},
        )
        assert template.status_code == 201, template.text
        assert template.json()["text"] == template_text

        exam = await client.post(
            "/api/v1/examinations",
            headers=doctor_headers,
            json={
                "patient_id": patient.json()["id"],
                "visit_type": "IN_PERSON",
                "visit_at": datetime.now(UTC).isoformat(),
                "diagnosis": "ارزیابی نمونه",
                "primary_temperament": "DAMAVI",
                "treatment_recommendations": [
                    {
                        "category": group_key,
                        "text": "متن محلی جایگزین می‌شود",
                        "template_id": template.json()["id"],
                    },
                    {"category": group_key, "text": custom_text},
                ],
                "problems": [
                    {
                        "category_id": problem_category.json()["id"],
                        "title": "درد نمونه",
                        "anatomical_location": "کمر",
                        "spinal_region": "LUMBAR",
                        "vertebrae": "L4-L5",
                        "severity": 3,
                    }
                ],
            },
        )
        assert exam.status_code == 201, exam.text
        finalized_exam = await client.post(
            f"/api/v1/examinations/{exam.json()['id']}/finalize", headers=doctor_headers
        )
        assert finalized_exam.status_code == 200, finalized_exam.text
        assert [item["text"] for item in finalized_exam.json()["treatment_recommendations"]] == [
            template_text,
            custom_text,
        ]
        changed_template = await client.put(
            f"/api/v1/temperament-templates/{template.json()['id']}",
            headers=doctor_headers,
            json={"text": "متن پیش‌فرض جدید"},
        )
        assert changed_template.status_code == 200, changed_template.text
        amended_exam = await client.post(
            f"/api/v1/examinations/{exam.json()['id']}/amend",
            headers=doctor_headers,
            json={"reason": "تکمیل پرونده"},
        )
        assert amended_exam.status_code == 200, amended_exam.text
        assert amended_exam.json()["status"] == "AMENDED"
        assert amended_exam.json()["treatment_recommendations"][0]["text"] == template_text
        prescription = await client.post(
            "/api/v1/prescriptions",
            headers=doctor_headers,
            json={"examination_id": exam.json()["id"]},
        )
        assert prescription.status_code == 201, prescription.text
        item = await client.post(
            f"/api/v1/prescriptions/{prescription.json()['id']}/items",
            headers=doctor_headers,
            json={"medication_id": medication.json()["id"], "quantity": 2},
        )
        assert item.status_code == 201, item.text
        assert item.json()["timing"] == "پس از غذا"
        examination_prescriptions = await client.get(
            "/api/v1/prescriptions",
            params={"examination_id": exam.json()["id"]},
            headers=doctor_headers,
        )
        assert examination_prescriptions.status_code == 200
        assert examination_prescriptions.json()[0]["id"] == prescription.json()["id"]
        finalized_prescription = await client.post(
            f"/api/v1/prescriptions/{prescription.json()['id']}/finalize",
            headers=doctor_headers,
        )
        assert finalized_prescription.status_code == 200, finalized_prescription.text
        prescription_pdf = await client.get(
            f"/api/v1/prescriptions/{prescription.json()['id']}/pdf", headers=doctor_headers
        )
        assert prescription_pdf.status_code == 200
        assert prescription_pdf.content.startswith(b"%PDF-")

        updated_settings = await client.patch(
            "/api/v1/admin/settings", headers=admin_headers, json={"consultation_fee": 1000}
        )
        assert updated_settings.status_code == 200, updated_settings.text
        defaults = await client.get("/api/v1/billing/invoice-defaults", headers=admin_headers)
        assert defaults.status_code == 200
        assert defaults.json()["consultation_fee"] == 1000
        invoice = await client.post(
            "/api/v1/billing/invoices",
            headers=admin_headers,
            json={
                "prescription_id": prescription.json()["id"],
            },
        )
        assert invoice.status_code == 201, invoice.text
        assert invoice.json()["total"] == 4600
        duplicate_invoice = await client.post(
            "/api/v1/billing/invoices",
            headers=admin_headers,
            json={
                "prescription_id": prescription.json()["id"],
                "consultation_fee": 1000,
                "discount": 500,
            },
        )
        assert duplicate_invoice.status_code == 409
        invoice_id = invoice.json()["id"]
        invalid_discount = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=admin_headers,
            json={
                "amount": 1000,
                "discount": 999999,
                "method": "CASH",
                "idempotency_key": "invalid-discount-001",
            },
        )
        assert invalid_discount.status_code == 422
        partial_payment = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=admin_headers,
            json={
                "amount": 1000,
                "discount": 500,
                "method": "CASH",
                "idempotency_key": "clinic-test-payment-001",
            },
        )
        assert partial_payment.status_code == 200, partial_payment.text
        assert partial_payment.json()["status"] == "PARTIALLY_PAID"
        assert partial_payment.json()["discount"] == 500
        assert partial_payment.json()["total"] == 4100
        changed_discount = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=admin_headers,
            json={
                "amount": 1000,
                "discount": 600,
                "method": "CASH",
                "idempotency_key": "changed-discount-001",
            },
        )
        assert changed_discount.status_code == 409
        payment_payload = {
            "amount": 3100,
            "method": "POS",
            "idempotency_key": "clinic-test-payment-002",
        }
        paid = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=admin_headers,
            json=payment_payload,
        )
        retried_payment = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/payments",
            headers=admin_headers,
            json=payment_payload,
        )
        assert paid.status_code == 200, paid.text
        assert retried_payment.status_code == 200
        assert len(retried_payment.json()["payments"]) == 2

        dispensed = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/dispense", headers=admin_headers
        )
        retried_dispense = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/dispense", headers=admin_headers
        )
        assert dispensed.status_code == 200, dispensed.text
        assert retried_dispense.status_code == 200
        assert dispensed.json()["dispensed_at"] is not None
        refund = await client.post(
            f"/api/v1/billing/invoices/{invoice_id}/refund",
            headers=admin_headers,
            json={"amount": 1000, "reason": "بررسی آزمایشی", "idempotency_key": "refund-test-001"},
        )
        assert refund.status_code == 409
        updated_medication = await client.get(
            f"/api/v1/pharmacy/medications?search={medication.json()['code']}",
            headers=admin_headers,
        )
        assert updated_medication.json()["items"][0]["stock_quantity"] == 1
        invoice_pdf = await client.get(
            f"/api/v1/billing/invoices/{invoice_id}/pdf", headers=admin_headers
        )
        assert invoice_pdf.status_code == 200
        assert invoice_pdf.content.startswith(b"%PDF-")
        patient_path = f"/api/v1/patients/{patient.json()['id']}"
        invoice_path = f"/api/v1/billing/invoices/{invoice_id}"
        assert (
            await client.delete(f"{patient_path}/permanent", headers=doctor_headers)
        ).status_code == 403
        assert (await client.delete(patient_path, headers=admin_headers)).status_code == 204
        assert (await client.get(patient_path, headers=admin_headers)).json()["archived_at"]
        before = (await client.get(invoice_path, headers=admin_headers)).json()
        deleted = await client.delete(f"{patient_path}/permanent", headers=admin_headers)
        assert deleted.status_code == 204, deleted.text
        for path in (
            patient_path,
            f"/api/v1/examinations/{exam.json()['id']}",
            f"/api/v1/prescriptions/{prescription.json()['id']}",
        ):
            assert (await client.get(path, headers=admin_headers)).status_code == 404
        for headers in (admin_headers, doctor_headers):
            retained = await client.get(invoice_path, headers=headers)
            assert retained.status_code == 200, retained.text
            assert retained.json() == {
                **before,
                "patient_id": None,
                "prescription_id": None,
                "examination_id": None,
            }
            listing = await client.get("/api/v1/billing/invoices", headers=headers)
            assert [row["id"] for row in listing.json()] == [invoice_id]
        pdf = await client.get(f"{invoice_path}/pdf", headers=admin_headers)
        assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF-")
        with sqlite3.connect(clinic_database[1]) as db:
            for table in (
                "examination_amendments",
                "examination_problems",
                "examination_recommendations",
                "prescription_items",
            ):
                assert db.execute(f"SELECT COUNT(*) FROM {table}").fetchone() == (0,)
            assert db.execute("SELECT COUNT(*) FROM invoice_events").fetchone()[0] > 0


@pytest.mark.asyncio
async def test_appointment_reschedule_conflict_and_lifecycle(
    clinic_database: tuple[Settings, Path],
) -> None:
    settings, _ = clinic_database
    async with running_client(clinic_app(settings)) as client:
        admin = await client.post(
            "/api/v1/auth/admin/login",
            json={"username": "rootadmin", "password": "test-admin-password-2026"},
        )
        headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        doctor = await client.post(
            "/api/v1/admin/staff",
            headers=headers,
            json={
                "username": "doctor.lifecycle",
                "first_name": "پزشک",
                "last_name": "نوبت",
                "role": "DOCTOR",
                "password": "doctor-lifecycle-password-2026",
            },
        )
        assert doctor.status_code == 201, doctor.text
        patient = await client.post(
            "/api/v1/patients",
            headers=headers,
            json={"first_name": "مراجع", "last_name": "نوبت"},
        )
        assert patient.status_code == 201, patient.text
        zone = ZoneInfo("Asia/Tehran")
        day = (datetime.now(zone) + timedelta(days=3)).date()
        schedule = await client.post(
            "/api/v1/appointments/schedule",
            headers=headers,
            json={
                "doctor_id": doctor.json()["id"],
                "specific_date": day.isoformat(),
                "starts_at": "09:00",
                "ends_at": "10:30",
                "appointment_minutes": 30,
                "visit_type": "IN_PERSON",
            },
        )
        assert schedule.status_code == 201, schedule.text

        async def book(hour: int, minute: int):
            return await client.post(
                "/api/v1/appointments",
                headers=headers,
                json={
                    "patient_id": patient.json()["id"],
                    "doctor_id": doctor.json()["id"],
                    "starts_at": datetime.combine(day, time(hour, minute), zone).isoformat(),
                    "visit_type": "IN_PERSON",
                },
            )

        first = await book(9, 0)
        second = await book(9, 30)
        assert first.status_code == 201, first.text
        assert second.status_code == 201, second.text
        conflict = await client.post(
            f"/api/v1/appointments/{first.json()['id']}/reschedule",
            headers=headers,
            json={
                "starts_at": datetime.combine(day, time(9, 30), zone).isoformat(),
                "reason": "زمان تداخل‌دار",
            },
        )
        assert conflict.status_code == 409, conflict.text
        moved = await client.post(
            f"/api/v1/appointments/{first.json()['id']}/reschedule",
            headers=headers,
            json={
                "starts_at": datetime.combine(day, time(10, 0), zone).isoformat(),
                "reason": "انتقال آزمایشی",
            },
        )
        assert moved.status_code == 200, moved.text
        assert datetime.fromisoformat(moved.json()["starts_at"]).astimezone(
            zone
        ) == datetime.combine(day, time(10), zone)
        checked_in = await client.post(
            f"/api/v1/appointments/{first.json()['id']}/check-in", headers=headers
        )
        assert checked_in.status_code == 200, checked_in.text
        completed = await client.post(
            f"/api/v1/appointments/{first.json()['id']}/complete", headers=headers
        )
        assert completed.status_code == 200, completed.text
        assert completed.json()["status"] == "COMPLETED"
        cancelled = await client.post(
            f"/api/v1/appointments/{second.json()['id']}/cancel",
            headers=headers,
            json={"reason": "لغو آزمایشی"},
        )
        assert cancelled.status_code == 200, cancelled.text
        assert cancelled.json()["status"] == "CANCELLED"
