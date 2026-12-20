"""Auth service composition through application settings."""

from typing import Annotated

from fastapi import Depends, Request
from tortoise.transactions import in_transaction

from app.core.lifespan import get_runtime
from app.modules.auth.repository import AuthRepository
from app.modules.auth.service import AuthService
from app.modules.notifications.sms import create_sms_provider


async def get_auth_service(request: Request) -> AuthService:
    runtime = get_runtime(request.app)
    return AuthService(
        AuthRepository(), runtime.settings, create_sms_provider(runtime.settings), in_transaction
    )


AuthServiceDependency = Annotated[AuthService, Depends(get_auth_service)]
