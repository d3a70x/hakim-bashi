from tortoise import fields, migrations
from tortoise.migrations import operations as ops

from app.modules.appointments.models import VisitPurpose


class Migration(migrations.Migration):
    dependencies = [("appointments", "0002_active_appointment_start")]
    operations = [
        ops.AddField(
            model_name="Appointment",
            name="purpose",
            field=fields.CharEnumField(enum_type=VisitPurpose, max_length=20, null=True),
        ),
    ]
