"""Administrator and patient authentication endpoints."""

from fastapi import APIRouter, status

from app.core.error_handlers import problem_documentation
from app.modules.auth.dependencies import CurrentUser
from app.modules.auth.dependencies_provider import AuthServiceDependency
from app.modules.auth.models import UserRecord
from app.modules.auth.schemas import (
    AdminLogin,
    MobileChangeRequest,
    MobileChangeVerify,
    PasswordChange,
    PatientLogin,
    PatientRegistration,
    RecoveryComplete,
    RecoveryRequest,
    RegistrationResponse,
    TokenPair,
    TokenRefresh,
    UserPublic,
)

router = APIRouter(prefix="/auth")


@router.post("/patients/register/request", tags=["User Auth"], status_code=202)
async def request_registration(
    payload: RecoveryRequest, service: AuthServiceDependency
) -> dict[str, str]:
    await service.request_registration(payload.mobile)
    return {"message": "Verification code sent."}


def public_user(user: UserRecord) -> UserPublic:
    return UserPublic(
        id=user.id,
        first_name=user.first_name,
        last_name=user.last_name,
        mobile=user.mobile,
        role=user.role.value,
        status=user.status.value,
        created_at=user.created_at,
    )


@router.post(
    "/admin/login",
    tags=["Admin Auth"],
    response_model=TokenPair,
    responses=problem_documentation(401, 429),
)
async def admin_login(payload: AdminLogin, service: AuthServiceDependency) -> TokenPair:
    return await service.login(payload.username, payload.password.get_secret_value(), admin=True)


@router.post(
    "/patients/register",
    tags=["User Auth"],
    status_code=status.HTTP_201_CREATED,
    response_model=RegistrationResponse,
    responses=problem_documentation(409, 422),
)
async def register_patient(
    payload: PatientRegistration, service: AuthServiceDependency
) -> RegistrationResponse:
    user = await service.register_patient(payload)
    return RegistrationResponse(
        user=public_user(user), message="Registration is awaiting clinic approval."
    )


@router.post(
    "/patients/login",
    tags=["User Auth"],
    response_model=TokenPair,
    responses=problem_documentation(401, 429),
)
async def patient_login(payload: PatientLogin, service: AuthServiceDependency) -> TokenPair:
    return await service.login(payload.mobile, payload.password.get_secret_value(), admin=False)


@router.post(
    "/refresh",
    tags=["Admin Auth", "User Auth"],
    response_model=TokenPair,
    responses=problem_documentation(401),
)
async def refresh(payload: TokenRefresh, service: AuthServiceDependency) -> TokenPair:
    return await service.refresh(payload.refresh_token.get_secret_value())


@router.post("/logout", tags=["Admin Auth", "User Auth"], status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: TokenRefresh, service: AuthServiceDependency, user: CurrentUser) -> None:
    await service.logout(payload.refresh_token.get_secret_value(), user.id)


@router.post(
    "/change-password", tags=["Admin Auth", "User Auth"], status_code=status.HTTP_204_NO_CONTENT
)
async def change_password(
    payload: PasswordChange, service: AuthServiceDependency, user: CurrentUser
) -> None:
    await service.change_password(
        user, payload.current_password.get_secret_value(), payload.new_password.get_secret_value()
    )


@router.post(
    "/recovery/request", tags=["Admin Auth", "User Auth"], status_code=status.HTTP_202_ACCEPTED
)
async def request_recovery(
    payload: RecoveryRequest, service: AuthServiceDependency
) -> dict[str, str]:
    await service.request_recovery(payload.mobile)
    return {"message": "If the account is eligible, a verification code has been sent."}


@router.post(
    "/recovery/complete", tags=["Admin Auth", "User Auth"], status_code=status.HTTP_204_NO_CONTENT
)
async def complete_recovery(payload: RecoveryComplete, service: AuthServiceDependency) -> None:
    await service.complete_recovery(
        payload.mobile, payload.code, payload.new_password.get_secret_value()
    )


@router.post(
    "/mobile-change/request", tags=["Admin Auth", "User Auth"], status_code=status.HTTP_202_ACCEPTED
)
async def request_mobile_change(
    payload: MobileChangeRequest, service: AuthServiceDependency, user: CurrentUser
) -> dict[str, str]:
    await service.start_mobile_change(user, payload.mobile)
    return {"message": "If the number is eligible, a verification code has been sent."}


@router.post(
    "/mobile-change/verify",
    tags=["Admin Auth", "User Auth"],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def verify_mobile_change(
    payload: MobileChangeVerify, service: AuthServiceDependency, user: CurrentUser
) -> None:
    await service.complete_mobile_change(user, payload.code)
