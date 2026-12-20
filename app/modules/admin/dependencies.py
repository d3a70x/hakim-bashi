"""Administrator service composition."""

from typing import Annotated

from fastapi import Depends, Request

from app.core.lifespan import get_runtime
from app.modules.admin.repository import AdminRepository
from app.modules.admin.service import AdminService
from app.modules.appointments.dependencies import get_appointment_service


async def get_admin_service(request: Request) -> AdminService:
    return AdminService(
        AdminRepository(), get_runtime(request.app).settings, await get_appointment_service(request)
    )


AdminServiceDependency = Annotated[AdminService, Depends(get_admin_service)]
