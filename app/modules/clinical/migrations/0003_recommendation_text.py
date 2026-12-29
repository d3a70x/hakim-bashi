from tortoise import fields, migrations
from tortoise.migrations import operations as ops


class Migration(migrations.Migration):
    dependencies = [("clinical", "0002_clinical_options")]
    operations = [
        ops.AlterField(model_name="RecommendationTemplate", name="text", field=fields.TextField()),
        ops.AlterField(
            model_name="ExaminationRecommendation", name="text", field=fields.TextField()
        ),
    ]
