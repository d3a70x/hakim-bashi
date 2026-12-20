"""Bearer identity and centralized role checks at the HTTP boundary."""

from collections.abc import Awaitable, Callable
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.lifespan import Runtime, get_runtime
from app.modules.auth.models import AccountStatus, Role, UserRecord
from app.modules.auth.security import verify_access_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> UserRecord:
    if credentials is None:
        raise AuthenticationError("Sign-in is required.")
    runtime: Runtime = get_runtime(request.app)
    claims = verify_access_token(credentials.credentials, runtime.settings)
    user = await UserRecord.get_or_none(id=int(claims["sub"]))
    if user is None or not user.active or user.status != AccountStatus.APPROVED:
        raise AuthenticationError("This account cannot access protected services.")
    if user.role.value != claims["role"]:
        raise AuthenticationError("The access token is invalid or expired.")
    return user


CurrentUser = Annotated[UserRecord, Depends(get_current_user)]


def require_roles(*roles: Role) -> Callable[..., Awaitable[UserRecord]]:
    async def check(user: CurrentUser) -> UserRecord:
        if user.role not in roles:
            raise AuthorizationError("You do not have permission to perform this action.")
        return user

    return check
