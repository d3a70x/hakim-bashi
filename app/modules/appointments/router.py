"""Schedule management, availability, and appointment routes."""

from datetime import date, time, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Path, Query, status

from app.core.calendars import jalali_date, parse_calendar_date
from app.core.error_handlers import problem_documentation
from app.core.exceptions import AuthorizationError, BusinessRuleError
from app.modules.appointments.dependencies import AppointmentServiceDependency
from app.modules.appointments.models import AppointmentStatus, SchedulePeriod
from app.modules.appointments.schemas import (
    AppointmentPage,
    AppointmentResponse,
    AppointmentStatusChange,
    AppointmentWrite,
    AvailabilityResponse,
    AvailabilitySlot,
    AvailableDay,
    BookableDoctor,
    CloseDayConflicts,
    CloseDayRequest,
    ClosureResponse,
    PatientAppointmentWrite,
    RescheduleRequest,
    SchedulePeriodResponse,
    SchedulePeriodWrite,
)
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.auth.models import Role, UserRecord
from app.modules.patients.dependencies import PatientServiceDependency
from app.modules.patients.models import MedicalRecord

router = APIRouter(prefix="/appointments")
AppointmentID = Annotated[int, Path(ge=1)]
DoctorOrAdmin = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]
ReceptionOrAdmin = Annotated[
    UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR, Role.RECEPTIONIST))
]
Manager = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]


def closure_doctor(actor: UserRecord, doctor_id: int | None) -> int | None:
    if actor.role == Role.DOCTOR:
        if doctor_id not in (None, actor.id):
            raise AuthorizationError("You do not have access to this doctor's schedule.")
        return actor.id
    return doctor_id


def closure_date(value: str, calendar: str) -> date:
    try:
        return parse_calendar_date(value, calendar=calendar)
    except ValueError:
        raise BusinessRuleError("Invalid closure date.") from None


@router.get("/doctors", tags=["User Appointments", "Admin Appointments"])
async def bookable_doctors(service: AppointmentServiceDependency) -> list[BookableDoctor]:
    return [
        BookableDoctor(id=doctor.id, name=f"{doctor.first_name} {doctor.last_name}")
        for doctor in await service.bookable_doctors()
    ]


def period_response(row: SchedulePeriod) -> SchedulePeriodResponse:
    return SchedulePeriodResponse(
        id=row.id,
        doctor_id=row.doctor_id,
        weekday=row.weekday,
        specific_date=row.specific_date,
        starts_at=time.fromisoformat(row.starts_at),
        ends_at=time.fromisoformat(row.ends_at),
        appointment_minutes=row.appointment_minutes,
        visit_type=row.visit_type,
        breaks=row.breaks,
        active=row.active,
    )


def appointment_response(row) -> AppointmentResponse:
    return AppointmentResponse(
        id=row.id,
        patient_id=row.patient_id,
        patient_record_number=row.patient.record_number,
        patient_name=f"{row.patient.first_name} {row.patient.last_name}",
        doctor_id=row.doctor_id,
        doctor_name=f"{row.doctor.first_name} {row.doctor.last_name}",
        starts_at=row.starts_at,
        ends_at=row.ends_at,
        visit_type=row.visit_type,
        status=row.status,
        patient_note=row.patient_note,
        purpose=row.purpose,
    )


@router.post(
    "/schedule", tags=["Admin Appointments"], response_model=SchedulePeriodResponse, status_code=201
)
async def create_schedule(
    payload: SchedulePeriodWrite, service: AppointmentServiceDependency, actor: Manager
) -> SchedulePeriodResponse:
    closure_doctor(actor, payload.doctor_id)
    values = payload.model_dump()
    values["breaks"] = [item.model_dump(mode="json") for item in payload.breaks]
    return period_response(await service.create_period(values))


@router.get("/schedule", tags=["Admin Appointments"], response_model=list[SchedulePeriodResponse])
async def list_schedule(
    service: AppointmentServiceDependency,
    actor: ReceptionOrAdmin,
    doctor_id: int | None = Query(default=None, gt=0),
) -> list[SchedulePeriodResponse]:
    return [period_response(row) for row in await service.periods(closure_doctor(actor, doctor_id))]


@router.delete(
    "/schedule/{period_id}", tags=["Admin Appointments"], status_code=status.HTTP_204_NO_CONTENT
)
async def delete_schedule(
    period_id: int, service: AppointmentServiceDependency, actor: Manager
) -> None:
    await service.delete_period(period_id, actor.id if actor.role == Role.DOCTOR else None)


@router.get(
    "/availability",
    tags=["Admin Appointments", "User Appointments"],
    response_model=AvailabilityResponse,
    responses=problem_documentation(404, 422),
)
async def availability(
    service: AppointmentServiceDependency,
    doctor_id: Annotated[int, Query(gt=0)],
    start_date: str,
    days: Annotated[int, Query(ge=1, le=90)] = 28,
    calendar: Literal["gregorian", "jalali"] = "jalali",
) -> AvailabilityResponse:
    rows = await service.availability(doctor_id, start_date, days, calendar)
    return AvailabilityResponse(
        doctor_id=doctor_id,
        calendar=calendar,
        days=[
            AvailableDay(
                date_iso=str(row["date_iso"]),
                date_jalali=str(row["date_jalali"]),
                weekday=int(row["weekday"]),
                slots=[AvailabilitySlot.model_validate(slot) for slot in row["slots"]],
                states=row["states"],
            )
            for row in rows
        ],
    )


@router.post(
    "",
    tags=["Admin Appointments"],
    response_model=AppointmentResponse,
    status_code=201,
    responses=problem_documentation(404, 409),
)
async def manual_appointment(
    payload: AppointmentWrite, service: AppointmentServiceDependency, actor: ReceptionOrAdmin
) -> AppointmentResponse:
    row = await service.book(
        patient_id=payload.patient_id,
        doctor_id=payload.doctor_id,
        starts_at=payload.starts_at,
        visit_type=payload.visit_type,
        patient_note=payload.patient_note,
        purpose=payload.purpose,
        actor=actor,
        manual=True,
    )
    return appointment_response(row)


@router.post("/me", tags=["User Appointments"], response_model=AppointmentResponse, status_code=201)
async def book_appointment(
    payload: PatientAppointmentWrite,
    service: AppointmentServiceDependency,
    patients: PatientServiceDependency,
    actor: CurrentUser,
) -> AppointmentResponse:
    if actor.role != Role.PATIENT:
        from app.core.exceptions import AuthorizationError

        raise AuthorizationError("Patient sign-in is required to book an appointment.")
    patient = await patients.booking_record(actor)
    row = await service.book(
        patient_id=patient.id,
        doctor_id=payload.doctor_id,
        starts_at=payload.starts_at,
        visit_type=payload.visit_type,
        patient_note=payload.patient_note,
        purpose=payload.purpose,
        actor=actor,
        manual=False,
    )
    return appointment_response(row)


@router.get("", tags=["Admin Appointments", "User Appointments"], response_model=AppointmentPage)
async def list_appointments(
    service: AppointmentServiceDependency,
    actor: CurrentUser,
    doctor_id: int | None = Query(default=None, gt=0),
    appointment_status: Annotated[AppointmentStatus | None, Query(alias="status")] = None,
    start: str | None = None,
    end: str | None = None,
    calendar: Literal["gregorian", "jalali"] = "jalali",
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> AppointmentPage:
    if actor.role == Role.PATIENT:
        record = await MedicalRecord.get_or_none(account_id=actor.id, archived_at=None)
        patient_id = record.id if record else -1
        doctor_id = None
    else:
        patient_id = None
        if actor.role == Role.DOCTOR:
            doctor_id = actor.id
    start_day = None if start is None else parse_calendar_date(start, calendar=calendar)
    end_day = None if end is None else parse_calendar_date(end, calendar=calendar)
    start_dt = None if start_day is None else service.local_datetime(start_day)
    end_dt = None if end_day is None else service.local_datetime(end_day + timedelta(days=1))
    rows, total = await service.list(
        patient_id=patient_id,
        doctor_id=doctor_id,
        status=appointment_status,
        start=start_dt,
        end=end_dt,
        limit=limit,
        offset=offset,
        newest_first=actor.role != Role.PATIENT,
    )
    return AppointmentPage(
        items=[appointment_response(row) for row in rows], total=total, limit=limit, offset=offset
    )


@router.get(
    "/{appointment_id}",
    tags=["Admin Appointments", "User Appointments"],
    response_model=AppointmentResponse,
)
async def get_appointment(
    appointment_id: AppointmentID, service: AppointmentServiceDependency, actor: CurrentUser
) -> AppointmentResponse:
    row = await service.get(appointment_id, actor)
    return appointment_response(row)


@router.post(
    "/{appointment_id}/confirm", tags=["Admin Appointments"], response_model=AppointmentResponse
)
async def confirm_appointment(
    appointment_id: AppointmentID, service: AppointmentServiceDependency, actor: ReceptionOrAdmin
) -> AppointmentResponse:
    return appointment_response(
        await service.change_status(appointment_id, AppointmentStatus.CONFIRMED, actor, None)
    )


@router.post(
    "/{appointment_id}/check-in", tags=["Admin Appointments"], response_model=AppointmentResponse
)
async def check_in(
    appointment_id: AppointmentID, service: AppointmentServiceDependency, actor: ReceptionOrAdmin
) -> AppointmentResponse:
    return appointment_response(
        await service.change_status(appointment_id, AppointmentStatus.CHECKED_IN, actor, None)
    )


@router.post(
    "/{appointment_id}/complete", tags=["Admin Appointments"], response_model=AppointmentResponse
)
async def complete(
    appointment_id: AppointmentID, service: AppointmentServiceDependency, actor: DoctorOrAdmin
) -> AppointmentResponse:
    return appointment_response(
        await service.change_status(appointment_id, AppointmentStatus.COMPLETED, actor, None)
    )


@router.post(
    "/{appointment_id}/no-show", tags=["Admin Appointments"], response_model=AppointmentResponse
)
async def no_show(
    appointment_id: AppointmentID, service: AppointmentServiceDependency, actor: ReceptionOrAdmin
) -> AppointmentResponse:
    return appointment_response(
        await service.change_status(appointment_id, AppointmentStatus.NO_SHOW, actor, None)
    )


@router.post(
    "/{appointment_id}/cancel",
    tags=["Admin Appointments", "User Appointments"],
    response_model=AppointmentResponse,
)
async def cancel(
    appointment_id: AppointmentID,
    payload: AppointmentStatusChange,
    service: AppointmentServiceDependency,
    actor: CurrentUser,
) -> AppointmentResponse:
    if actor.role == Role.PATIENT:
        row = await service.cancel_patient(appointment_id, actor, payload.reason)
    else:
        row = await service.change_status(
            appointment_id, AppointmentStatus.CANCELLED, actor, payload.reason
        )
    return appointment_response(row)


@router.post(
    "/{appointment_id}/reschedule",
    tags=["Admin Appointments", "User Appointments"],
    response_model=AppointmentResponse,
)
async def reschedule(
    appointment_id: AppointmentID,
    payload: RescheduleRequest,
    service: AppointmentServiceDependency,
    actor: CurrentUser,
) -> AppointmentResponse:
    return appointment_response(
        await service.reschedule_patient(appointment_id, payload.starts_at, actor, payload.reason)
    )


@router.post(
    "/schedule/close-day",
    tags=["Admin Appointments"],
    status_code=204,
    responses=problem_documentation(409),
)
async def close_day(
    payload: CloseDayRequest, service: AppointmentServiceDependency, actor: Manager
) -> None:
    await service.close_day(
        closure_date(payload.date, payload.calendar),
        closure_doctor(actor, payload.doctor_id),
        payload.appointment_ids,
        payload.reason,
        payload.starts_at,
        payload.ends_at,
    )


@router.get(
    "/schedule/close-day/conflicts", tags=["Admin Appointments"], response_model=CloseDayConflicts
)
async def close_day_conflicts(
    service: AppointmentServiceDependency,
    actor: Manager,
    day: str,
    calendar: Literal["gregorian", "jalali"] = "jalali",
    doctor_id: int | None = Query(default=None, gt=0),
    starts_at: time | None = None,
    ends_at: time | None = None,
) -> CloseDayConflicts:
    parsed_day = closure_date(day, calendar)
    rows = await service.close_day_conflicts(
        parsed_day, closure_doctor(actor, doctor_id), starts_at, ends_at
    )
    return CloseDayConflicts(
        date_iso=parsed_day.isoformat(),
        date_jalali=jalali_date(parsed_day),
        appointments=[appointment_response(row) for row in rows],
    )


@router.get("/schedule/closures", tags=["Admin Appointments"])
async def list_closures(
    service: AppointmentServiceDependency,
    actor: Manager,
    doctor_id: int | None = Query(default=None, gt=0),
) -> list[ClosureResponse]:
    rows = await service.closures(closure_doctor(actor, doctor_id))
    return [ClosureResponse.model_validate(row, from_attributes=True) for row in rows]


@router.delete("/schedule/closures/{closure_id}", tags=["Admin Appointments"], status_code=204)
async def delete_closure(
    closure_id: int, service: AppointmentServiceDependency, actor: Manager
) -> None:
    await service.delete_closure(closure_id, actor.id if actor.role == Role.DOCTOR else None)
