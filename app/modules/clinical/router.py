"""Doctor clinical workflows and patient-visible finalized records."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.core.calendars import jalali_date
from app.core.exceptions import AuthorizationError
from app.modules.admin.dependencies import AdminServiceDependency
from app.modules.auth.dependencies import CurrentUser, require_roles
from app.modules.auth.models import Role, UserRecord
from app.modules.clinical.dependencies import ClinicalServiceDependency
from app.modules.clinical.models import Examination, Prescription
from app.modules.clinical.schemas import (
    ClinicalOptionKind,
    ClinicalOptionResponse,
    ClinicalOptionWrite,
    ExaminationAmendmentRequest,
    ExaminationResponse,
    ExaminationWrite,
    PatientExaminationResponse,
    PatientPrescriptionItemResponse,
    PatientPrescriptionResponse,
    PrescriptionCreate,
    PrescriptionItemPatch,
    PrescriptionItemResponse,
    PrescriptionItemWrite,
    PrescriptionListItem,
    PrescriptionResponse,
    ProblemCategoryPatch,
    ProblemCategoryResponse,
    ProblemCategoryWrite,
    TemplatePatch,
    TemplateResponse,
    TemplateWrite,
)
from app.modules.documents.render import prescription_pdf

router = APIRouter()
RecordID = Annotated[int, Path(ge=1)]
Doctor = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]
Manager = Annotated[
    UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR, Role.RECEPTIONIST))
]


@router.get("/clinical-options/{kind}", tags=["Admin Clinical Settings"])
async def clinical_options(
    kind: ClinicalOptionKind,
    service: ClinicalServiceDependency,
    _: Manager,
    active_only: bool = True,
) -> list[ClinicalOptionResponse]:
    return [
        ClinicalOptionResponse.model_validate(row)
        for row in await service.options(kind, active_only)
    ]


@router.post("/clinical-options/{kind}", tags=["Admin Clinical Settings"], status_code=201)
async def create_clinical_option(
    kind: ClinicalOptionKind,
    payload: ClinicalOptionWrite,
    service: ClinicalServiceDependency,
    _: Doctor,
) -> ClinicalOptionResponse:
    return ClinicalOptionResponse.model_validate(
        await service.save_option(kind, payload.model_dump())
    )


@router.put("/clinical-options/{kind}/{option_id}", tags=["Admin Clinical Settings"])
async def update_clinical_option(
    kind: ClinicalOptionKind,
    option_id: RecordID,
    payload: ClinicalOptionWrite,
    service: ClinicalServiceDependency,
    _: Doctor,
) -> ClinicalOptionResponse:
    return ClinicalOptionResponse.model_validate(
        await service.save_option(kind, payload.model_dump(), option_id)
    )


@router.delete(
    "/clinical-options/{kind}/{option_id}", status_code=204, tags=["Admin Clinical Settings"]
)
async def remove_clinical_option(
    kind: ClinicalOptionKind, option_id: RecordID, service: ClinicalServiceDependency, _: Doctor
) -> Response:
    await service.remove_option(kind, option_id)
    return Response(status_code=204)


def examination_response(row: Examination) -> ExaminationResponse:
    return ExaminationResponse(
        id=row.id,
        patient_id=row.patient_id,
        patient_name=f"{row.patient.first_name} {row.patient.last_name}",
        doctor_id=row.doctor_id,
        appointment_id=row.appointment_id,
        visit_type=row.visit_type,
        visit_at=row.visit_at,
        reason=row.reason,
        medical_history=row.medical_history,
        conditions=row.conditions,
        allergies=row.allergies,
        symptoms=row.symptoms,
        observations=row.observations,
        primary_temperament=row.primary_temperament,
        secondary_temperament=row.secondary_temperament,
        temperament_notes=row.temperament_notes,
        diagnosis=row.diagnosis,
        treatment_recommendations=row.treatment_recommendations,
        follow_up_date=row.follow_up_date,
        follow_up_date_jalali=(
            jalali_date(row.follow_up_date) if row.follow_up_date is not None else None
        ),
        private_notes=row.private_notes,
        status=row.status,
        problems=[
            {
                "id": problem.id,
                "category_id": problem.category_id,
                "category": problem.category.name,
                "title": problem.title,
                "anatomical_location": problem.anatomical_location,
                "spinal_region": problem.spinal_region,
                "vertebrae": problem.vertebrae,
                "severity": problem.severity,
                "observations": problem.observations,
                "notes": problem.notes,
            }
            for problem in row.problems
        ],
        created_at=row.created_at,
        finalized_at=row.finalized_at,
    )


def patient_exam_response(row: Examination) -> PatientExaminationResponse:
    return PatientExaminationResponse(
        id=row.id,
        visit_type=row.visit_type,
        visit_at=row.visit_at,
        doctor_name=f"{row.doctor.first_name} {row.doctor.last_name}",
        reason=row.reason,
        symptoms=row.symptoms,
        observations=row.observations,
        primary_temperament=row.primary_temperament,
        diagnosis=row.diagnosis,
        treatment_recommendations=row.treatment_recommendations,
        follow_up_date=row.follow_up_date,
        follow_up_date_jalali=(
            jalali_date(row.follow_up_date) if row.follow_up_date is not None else None
        ),
        problems=[
            {
                "category": problem.category.name,
                "title": problem.title,
                "anatomical_location": problem.anatomical_location,
                "spinal_region": problem.spinal_region,
                "severity": problem.severity,
                "observations": problem.observations,
            }
            for problem in row.problems
        ],
    )


def prescription_response(row: Prescription) -> PrescriptionResponse:
    return PrescriptionResponse(
        id=row.id,
        prescription_number=row.prescription_number,
        patient_id=row.patient_id,
        examination_id=row.examination_id,
        doctor_id=row.doctor_id,
        status=row.status.value,
        notes=row.notes,
        created_at=row.created_at,
        finalized_at=row.finalized_at,
        items=[
            PrescriptionItemResponse(
                id=item.id,
                medication_id=item.medication_id,
                medication_name=item.medication_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                dosage=item.dosage,
                frequency=item.frequency,
                timing=item.timing,
                duration_days=item.duration_days,
                administration_method=item.administration_method,
                instructions=item.instructions,
            )
            for item in row.items
        ],
    )


@router.post(
    "/examinations",
    tags=["Admin Examinations"],
    response_model=ExaminationResponse,
    status_code=201,
)
async def create_examination(
    payload: ExaminationWrite, service: ClinicalServiceDependency, actor: Doctor
) -> ExaminationResponse:
    row = await service.create_examination(actor, payload.model_dump())
    return examination_response(row)


@router.get("/examinations", tags=["Admin Examinations"], response_model=list[ExaminationResponse])
async def list_examinations(
    service: ClinicalServiceDependency,
    actor: Doctor,
    patient_id: int | None = Query(default=None, gt=0),
) -> list[ExaminationResponse]:
    return [examination_response(row) for row in await service.list_examinations(patient_id, actor)]


@router.get(
    "/examinations/me", tags=["User Examinations"], response_model=list[PatientExaminationResponse]
)
async def my_examinations(
    service: ClinicalServiceDependency, actor: CurrentUser
) -> list[PatientExaminationResponse]:
    if actor.role != Role.PATIENT:
        raise AuthorizationError("Patient sign-in is required.")
    return [patient_exam_response(row) for row in await service.patient_examinations(actor.id)]


@router.get(
    "/examinations/{examination_id}",
    tags=["Admin Examinations"],
    response_model=ExaminationResponse,
)
async def get_examination(
    examination_id: RecordID, service: ClinicalServiceDependency, actor: Doctor
) -> ExaminationResponse:
    return examination_response(await service.examination(examination_id, actor))


@router.put(
    "/examinations/{examination_id}",
    tags=["Admin Examinations"],
    response_model=ExaminationResponse,
)
async def update_examination(
    examination_id: RecordID,
    payload: ExaminationWrite,
    service: ClinicalServiceDependency,
    actor: Doctor,
) -> ExaminationResponse:
    return examination_response(
        await service.update_examination(examination_id, actor, payload.model_dump())
    )


@router.post(
    "/examinations/{examination_id}/finalize",
    tags=["Admin Examinations"],
    response_model=ExaminationResponse,
)
async def finalize_examination(
    examination_id: RecordID, service: ClinicalServiceDependency, actor: Doctor
) -> ExaminationResponse:
    return examination_response(await service.finalize_examination(examination_id, actor))


@router.post(
    "/examinations/{examination_id}/amend",
    tags=["Admin Examinations"],
    response_model=ExaminationResponse,
)
async def amend_examination(
    examination_id: RecordID,
    payload: ExaminationAmendmentRequest,
    service: ClinicalServiceDependency,
    actor: Doctor,
) -> ExaminationResponse:
    values = payload.model_dump(exclude={"reason"})
    return examination_response(
        await service.amend_examination(examination_id, actor, payload.reason, values)
    )


@router.get(
    "/temperament-templates",
    tags=["Admin Clinical Settings"],
    response_model=list[TemplateResponse],
)
async def temperament_templates(
    service: ClinicalServiceDependency,
    actor: Manager,
    temperament: str | None = None,
    include_inactive: bool = False,
) -> list[TemplateResponse]:
    if include_inactive and actor.role == Role.RECEPTIONIST:
        raise AuthorizationError("Receptionists cannot view inactive clinical templates.")
    return [
        TemplateResponse.model_validate(row)
        for row in await service.templates(temperament, include_inactive)
    ]


@router.post(
    "/temperament-templates",
    tags=["Admin Clinical Settings"],
    response_model=TemplateResponse,
    status_code=201,
)
async def create_template(
    payload: TemplateWrite, service: ClinicalServiceDependency, actor: Doctor
) -> TemplateResponse:
    return TemplateResponse.model_validate(
        await service.create_template(actor, payload.model_dump())
    )


@router.patch(
    "/temperament-templates/{template_id}",
    tags=["Admin Clinical Settings"],
    response_model=TemplateResponse,
)
async def deactivate_template(
    template_id: RecordID, active: bool, service: ClinicalServiceDependency, _: Doctor
) -> TemplateResponse:
    return TemplateResponse.model_validate(await service.set_template_active(template_id, active))


@router.put(
    "/temperament-templates/{template_id}",
    tags=["Admin Clinical Settings"],
    response_model=TemplateResponse,
)
async def update_template(
    template_id: RecordID,
    payload: TemplatePatch,
    service: ClinicalServiceDependency,
    _: Doctor,
) -> TemplateResponse:
    return TemplateResponse.model_validate(
        await service.update_template(template_id, payload.model_dump(exclude_unset=True))
    )


@router.get(
    "/problem-categories",
    tags=["Admin Clinical Settings"],
    response_model=list[ProblemCategoryResponse],
)
async def problem_categories(
    service: ClinicalServiceDependency, _: Manager, active_only: bool = False
) -> list[ProblemCategoryResponse]:
    return [
        ProblemCategoryResponse.model_validate(row) for row in await service.categories(active_only)
    ]


@router.post(
    "/problem-categories",
    tags=["Admin Clinical Settings"],
    response_model=ProblemCategoryResponse,
    status_code=201,
)
async def create_problem_category(
    payload: ProblemCategoryWrite, service: ClinicalServiceDependency, _: Doctor
) -> ProblemCategoryResponse:
    return ProblemCategoryResponse.model_validate(
        await service.create_category(payload.model_dump())
    )


@router.patch(
    "/problem-categories/{category_id}",
    tags=["Admin Clinical Settings"],
    response_model=ProblemCategoryResponse,
)
async def deactivate_problem_category(
    category_id: RecordID, active: bool, service: ClinicalServiceDependency, _: Doctor
) -> ProblemCategoryResponse:
    return ProblemCategoryResponse.model_validate(
        await service.set_category_active(category_id, active)
    )


@router.put(
    "/problem-categories/{category_id}",
    tags=["Admin Clinical Settings"],
    response_model=ProblemCategoryResponse,
)
async def update_problem_category(
    category_id: RecordID,
    payload: ProblemCategoryPatch,
    service: ClinicalServiceDependency,
    _: Doctor,
) -> ProblemCategoryResponse:
    return ProblemCategoryResponse.model_validate(
        await service.update_category(category_id, payload.model_dump(exclude_unset=True))
    )


@router.post(
    "/prescriptions",
    tags=["Admin Prescriptions"],
    response_model=PrescriptionResponse,
    status_code=201,
)
async def create_prescription(
    payload: PrescriptionCreate, service: ClinicalServiceDependency, actor: Doctor
) -> PrescriptionResponse:
    return prescription_response(
        await service.create_prescription(actor, payload.examination_id, payload.notes)
    )


@router.get(
    "/prescription-list", tags=["Admin Prescriptions"], response_model=list[PrescriptionListItem]
)
async def prescription_list(
    service: ClinicalServiceDependency,
    actor: Doctor,
    patient_id: int | None = Query(default=None, gt=0),
) -> list[PrescriptionListItem]:
    return [
        PrescriptionListItem(
            id=row.id,
            prescription_number=row.prescription_number,
            patient_id=row.patient_id,
            patient_name=f"{row.patient.first_name} {row.patient.last_name}",
            examination_id=row.examination_id,
            status=row.status.value,
            created_at=row.created_at,
        )
        for row in await service.list_prescriptions(patient_id, actor)
    ]


@router.get(
    "/prescriptions", tags=["Admin Prescriptions"], response_model=list[PrescriptionResponse]
)
async def examination_prescriptions(
    service: ClinicalServiceDependency,
    actor: Doctor,
    examination_id: int = Query(gt=0),
) -> list[PrescriptionResponse]:
    return [
        prescription_response(row)
        for row in await service.examination_prescriptions(examination_id, actor)
    ]


@router.get(
    "/prescriptions/me",
    tags=["User Prescriptions"],
    response_model=list[PatientPrescriptionResponse],
)
async def my_prescriptions(
    service: ClinicalServiceDependency, actor: CurrentUser
) -> list[PatientPrescriptionResponse]:
    if actor.role != Role.PATIENT:
        raise AuthorizationError("Patient sign-in is required.")
    rows = await service.patient_prescriptions(actor.id)
    return [
        PatientPrescriptionResponse(
            id=row.id,
            prescription_number=row.prescription_number,
            created_at=row.created_at,
            notes=row.notes,
            items=[
                PatientPrescriptionItemResponse(
                    id=item.id,
                    medication_id=item.medication_id,
                    medication_name=item.medication_name,
                    quantity=item.quantity,
                    dosage=item.dosage,
                    frequency=item.frequency,
                    timing=item.timing,
                    duration_days=item.duration_days,
                    administration_method=item.administration_method,
                    instructions=item.instructions,
                )
                for item in row.items
            ],
        )
        for row in rows
    ]


@router.get(
    "/prescriptions/{prescription_id}/pdf", tags=["Admin Prescriptions", "User Prescriptions"]
)
async def download_prescription_pdf(
    prescription_id: RecordID,
    service: ClinicalServiceDependency,
    admin_service: AdminServiceDependency,
    actor: CurrentUser,
) -> Response:
    if actor.role == Role.PATIENT:
        row = await service.patient_prescription(actor.id, prescription_id)
    else:
        row = await service.prescription(prescription_id, actor, finalized_only=True)
    clinic = await admin_service.settings_record()
    data = prescription_pdf(
        clinic_name=clinic.clinic_name,
        clinic_phone=clinic.phone,
        clinic_address=clinic.address,
        paper_size=clinic.document_paper_size,
        patient_name=f"{row.patient.first_name} {row.patient.last_name}",
        record_number=row.patient.record_number,
        doctor_name=f"{row.doctor.first_name} {row.doctor.last_name}",
        issued_on=(row.finalized_at or row.created_at).date(),
        prescription_number=row.prescription_number,
        notes=row.notes,
        items=[
            {
                "medication_name": item.medication_name,
                "quantity": item.quantity,
                "dosage": item.dosage,
                "frequency": item.frequency,
                "timing": item.timing,
                "duration_days": item.duration_days,
                "administration_method": item.administration_method,
                "instructions": item.instructions,
            }
            for item in row.items
        ],
        recommendations=row.examination.treatment_recommendations,
    )
    return Response(
        data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{row.prescription_number}.pdf"'},
    )


@router.get(
    "/prescriptions/{prescription_id}",
    tags=["Admin Prescriptions"],
    response_model=PrescriptionResponse,
)
async def get_prescription(
    prescription_id: RecordID, service: ClinicalServiceDependency, actor: Doctor
) -> PrescriptionResponse:
    return prescription_response(await service.prescription(prescription_id, actor))


@router.post(
    "/prescriptions/{prescription_id}/items",
    tags=["Admin Prescriptions"],
    response_model=PrescriptionItemResponse,
    status_code=201,
)
async def add_prescription_item(
    prescription_id: RecordID,
    payload: PrescriptionItemWrite,
    service: ClinicalServiceDependency,
    actor: Doctor,
) -> PrescriptionItemResponse:
    item = await service.add_prescription_item(prescription_id, actor, payload.model_dump())
    return PrescriptionItemResponse.model_validate(item)


@router.patch(
    "/prescriptions/{prescription_id}/items/{item_id}",
    tags=["Admin Prescriptions"],
    response_model=PrescriptionItemResponse,
)
async def update_prescription_item(
    prescription_id: RecordID,
    item_id: RecordID,
    payload: PrescriptionItemPatch,
    service: ClinicalServiceDependency,
    actor: Doctor,
) -> PrescriptionItemResponse:
    row = await service.update_prescription_item(
        prescription_id, item_id, actor, payload.model_dump(exclude_unset=True)
    )
    return PrescriptionItemResponse.model_validate(row)


@router.post(
    "/prescriptions/{prescription_id}/items/{item_id}/restore-defaults",
    tags=["Admin Prescriptions"],
    response_model=PrescriptionItemResponse,
)
async def restore_prescription_defaults(
    prescription_id: RecordID,
    item_id: RecordID,
    service: ClinicalServiceDependency,
    actor: Doctor,
) -> PrescriptionItemResponse:
    return PrescriptionItemResponse.model_validate(
        await service.restore_defaults(prescription_id, item_id, actor)
    )


@router.delete(
    "/prescriptions/{prescription_id}/items/{item_id}",
    tags=["Admin Prescriptions"],
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_prescription_item(
    prescription_id: RecordID,
    item_id: RecordID,
    service: ClinicalServiceDependency,
    actor: Doctor,
) -> None:
    await service.remove_prescription_item(prescription_id, item_id, actor)


@router.post(
    "/prescriptions/{prescription_id}/finalize",
    tags=["Admin Prescriptions"],
    response_model=PrescriptionResponse,
)
async def finalize_prescription(
    prescription_id: RecordID, service: ClinicalServiceDependency, actor: Doctor
) -> PrescriptionResponse:
    return prescription_response(await service.finalize_prescription(prescription_id, actor))
