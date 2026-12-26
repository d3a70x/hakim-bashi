"""Database operations for clinical notes, problem categories, templates, and prescriptions."""

from typing import Any

from app.modules.clinical.models import (
    ClinicalOption,
    Examination,
    ExaminationAmendment,
    ExaminationProblem,
    ExaminationRecommendation,
    MedicalProblemCategory,
    Prescription,
    PrescriptionItem,
    RecommendationTemplate,
)


class ClinicalRepository:
    async def options(self, kind: str, active_only: bool):
        query = ClinicalOption.filter(kind=kind)
        if active_only:
            query = query.filter(active=True)
        return await query.order_by("name")

    async def option(self, option_id: int):
        return await ClinicalOption.get_or_none(id=option_id)

    async def create_option(self, values: dict[str, Any]):
        return await ClinicalOption.create(**values)

    async def create_examination(self, values: dict[str, Any]) -> Examination:
        return await Examination.create(**values)

    async def examination(self, examination_id: int) -> Examination | None:
        return (
            await Examination.get_or_none(id=examination_id)
            .select_related("patient", "doctor", "appointment")
            .prefetch_related("problems__category", "recommendations")
        )

    async def examinations(
        self,
        patient_id: int | None,
        finalized_only: bool,
        doctor_id: int | None = None,
    ) -> list[Examination]:
        query = (
            Examination.all()
            .select_related("doctor", "patient")
            .prefetch_related("problems__category")
        )
        if patient_id is not None:
            query = query.filter(patient_id=patient_id)
        if doctor_id is not None:
            query = query.filter(doctor_id=doctor_id)
        if finalized_only:
            query = query.filter(status__in=("FINALIZED", "AMENDED"))
        return await query.order_by("-visit_at")

    async def update_examination(self, row: Examination, values: dict[str, Any]) -> None:
        for key, value in values.items():
            setattr(row, key, value)
        await row.save()

    async def replace_problems(self, row: Examination, problems: list[dict[str, Any]]) -> None:
        await ExaminationProblem.filter(examination_id=row.id).delete()
        for values in problems:
            await ExaminationProblem.create(examination_id=row.id, **values)

    async def templates(
        self, temperament=None, include_inactive: bool = False
    ) -> list[RecommendationTemplate]:
        query = RecommendationTemplate.all()
        if not include_inactive:
            query = query.filter(active=True)
        if temperament is not None:
            query = query.filter(temperament=temperament)
        return await query.order_by("temperament", "category", "id")

    async def create_template(self, values: dict[str, Any]) -> RecommendationTemplate:
        return await RecommendationTemplate.create(**values)

    async def template(self, template_id: int) -> RecommendationTemplate | None:
        return await RecommendationTemplate.get_or_none(id=template_id)

    async def categories(self, active_only: bool = False) -> list[MedicalProblemCategory]:
        query = MedicalProblemCategory.all()
        if active_only:
            query = query.filter(active=True)
        return await query.order_by("name")

    async def create_category(self, values: dict[str, Any]) -> MedicalProblemCategory:
        return await MedicalProblemCategory.create(**values)

    async def category(self, category_id: int) -> MedicalProblemCategory | None:
        return await MedicalProblemCategory.get_or_none(id=category_id)

    async def create_prescription(self, values: dict[str, Any]) -> Prescription:
        return await Prescription.create(**values)

    async def prescription(
        self, prescription_id: int, finalized_only: bool = False
    ) -> Prescription | None:
        query = Prescription.all()
        if finalized_only:
            query = query.filter(status="FINALIZED")
        return (
            await query.get_or_none(id=prescription_id)
            .select_related("patient", "examination", "doctor")
            .prefetch_related("items")
        )

    async def patient_prescriptions(self, patient_id: int) -> list[Prescription]:
        return (
            await Prescription.filter(
                patient_id=patient_id, status="FINALIZED", patient_visible=True
            )
            .prefetch_related("items")
            .order_by("-created_at")
        )

    async def list_prescriptions(self, patient_id: int | None, doctor_id: int | None):
        query = Prescription.all().select_related("patient")
        if patient_id is not None:
            query = query.filter(patient_id=patient_id)
        if doctor_id is not None:
            query = query.filter(doctor_id=doctor_id)
        return await query.order_by("-created_at")

    async def examination_prescriptions(self, examination_id: int) -> list[Prescription]:
        return (
            await Prescription.filter(examination_id=examination_id)
            .prefetch_related("items")
            .order_by("-created_at")
        )

    async def create_item(self, values: dict[str, Any]) -> PrescriptionItem:
        return await PrescriptionItem.create(**values)

    async def item(self, prescription_id: int, item_id: int) -> PrescriptionItem | None:
        return await PrescriptionItem.get_or_none(id=item_id, prescription_id=prescription_id)

    async def delete_item(self, row: PrescriptionItem) -> None:
        await row.delete()

    async def prescription_has_items(self, prescription_id: int) -> bool:
        return await PrescriptionItem.filter(prescription_id=prescription_id).exists()

    async def amendment(self, values: dict[str, Any]) -> None:
        await ExaminationAmendment.create(**values)

    async def set_recommendations(self, examination_id: int, rows: list[dict[str, Any]]) -> None:
        await ExaminationRecommendation.filter(examination_id=examination_id).delete()
        for values in rows:
            await ExaminationRecommendation.create(examination_id=examination_id, **values)
