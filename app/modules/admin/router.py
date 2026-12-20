"""Dashboard, clinic settings, and staff management routes."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.modules.admin.dependencies import AdminServiceDependency
from app.modules.admin.models import ClinicSettings
from app.modules.admin.schemas import (
    ClinicSettingsPatch,
    ClinicSettingsResponse,
    DashboardResponse,
    StaffCreate,
    StaffResponse,
)
from app.modules.auth.dependencies import require_roles
from app.modules.auth.models import Role, UserRecord

router = APIRouter(prefix="/admin")
Admin = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]
SuperAdmin = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN))]


def settings_response(row: ClinicSettings) -> ClinicSettingsResponse:
    return ClinicSettingsResponse(
        id=row.id,
        clinic_name=row.clinic_name,
        phone=row.phone,
        address=row.address,
        working_schedule=row.working_schedule,
        appointment_duration_minutes=row.appointment_duration_minutes,
        cancellation_hours=row.cancellation_hours,
        rescheduling_hours=row.rescheduling_hours,
        consultation_fee=int(row.consultation_fee),
        sms_enabled=row.sms_enabled,
        sms_reminder_hours=row.sms_reminder_hours,
        document_paper_size=row.document_paper_size,
        updated_at=row.updated_at,
    )


@router.get("/dashboard", tags=["Admin Dashboard"], response_model=DashboardResponse)
async def dashboard(service: AdminServiceDependency, _: Admin) -> DashboardResponse:
    return DashboardResponse.model_validate(await service.dashboard())


@router.get("/settings", tags=["Admin Settings"], response_model=ClinicSettingsResponse)
async def get_settings(service: AdminServiceDependency, _: Admin) -> ClinicSettingsResponse:
    return settings_response(await service.settings_record())


@router.patch("/settings", tags=["Admin Settings"], response_model=ClinicSettingsResponse)
async def update_settings(
    payload: ClinicSettingsPatch, service: AdminServiceDependency, actor: Admin
) -> ClinicSettingsResponse:
    row = await service.update_settings(actor, payload.model_dump(exclude_unset=True))
    return settings_response(row)


@router.post("/staff", tags=["Admin Staff"], response_model=StaffResponse, status_code=201)
async def create_staff(
    payload: StaffCreate, service: AdminServiceDependency, actor: SuperAdmin
) -> StaffResponse:
    values = payload.model_dump(exclude={"password"})
    values["password"] = payload.password.get_secret_value()
    user = await service.create_staff(actor, values)
    return StaffResponse(
        id=user.id,
        username=user.username or "",
        first_name=user.first_name,
        last_name=user.last_name,
        role=user.role.value,
        mobile=user.mobile,
        active=user.active,
        created_at=user.created_at,
    )


@router.get("/staff", tags=["Admin Staff"], response_model=list[StaffResponse])
async def list_staff(service: AdminServiceDependency, _: SuperAdmin) -> list[StaffResponse]:
    rows = await service.staff()
    return [
        StaffResponse(
            id=user.id,
            username=user.username or "",
            first_name=user.first_name,
            last_name=user.last_name,
            role=user.role.value,
            mobile=user.mobile,
            active=user.active,
            created_at=user.created_at,
        )
        for user in rows
    ]
