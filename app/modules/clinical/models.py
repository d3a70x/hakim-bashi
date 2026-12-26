"""Examinations, doctor-approved recommendations, problems, and prescriptions."""

from enum import StrEnum
from typing import TYPE_CHECKING, Any

from tortoise import fields
from tortoise.indexes import Index
from tortoise.models import Model


class ExaminationStatus(StrEnum):
    DRAFT = "DRAFT"
    FINALIZED = "FINALIZED"
    AMENDED = "AMENDED"


class Temperament(StrEnum):
    DAMAVI = "DAMAVI"
    SAFRAVI = "SAFRAVI"
    BALGHAMI = "BALGHAMI"
    SODAVI = "SODAVI"


class RecommendationCategory(StrEnum):
    DIETARY_RESTRICTION = "DIETARY_RESTRICTION"
    DIETARY_RECOMMENDATION = "DIETARY_RECOMMENDATION"
    LIFESTYLE = "LIFESTYLE"


class PrescriptionStatus(StrEnum):
    DRAFT = "DRAFT"
    FINALIZED = "FINALIZED"
    CANCELLED = "CANCELLED"


class Examination(Model):
    if TYPE_CHECKING:
        patient_id: int
        doctor_id: int
        appointment_id: int | None
        problems: Any

    id = fields.IntField(primary_key=True)
    patient = fields.ForeignKeyField("patients.MedicalRecord", related_name="examinations")
    doctor = fields.ForeignKeyField("users.UserRecord", related_name="examinations")
    appointment = fields.ForeignKeyField(
        "appointments.Appointment", related_name="examinations", null=True
    )
    visit_type = fields.CharField(max_length=20)
    visit_at = fields.DatetimeField()
    reason = fields.TextField(null=True)
    medical_history = fields.JSONField(default=list)
    conditions = fields.JSONField(default=list)
    allergies = fields.JSONField(default=list)
    symptoms = fields.JSONField(default=list)
    observations = fields.TextField(null=True)
    primary_temperament = fields.CharEnumField(Temperament, max_length=20, null=True)
    secondary_temperament = fields.CharEnumField(Temperament, max_length=20, null=True)
    temperament_notes = fields.TextField(null=True)
    diagnosis = fields.TextField(null=True)
    treatment_recommendations = fields.JSONField(default=list)
    follow_up_date = fields.DateField(null=True)
    private_notes = fields.TextField(null=True)
    patient_notes = fields.TextField(null=True)
    status = fields.CharEnumField(ExaminationStatus, max_length=20, default=ExaminationStatus.DRAFT)
    finalized_at = fields.DatetimeField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "examinations"
        indexes = (
            Index(fields=["patient_id", "visit_at"]),
            Index(fields=["doctor_id", "visit_at"]),
        )


class ExaminationAmendment(Model):
    if TYPE_CHECKING:
        examination_id: int
        actor_id: int

    id = fields.IntField(primary_key=True)
    examination = fields.ForeignKeyField("clinical.Examination", related_name="amendments")
    actor = fields.ForeignKeyField("users.UserRecord", related_name="examination_amendments")
    reason = fields.CharField(max_length=500)
    previous_snapshot = fields.JSONField()
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "examination_amendments"


class RecommendationTemplate(Model):
    if TYPE_CHECKING:
        created_by_id: int

    id = fields.IntField(primary_key=True)
    temperament = fields.CharEnumField(Temperament, max_length=20)
    category = fields.CharField(max_length=32)
    text = fields.CharField(max_length=1000)
    active = fields.BooleanField(default=True)
    created_by = fields.ForeignKeyField("users.UserRecord", related_name="recommendation_templates")
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "recommendation_templates"
        indexes = (("temperament", "active"),)


class ExaminationRecommendation(Model):
    if TYPE_CHECKING:
        examination_id: int
        template_id: int | None

    id = fields.IntField(primary_key=True)
    examination = fields.ForeignKeyField("clinical.Examination", related_name="recommendations")
    template = fields.ForeignKeyField(
        "clinical.RecommendationTemplate", related_name="selections", null=True
    )
    category = fields.CharField(max_length=32)
    text = fields.CharField(max_length=1000)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "examination_recommendations"


class MedicalProblemCategory(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=120, unique=True)
    active = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "medical_problem_categories"


class ClinicalOption(Model):
    id = fields.IntField(primary_key=True)
    kind = fields.CharField(max_length=20)
    name = fields.CharField(max_length=120)
    active = fields.BooleanField(default=True)

    class Meta(Model.Meta):
        table = "clinical_options"
        unique_together = (("kind", "name"),)


class ExaminationProblem(Model):
    if TYPE_CHECKING:
        examination_id: int
        category_id: int

    id = fields.IntField(primary_key=True)
    examination = fields.ForeignKeyField("clinical.Examination", related_name="problems")
    category = fields.ForeignKeyField("clinical.MedicalProblemCategory", related_name="problems")
    title = fields.CharField(max_length=200)
    anatomical_location = fields.CharField(max_length=200, null=True)
    spinal_region = fields.CharField(max_length=20, null=True)
    vertebrae = fields.CharField(max_length=40, null=True)
    severity = fields.IntField(null=True)
    observations = fields.TextField(null=True)
    notes = fields.TextField(null=True)

    class Meta(Model.Meta):
        table = "examination_problems"


class Prescription(Model):
    if TYPE_CHECKING:
        patient_id: int
        examination_id: int
        doctor_id: int
        items: Any

    id = fields.IntField(primary_key=True)
    prescription_number = fields.CharField(max_length=24, unique=True)
    patient = fields.ForeignKeyField("patients.MedicalRecord", related_name="prescriptions")
    examination = fields.ForeignKeyField("clinical.Examination", related_name="prescriptions")
    doctor = fields.ForeignKeyField("users.UserRecord", related_name="prescriptions")
    status = fields.CharEnumField(
        PrescriptionStatus, max_length=20, default=PrescriptionStatus.DRAFT
    )
    notes = fields.TextField(null=True)
    patient_visible = fields.BooleanField(default=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    finalized_at = fields.DatetimeField(null=True)

    class Meta(Model.Meta):
        table = "prescriptions"


class PrescriptionItem(Model):
    if TYPE_CHECKING:
        prescription_id: int
        medication_id: int

    id = fields.IntField(primary_key=True)
    prescription = fields.ForeignKeyField("clinical.Prescription", related_name="items")
    medication = fields.ForeignKeyField("pharmacy.Medication", related_name="prescription_items")
    medication_name = fields.CharField(max_length=200)
    quantity = fields.IntField()
    unit_price = fields.DecimalField(max_digits=14, decimal_places=0)
    dosage = fields.CharField(max_length=200)
    frequency = fields.CharField(max_length=200)
    timing = fields.CharField(max_length=200, null=True)
    duration_days = fields.IntField(null=True)
    administration_method = fields.CharField(max_length=200, null=True)
    instructions = fields.TextField(null=True)

    class Meta(Model.Meta):
        table = "prescription_items"


__models__ = (
    ClinicalOption,
    Examination,
    ExaminationAmendment,
    RecommendationTemplate,
    ExaminationRecommendation,
    MedicalProblemCategory,
    ExaminationProblem,
    Prescription,
    PrescriptionItem,
)
