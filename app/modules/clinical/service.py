"""Clinical workflows keep private notes and finalized snapshots behind doctor authorization."""

from datetime import UTC, datetime
from secrets import token_hex
from typing import Any

from app.core.exceptions import AuthorizationError, BusinessRuleError, ConflictError, NotFoundError
from app.modules.appointments.models import Appointment
from app.modules.auth.models import Role, UserRecord
from app.modules.clinical.models import (
    Examination,
    ExaminationStatus,
    Prescription,
    PrescriptionStatus,
    RecommendationCategory,
)
from app.modules.clinical.repository import ClinicalRepository
from app.modules.patients.models import MedicalRecord
from app.modules.pharmacy.models import Medication


class ClinicalService:
    def __init__(self, repository: ClinicalRepository) -> None:
        self.repository = repository

    async def options(self, kind: str, active_only: bool):
        return await self.repository.options(kind, active_only)

    async def save_option(self, kind: str, values: dict[str, Any], option_id: int | None = None):
        if any(
            row.name == values["name"] and row.id != option_id
            for row in await self.repository.options(kind, False)
        ):
            raise ConflictError("This clinical option already exists.")
        if option_id is None:
            return await self.repository.create_option({**values, "kind": kind})
        row = await self.repository.option(option_id)
        if row is None or row.kind != kind:
            raise NotFoundError("Clinical option not found.")
        row.name, row.active = values["name"], values["active"]
        await row.save()
        return row

    async def remove_option(self, kind: str, option_id: int) -> None:
        row = await self.repository.option(option_id)
        if row is None or row.kind != kind:
            raise NotFoundError("Clinical option not found.")
        row.active = False
        await row.save()

    async def validate_group(self, category: str) -> None:
        if category in set(RecommendationCategory):
            return
        if category.startswith("GROUP_") and category[6:].isdigit():
            row = await self.repository.option(int(category[6:]))
            if row and row.kind == "GROUP" and row.active:
                return
        raise BusinessRuleError("Recommendation group not found or inactive.")

    async def create_examination(self, actor: UserRecord, values: dict[str, Any]) -> Examination:
        if actor.role not in {Role.DOCTOR, Role.SUPER_ADMIN}:
            raise AuthorizationError("Only doctors can create examinations.")
        if await MedicalRecord.get_or_none(id=values["patient_id"], archived_at=None) is None:
            raise NotFoundError("Patient record not found.")
        appointment_id = values.get("appointment_id")
        if appointment_id is not None:
            appointment = await Appointment.get_or_none(
                id=appointment_id, patient_id=values["patient_id"]
            )
            if appointment is None:
                raise ConflictError("The appointment does not belong to this patient.")
            if actor.role == Role.DOCTOR and appointment.doctor_id != actor.id:
                raise AuthorizationError("You can only examine patients assigned to you.")
        problems = values.pop("problems", [])
        selections = values.pop("treatment_recommendations", [])
        values["doctor_id"] = actor.id
        values["status"] = ExaminationStatus.DRAFT
        row = await self.repository.create_examination(values)
        await self.repository.replace_problems(row, problems)
        await self._set_recommendations(row, selections)
        result = await self.repository.examination(row.id)
        assert result is not None
        return result

    async def update_examination(
        self, examination_id: int, actor: UserRecord, values: dict[str, Any]
    ) -> Examination:
        row = await self._editable_examination(examination_id, actor)
        values.pop("patient_id", None)
        values.pop("appointment_id", None)
        problems = values.pop("problems", [])
        selections = values.pop("treatment_recommendations", [])
        await self.repository.update_examination(row, values)
        await self.repository.replace_problems(row, problems)
        await self._set_recommendations(row, selections)
        result = await self.repository.examination(row.id)
        assert result is not None
        return result

    async def finalize_examination(self, examination_id: int, actor: UserRecord) -> Examination:
        row = await self._editable_examination(examination_id, actor)
        if (
            row.primary_temperament is not None
            and row.secondary_temperament == row.primary_temperament
        ):
            raise BusinessRuleError("Primary and secondary temperaments must differ.")
        row.status = ExaminationStatus.FINALIZED
        row.finalized_at = datetime.now(UTC)
        await row.save(update_fields=("status", "finalized_at", "updated_at"))
        result = await self.repository.examination(row.id)
        assert result is not None
        return result

    async def amend_examination(
        self, examination_id: int, actor: UserRecord, reason: str, values: dict[str, Any]
    ) -> Examination:
        row = await self.repository.examination(examination_id)
        if row is None:
            raise NotFoundError("Examination not found.")
        self._doctor_owner(row, actor)
        if row.status not in {ExaminationStatus.FINALIZED, ExaminationStatus.AMENDED}:
            raise ConflictError("Only finalized examinations can be amended.")
        snapshot = {
            "diagnosis": row.diagnosis,
            "treatment_recommendations": row.treatment_recommendations,
            "status": row.status.value,
        }
        await self.repository.amendment(
            {
                "examination_id": row.id,
                "actor_id": actor.id,
                "reason": reason,
                "previous_snapshot": snapshot,
            }
        )
        selections = values.pop("treatment_recommendations", None)
        if selections is not None:
            await self._set_recommendations(row, selections)
        await self.repository.update_examination(row, values)
        row.status = ExaminationStatus.AMENDED
        await row.save(update_fields=("status", "updated_at"))
        result = await self.repository.examination(row.id)
        assert result is not None
        return result

    async def examination(self, examination_id: int, actor: UserRecord) -> Examination:
        row = await self.repository.examination(examination_id)
        if row is None:
            raise NotFoundError("Examination not found.")
        self._doctor_owner(row, actor)
        return row

    async def list_examinations(
        self, patient_id: int | None, actor: UserRecord
    ) -> list[Examination]:
        if actor.role == Role.DOCTOR:
            return await self.repository.examinations(patient_id, False, doctor_id=actor.id)
        if actor.role != Role.SUPER_ADMIN:
            raise AuthorizationError("You do not have access to clinical records.")
        return await self.repository.examinations(patient_id, False)

    async def patient_examinations(self, account_id: int) -> list[Examination]:
        record = await MedicalRecord.get_or_none(account_id=account_id, archived_at=None)
        if record is None:
            return []
        return await self.repository.examinations(record.id, True)

    async def templates(self, temperament=None, include_inactive: bool = False):
        return await self.repository.templates(temperament, include_inactive)

    async def create_template(self, actor: UserRecord, values: dict[str, Any]):
        if actor.role not in {Role.DOCTOR, Role.SUPER_ADMIN}:
            raise AuthorizationError("Only doctors and administrators can manage recommendations.")
        await self.validate_group(values["category"])
        values["created_by_id"] = actor.id
        return await self.repository.create_template(values)

    async def set_template_active(self, template_id: int, active: bool):
        row = await self.repository.template(template_id)
        if row is None:
            raise NotFoundError("Recommendation template not found.")
        row.active = active
        await row.save(update_fields=("active", "updated_at"))
        return row

    async def update_template(self, template_id: int, values: dict[str, Any]):
        row = await self.repository.template(template_id)
        if row is None:
            raise NotFoundError("Recommendation template not found.")
        if values.get("category") is not None:
            await self.validate_group(values["category"])
        for key, value in values.items():
            if value is not None:
                setattr(row, key, value)
        await row.save()
        return row

    async def categories(self, active_only: bool = False):
        return await self.repository.categories(active_only)

    async def create_category(self, values: dict[str, Any]):
        return await self.repository.create_category(values)

    async def set_category_active(self, category_id: int, active: bool):
        row = await self.repository.category(category_id)
        if row is None:
            raise NotFoundError("Medical problem category not found.")
        row.active = active
        await row.save(update_fields=("active",))
        return row

    async def update_category(self, category_id: int, values: dict[str, Any]):
        row = await self.repository.category(category_id)
        if row is None:
            raise NotFoundError("Medical problem category not found.")
        for key, value in values.items():
            if value is not None:
                setattr(row, key, value.strip() if isinstance(value, str) else value)
        await row.save()
        return row

    async def create_prescription(
        self, actor: UserRecord, exam_id: int, notes: str | None
    ) -> Prescription:
        exam = await self.repository.examination(exam_id)
        if exam is None:
            raise NotFoundError("Examination not found.")
        self._doctor_owner(exam, actor)
        if exam.status == ExaminationStatus.DRAFT:
            raise ConflictError("Finalize the examination before issuing a prescription.")
        row = await self.repository.create_prescription(
            {
                "prescription_number": f"RX-{datetime.now(UTC):%y%m}-{token_hex(4).upper()}",
                "patient_id": exam.patient_id,
                "examination_id": exam.id,
                "doctor_id": actor.id,
                "notes": notes,
            }
        )
        result = await self.repository.prescription(row.id)
        assert result is not None
        return result

    async def add_prescription_item(
        self, prescription_id: int, actor: UserRecord, values: dict[str, Any]
    ):
        prescription = await self._editable_prescription(prescription_id, actor)
        medication = await Medication.get_or_none(id=values.pop("medication_id"), active=True)
        if medication is None:
            raise NotFoundError("Active medication not found.")
        item = await self.repository.create_item(
            {
                "prescription_id": prescription.id,
                "medication_id": medication.id,
                "medication_name": medication.name,
                "unit_price": medication.sale_price,
                "quantity": values["quantity"],
                "dosage": values.get("dosage") or medication.default_dosage,
                "frequency": values.get("frequency") or medication.default_frequency,
                "timing": values.get("timing") or medication.default_timing,
                "duration_days": values.get("duration_days") or medication.default_duration_days,
                "administration_method": values.get("administration_method")
                or medication.default_method,
                "instructions": values.get("instructions") or medication.default_instructions,
            }
        )
        return item

    async def update_prescription_item(
        self, prescription_id: int, item_id: int, actor: UserRecord, values: dict[str, Any]
    ):
        await self._editable_prescription(prescription_id, actor)
        item = await self.repository.item(prescription_id, item_id)
        if item is None:
            raise NotFoundError("Prescription item not found.")
        for key, value in values.items():
            if value is not None:
                setattr(item, key, value)
        await item.save()
        return item

    async def restore_defaults(self, prescription_id: int, item_id: int, actor: UserRecord):
        await self._editable_prescription(prescription_id, actor)
        item = await self.repository.item(prescription_id, item_id)
        if item is None:
            raise NotFoundError("Prescription item not found.")
        medication = await Medication.get(id=item.medication_id)
        item.dosage = medication.default_dosage
        item.frequency = medication.default_frequency
        item.timing = medication.default_timing
        item.duration_days = medication.default_duration_days
        item.administration_method = medication.default_method
        item.instructions = medication.default_instructions
        await item.save()
        return item

    async def remove_prescription_item(self, prescription_id: int, item_id: int, actor: UserRecord):
        await self._editable_prescription(prescription_id, actor)
        item = await self.repository.item(prescription_id, item_id)
        if item is None:
            raise NotFoundError("Prescription item not found.")
        await self.repository.delete_item(item)

    async def finalize_prescription(self, prescription_id: int, actor: UserRecord) -> Prescription:
        row = await self._editable_prescription(prescription_id, actor)
        if not await self.repository.prescription_has_items(row.id):
            raise BusinessRuleError("A prescription needs at least one medication.")
        row.status = PrescriptionStatus.FINALIZED
        row.finalized_at = datetime.now(UTC)
        await row.save(update_fields=("status", "finalized_at"))
        result = await self.repository.prescription(row.id)
        assert result is not None
        return result

    async def prescription(
        self, prescription_id: int, actor: UserRecord, *, finalized_only: bool = False
    ) -> Prescription:
        row = await self.repository.prescription(prescription_id, finalized_only=finalized_only)
        if row is None:
            raise NotFoundError("Prescription not found.")
        self._doctor_owner(row.examination, actor)
        if finalized_only and row.status != PrescriptionStatus.FINALIZED:
            raise ConflictError("Only finalized prescriptions can be downloaded.")
        return row

    async def patient_prescriptions(self, account_id: int):
        record = await MedicalRecord.get_or_none(account_id=account_id, archived_at=None)
        if record is None:
            return []
        return await self.repository.patient_prescriptions(record.id)

    async def list_prescriptions(self, patient_id: int | None, actor: UserRecord):
        if actor.role not in {Role.DOCTOR, Role.SUPER_ADMIN}:
            raise AuthorizationError("You do not have access to clinical records.")
        return await self.repository.list_prescriptions(
            patient_id, actor.id if actor.role == Role.DOCTOR else None
        )

    async def examination_prescriptions(self, examination_id: int, actor: UserRecord):
        await self.examination(examination_id, actor)
        return await self.repository.examination_prescriptions(examination_id)

    async def patient_prescription(self, account_id: int, prescription_id: int) -> Prescription:
        record = await MedicalRecord.get_or_none(account_id=account_id, archived_at=None)
        row = await self.repository.prescription(prescription_id)
        if (
            record is None
            or row is None
            or row.patient_id != record.id
            or row.status != PrescriptionStatus.FINALIZED
            or not row.patient_visible
        ):
            raise NotFoundError("Finalized prescription not found.")
        return row

    async def _set_recommendations(self, exam: Examination, rows: list[dict[str, Any]]) -> None:
        snapshots: list[dict[str, Any]] = []
        for value in rows:
            await self.validate_group(value["category"])
            template = None
            if value.get("template_id") is not None:
                template = await self.repository.template(int(value["template_id"]))
                if template is None or template.temperament != exam.primary_temperament:
                    raise BusinessRuleError(
                        "Recommendation template does not match the examination temperament."
                    )
                value["text"] = template.text
            snapshots.append({"category": str(value["category"]), "text": value["text"]})
        exam.treatment_recommendations = snapshots
        await exam.save(update_fields=("treatment_recommendations", "updated_at"))
        await self.repository.set_recommendations(
            exam.id,
            [
                {
                    "template_id": value.get("template_id"),
                    "category": value["category"],
                    "text": value["text"],
                }
                for value in rows
            ],
        )

    async def _editable_examination(self, examination_id: int, actor: UserRecord) -> Examination:
        row = await self.repository.examination(examination_id)
        if row is None:
            raise NotFoundError("Examination not found.")
        self._doctor_owner(row, actor)
        if row.status != ExaminationStatus.DRAFT:
            raise ConflictError("Only draft examinations can be edited.")
        return row

    async def _editable_prescription(self, prescription_id: int, actor: UserRecord) -> Prescription:
        row = await self.repository.prescription(prescription_id)
        if row is None:
            raise NotFoundError("Prescription not found.")
        self._doctor_owner(row.examination, actor)
        if row.status != PrescriptionStatus.DRAFT:
            raise ConflictError("Only draft prescriptions can be edited.")
        return row

    @staticmethod
    def _doctor_owner(row: Examination, actor: UserRecord) -> None:
        if actor.role not in {Role.SUPER_ADMIN, Role.DOCTOR} or (
            actor.role == Role.DOCTOR and row.doctor_id != actor.id
        ):
            from app.core.exceptions import AuthorizationError

            raise AuthorizationError("You do not have access to this clinical record.")
