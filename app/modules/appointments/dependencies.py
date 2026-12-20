"""Appointment service composition and transaction provider."""

from typing import Annotated

from fastapi import Depends, Request
from tortoise.transactions import in_transaction

from app.core.lifespan import get_runtime
from app.modules.appointments.repository import AppointmentRepository
from app.modules.appointments.service import AppointmentService
from app.modules.notifications.sms import create_sms_provider


async def get_appointment_service(request: Request) -> AppointmentService:
    runtime = get_runtime(request.app)
    return AppointmentService(
        AppointmentRepository(),
        runtime.settings,
        in_transaction,
        create_sms_provider(runtime.settings),
    )


AppointmentServiceDependency = Annotated[AppointmentService, Depends(get_appointment_service)]
