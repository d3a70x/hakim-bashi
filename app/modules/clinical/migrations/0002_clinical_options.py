from tortoise import fields, migrations
from tortoise.migrations import operations as ops


class Migration(migrations.Migration):
    dependencies = [("clinical", "0001_initial")]
    operations = [
        ops.CreateModel(
            name="ClinicalOption",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("kind", fields.CharField(max_length=20)),
                ("name", fields.CharField(max_length=120)),
                ("active", fields.BooleanField(default=True)),
            ],
            options={
                "table": "clinical_options",
                "app": "clinical",
                "pk_attr": "id",
                "unique_together": (("kind", "name"),),
            },
        ),
        ops.AlterField(
            model_name="RecommendationTemplate",
            name="category",
            field=fields.CharField(max_length=32),
        ),
        ops.AlterField(
            model_name="ExaminationRecommendation",
            name="category",
            field=fields.CharField(max_length=32),
        ),
    ]
