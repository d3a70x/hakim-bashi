import functools
from json import dumps, loads

from tortoise import fields, migrations
from tortoise.fields.base import OnDelete
from tortoise.indexes import Index
from tortoise.migrations import operations as ops

from app.modules.clinical.models import (
    ExaminationStatus,
    PrescriptionStatus,
    RecommendationCategory,
    Temperament,
)


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ("users", "0001_initial"),
        ("patients", "0001_initial"),
        ("appointments", "0001_initial"),
        ("pharmacy", "0001_initial"),
    ]

    operations = [
        ops.CreateModel(
            name="Examination",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "patient",
                    fields.ForeignKeyField(
                        "patients.MedicalRecord",
                        source_field="patient_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="examinations",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "doctor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="doctor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="examinations",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "appointment",
                    fields.ForeignKeyField(
                        "appointments.Appointment",
                        source_field="appointment_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="examinations",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("visit_type", fields.CharField(max_length=20)),
                ("visit_at", fields.DatetimeField(auto_now=False, auto_now_add=False)),
                ("reason", fields.TextField(null=True, unique=False)),
                (
                    "medical_history",
                    fields.JSONField(
                        default=list,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                (
                    "conditions",
                    fields.JSONField(
                        default=list,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                (
                    "allergies",
                    fields.JSONField(
                        default=list,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                (
                    "symptoms",
                    fields.JSONField(
                        default=list,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                ("observations", fields.TextField(null=True, unique=False)),
                (
                    "primary_temperament",
                    fields.CharEnumField(
                        null=True,
                        description="DAMAVI: DAMAVI\nSAFRAVI: SAFRAVI\nBALGHAMI: BALGHAMI\nSODAVI: SODAVI",
                        enum_type=Temperament,
                        max_length=20,
                    ),
                ),
                (
                    "secondary_temperament",
                    fields.CharEnumField(
                        null=True,
                        description="DAMAVI: DAMAVI\nSAFRAVI: SAFRAVI\nBALGHAMI: BALGHAMI\nSODAVI: SODAVI",
                        enum_type=Temperament,
                        max_length=20,
                    ),
                ),
                ("temperament_notes", fields.TextField(null=True, unique=False)),
                ("diagnosis", fields.TextField(null=True, unique=False)),
                (
                    "treatment_recommendations",
                    fields.JSONField(
                        default=list,
                        encoder=functools.partial(dumps, separators=(",", ":")),
                        decoder=loads,
                    ),
                ),
                ("follow_up_date", fields.DateField(null=True)),
                ("private_notes", fields.TextField(null=True, unique=False)),
                ("patient_notes", fields.TextField(null=True, unique=False)),
                (
                    "status",
                    fields.CharEnumField(
                        default=ExaminationStatus.DRAFT,
                        description="DRAFT: DRAFT\nFINALIZED: FINALIZED\nAMENDED: AMENDED",
                        enum_type=ExaminationStatus,
                        max_length=20,
                    ),
                ),
                (
                    "finalized_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={
                "table": "examinations",
                "app": "clinical",
                "indexes": [
                    Index(fields=["patient_id", "visit_at"]),
                    Index(fields=["doctor_id", "visit_at"]),
                ],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="ExaminationAmendment",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "examination",
                    fields.ForeignKeyField(
                        "clinical.Examination",
                        source_field="examination_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="amendments",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "actor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="actor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="examination_amendments",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("reason", fields.CharField(max_length=500)),
                (
                    "previous_snapshot",
                    fields.JSONField(
                        encoder=functools.partial(dumps, separators=(",", ":")), decoder=loads
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "examination_amendments", "app": "clinical", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="MedicalProblemCategory",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("name", fields.CharField(unique=True, max_length=120)),
                ("active", fields.BooleanField(default=True)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "medical_problem_categories", "app": "clinical", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="ExaminationProblem",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "examination",
                    fields.ForeignKeyField(
                        "clinical.Examination",
                        source_field="examination_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="problems",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "category",
                    fields.ForeignKeyField(
                        "clinical.MedicalProblemCategory",
                        source_field="category_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="problems",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("title", fields.CharField(max_length=200)),
                ("anatomical_location", fields.CharField(null=True, max_length=200)),
                ("spinal_region", fields.CharField(null=True, max_length=20)),
                ("vertebrae", fields.CharField(null=True, max_length=40)),
                ("severity", fields.IntField(null=True)),
                ("observations", fields.TextField(null=True, unique=False)),
                ("notes", fields.TextField(null=True, unique=False)),
            ],
            options={"table": "examination_problems", "app": "clinical", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="Prescription",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("prescription_number", fields.CharField(unique=True, max_length=24)),
                (
                    "patient",
                    fields.ForeignKeyField(
                        "patients.MedicalRecord",
                        source_field="patient_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="prescriptions",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "examination",
                    fields.ForeignKeyField(
                        "clinical.Examination",
                        source_field="examination_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="prescriptions",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "doctor",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="doctor_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="prescriptions",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "status",
                    fields.CharEnumField(
                        default=PrescriptionStatus.DRAFT,
                        description="DRAFT: DRAFT\nFINALIZED: FINALIZED\nCANCELLED: CANCELLED",
                        enum_type=PrescriptionStatus,
                        max_length=20,
                    ),
                ),
                ("notes", fields.TextField(null=True, unique=False)),
                ("patient_visible", fields.BooleanField(default=True)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                (
                    "finalized_at",
                    fields.DatetimeField(null=True, auto_now=False, auto_now_add=False),
                ),
            ],
            options={"table": "prescriptions", "app": "clinical", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="PrescriptionItem",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "prescription",
                    fields.ForeignKeyField(
                        "clinical.Prescription",
                        source_field="prescription_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="items",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "medication",
                    fields.ForeignKeyField(
                        "pharmacy.Medication",
                        source_field="medication_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="prescription_items",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("medication_name", fields.CharField(max_length=200)),
                ("quantity", fields.IntField()),
                ("unit_price", fields.DecimalField(max_digits=14, decimal_places=0)),
                ("dosage", fields.CharField(max_length=200)),
                ("frequency", fields.CharField(max_length=200)),
                ("timing", fields.CharField(null=True, max_length=200)),
                ("duration_days", fields.IntField(null=True)),
                ("administration_method", fields.CharField(null=True, max_length=200)),
                ("instructions", fields.TextField(null=True, unique=False)),
            ],
            options={"table": "prescription_items", "app": "clinical", "pk_attr": "id"},
            bases=["Model"],
        ),
        ops.CreateModel(
            name="RecommendationTemplate",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "temperament",
                    fields.CharEnumField(
                        description="DAMAVI: DAMAVI\nSAFRAVI: SAFRAVI\nBALGHAMI: BALGHAMI\nSODAVI: SODAVI",
                        enum_type=Temperament,
                        max_length=20,
                    ),
                ),
                (
                    "category",
                    fields.CharEnumField(
                        description="DIETARY_RESTRICTION: DIETARY_RESTRICTION\nDIETARY_RECOMMENDATION: DIETARY_RECOMMENDATION\nLIFESTYLE: LIFESTYLE",
                        enum_type=RecommendationCategory,
                        max_length=32,
                    ),
                ),
                ("text", fields.CharField(max_length=1000)),
                ("active", fields.BooleanField(default=True)),
                (
                    "created_by",
                    fields.ForeignKeyField(
                        "users.UserRecord",
                        source_field="created_by_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="recommendation_templates",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
                ("updated_at", fields.DatetimeField(auto_now=True, auto_now_add=False)),
            ],
            options={
                "table": "recommendation_templates",
                "app": "clinical",
                "indexes": [Index(fields=["temperament", "active"])],
                "pk_attr": "id",
            },
            bases=["Model"],
        ),
        ops.CreateModel(
            name="ExaminationRecommendation",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                (
                    "examination",
                    fields.ForeignKeyField(
                        "clinical.Examination",
                        source_field="examination_id",
                        db_constraint=True,
                        to_field="id",
                        related_name="recommendations",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "template",
                    fields.ForeignKeyField(
                        "clinical.RecommendationTemplate",
                        source_field="template_id",
                        null=True,
                        db_constraint=True,
                        to_field="id",
                        related_name="selections",
                        on_delete=OnDelete.CASCADE,
                    ),
                ),
                (
                    "category",
                    fields.CharEnumField(
                        description="DIETARY_RESTRICTION: DIETARY_RESTRICTION\nDIETARY_RECOMMENDATION: DIETARY_RECOMMENDATION\nLIFESTYLE: LIFESTYLE",
                        enum_type=RecommendationCategory,
                        max_length=32,
                    ),
                ),
                ("text", fields.CharField(max_length=1000)),
                ("created_at", fields.DatetimeField(auto_now=False, auto_now_add=True)),
            ],
            options={"table": "examination_recommendations", "app": "clinical", "pk_attr": "id"},
            bases=["Model"],
        ),
    ]
