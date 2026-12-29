"""Patient record, account review, and own-profile routes."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from app.core.calendars import jalali_date
from app.core.error_handlers import problem_documentation
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.patients.dependencies import PatientServiceDependency
from app.modules.patients.models import MedicalRecord
from app.modules.patients.repository import age_on
from app.modules.patients.schemas import (
    AccountLink,
    AccountResponse,
    AccountStatusEventResponse,
    PatientNotificationPreferenceResponse,
    PatientNotificationPreferenceUpdate,
    PatientProfileUpdate,
    PatientRecordPage,
    PatientRecordResponse,
    PatientRecordWrite,
    StatusChange,
)

router = APIRouter(prefix="/patients")
PatientID = Annotated[int, Path(ge=1)]
Admin = Annotated[
    UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR, Role.RECEPTIONIST))
]
Manager = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.RECEPTIONIST))]
SuperAdmin = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN))]


def patient_response(record: MedicalRecord) -> PatientRecordResponse:
    return PatientRecordResponse(
        id=record.id,
        record_number=record.record_number,
        first_name=record.first_name,
        last_name=record.last_name,
        mobile=record.mobile,
        birth_date=record.birth_date,
        birth_date_jalali=jalali_date(record.birth_date) if record.birth_date else None,
        age=age_on(record.birth_date),
        marital_status=record.marital_status,
        referrer_name=record.referrer_name,
        account_id=record.account_id,
        archived_at=record.archived_at,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def account_response(user: UserRecord, record: MedicalRecord | None = None) -> AccountResponse:
    return AccountResponse(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        mobile=user.mobile,
        role=user.role.value,
        status=user.status.value,
        active=user.active,
        rejection_reason=user.rejection_reason,
        record_id=record.id if record else None,
        record_number=record.record_number if record else None,
        birth_date=user.birth_date,
        birth_date_jalali=jalali_date(user.birth_date) if user.birth_date else None,
        marital_status=user.marital_status,
        referrer_name=user.referrer_name,
        created_at=user.created_at,
    )


@router.post(
    "",
    tags=["Admin Patients"],
    status_code=201,
    response_model=PatientRecordResponse,
    responses=problem_documentation(409),
)
async def create_record(
    payload: PatientRecordWrite, service: PatientServiceDependency, _: Admin
) -> PatientRecordResponse:
    record = await service.create_record(payload.model_dump())
    return patient_response(record)


@router.get("", tags=["Admin Patients"], response_model=PatientRecordPage)
async def list_records(
    service: PatientServiceDependency,
    _: Admin,
    search: str | None = Query(default=None, max_length=200),
    archived: bool = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> PatientRecordPage:
    rows, total = await service.list_records(
        search=search, archived=archived, limit=limit, offset=offset
    )
    return PatientRecordPage(
        items=[patient_response(row) for row in rows], limit=limit, offset=offset, total=total
    )


@router.put("/{record_id}", tags=["Admin Patients"], response_model=PatientRecordResponse)
async def update_record(
    record_id: PatientID,
    payload: PatientRecordWrite,
    service: PatientServiceDependency,
    actor: Admin,
) -> PatientRecordResponse:
    return patient_response(await service.update_record(record_id, payload.model_dump(), actor))


@router.delete("/{record_id}", tags=["Admin Patients"], status_code=status.HTTP_204_NO_CONTENT)
async def archive_record(
    record_id: PatientID, service: PatientServiceDependency, _: Manager
) -> None:
    await service.archive_record(record_id)


@router.delete(
    "/{record_id}/permanent",
    tags=["Admin Patients"],
    status_code=status.HTTP_204_NO_CONTENT,
    responses=problem_documentation(401, 403, 404, 409),
)
async def delete_record(
    record_id: PatientID, service: PatientServiceDependency, _: SuperAdmin
) -> None:
    await service.delete_record(record_id)


@router.delete(
    "/accounts/{account_id}",
    tags=["Admin Patient Accounts"],
    status_code=status.HTTP_204_NO_CONTENT,
    responses=problem_documentation(401, 403, 404),
)
async def delete_account(
    account_id: PatientID, service: PatientServiceDependency, _: SuperAdmin
) -> None:
    await service.delete_account(account_id)


@router.post(
    "/{record_id}/link-account", tags=["Admin Patients"], response_model=PatientRecordResponse
)
async def link_account(
    record_id: PatientID, payload: AccountLink, service: PatientServiceDependency, _: Manager
) -> PatientRecordResponse:
    return patient_response(await service.link_account(record_id, payload.account_id))


@router.get(
    "/me/profile",
    tags=["User Profile"],
    response_model=PatientRecordResponse,
    responses=problem_documentation(404),
)
async def own_profile(
    service: PatientServiceDependency, actor: CurrentUser
) -> PatientRecordResponse:
    return patient_response(await service.own_record(actor))


@router.patch("/me/profile", tags=["User Profile"], response_model=PatientRecordResponse)
async def update_own_profile(
    payload: PatientProfileUpdate, service: PatientServiceDependency, actor: CurrentUser
) -> PatientRecordResponse:
    record = await service.update_profile(actor, payload.model_dump(exclude_unset=True))
    return patient_response(record)


@router.get(
    "/me/preferences", tags=["User Profile"], response_model=PatientNotificationPreferenceResponse
)
async def own_preferences(
    service: PatientServiceDependency, actor: CurrentUser
) -> PatientNotificationPreferenceResponse:
    return PatientNotificationPreferenceResponse.model_validate(await service.preferences(actor))


@router.put(
    "/me/preferences", tags=["User Profile"], response_model=PatientNotificationPreferenceResponse
)
async def update_own_preferences(
    payload: PatientNotificationPreferenceUpdate,
    service: PatientServiceDependency,
    actor: CurrentUser,
) -> PatientNotificationPreferenceResponse:
    row = await service.update_preferences(actor, payload.model_dump())
    return PatientNotificationPreferenceResponse.model_validate(row)


@router.patch(
    "/accounts/{account_id}/profile",
    tags=["Admin Patient Accounts"],
    response_model=AccountResponse,
)
async def update_account_profile(
    account_id: PatientID,
    payload: PatientProfileUpdate,
    service: PatientServiceDependency,
    _: Manager,
) -> AccountResponse:
    user, record = await service.update_account_profile(
        account_id, payload.model_dump(exclude_unset=True)
    )
    return account_response(user, record)


@router.get("/accounts", tags=["Admin Patient Accounts"], response_model=list[AccountResponse])
async def list_accounts(
    service: PatientServiceDependency,
    _actor: Manager,
    status_filter: Annotated[AccountStatus | None, Query(alias="status")] = None,
    search: str | None = Query(default=None, max_length=200),
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> list[AccountResponse]:
    rows, _ = await service.list_accounts(status_filter, search, limit, offset)
    return [account_response(row, getattr(row, "medical_record", None)) for row in rows]


@router.get(
    "/accounts/{account_id}/history",
    tags=["Admin Patient Accounts"],
    response_model=list[AccountStatusEventResponse],
)
async def account_history(
    account_id: int, service: PatientServiceDependency, _: Manager
) -> list[AccountStatusEventResponse]:
    events = await service.account_history(account_id)
    return [
        AccountStatusEventResponse(
            old_status=item.old_status.value,
            new_status=item.new_status.value,
            reason=item.reason,
            actor_id=item.actor_id,
            created_at=item.created_at,
        )
        for item in events
    ]


@router.post(
    "/accounts/{account_id}/approve",
    tags=["Admin Patient Accounts"],
    response_model=AccountResponse,
)
async def approve_account(
    account_id: int, service: PatientServiceDependency, actor: Manager
) -> AccountResponse:
    return account_response(
        await service.change_account_status(account_id, AccountStatus.APPROVED, actor, None)
    )


@router.post(
    "/accounts/{account_id}/reject", tags=["Admin Patient Accounts"], response_model=AccountResponse
)
async def reject_account(
    account_id: int, payload: StatusChange, service: PatientServiceDependency, actor: Manager
) -> AccountResponse:
    return account_response(
        await service.change_account_status(
            account_id, AccountStatus.REJECTED, actor, payload.reason
        )
    )


@router.post(
    "/accounts/{account_id}/suspend",
    tags=["Admin Patient Accounts"],
    response_model=AccountResponse,
)
async def suspend_account(
    account_id: int, payload: StatusChange, service: PatientServiceDependency, actor: Manager
) -> AccountResponse:
    return account_response(
        await service.change_account_status(
            account_id, AccountStatus.SUSPENDED, actor, payload.reason
        )
    )


@router.post(
    "/accounts/{account_id}/reactivate",
    tags=["Admin Patient Accounts"],
    response_model=AccountResponse,
)
async def reactivate_account(
    account_id: int, service: PatientServiceDependency, actor: Manager
) -> AccountResponse:
    return account_response(
        await service.change_account_status(account_id, AccountStatus.APPROVED, actor, None)
    )


@router.get(
    "/{record_id}",
    tags=["Admin Patients", "User Profile"],
    response_model=PatientRecordResponse,
    responses=problem_documentation(403, 404),
)
async def get_record(
    record_id: PatientID, service: PatientServiceDependency, actor: CurrentUser
) -> PatientRecordResponse:
    return patient_response(await service.get_record(record_id, actor))
