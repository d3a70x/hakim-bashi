"""Create the non-login calendar used when the clinic has no named doctor."""

from tortoise import fields, migrations
from tortoise.migrations import operations as ops

from app.modules.auth.models import Role


async def create_clinic_calendar(apps, schema_editor):
    del schema_editor
    user = apps.get_model("users.UserRecord")
    await user.get_or_create(
        role="CLINIC",
        defaults={
            "username": None,
            "mobile": None,
            "password_hash": "!non-login-clinic-calendar",
            "first_name": "نوبت عمومی",
            "last_name": "مطب",
            "status": "APPROVED",
            "active": True,
        },
    )


class Migration(migrations.Migration):
    dependencies = [("users", "0001_initial")]
    operations = [
        ops.AlterField(
            model_name="UserRecord",
            name="role",
            field=fields.CharEnumField(enum_type=Role, max_length=20),
        ),
        ops.RunPython(create_clinic_calendar),
    ]
