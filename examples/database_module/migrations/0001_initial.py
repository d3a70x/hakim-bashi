from tortoise import fields, migrations
from tortoise.migrations import operations as ops


class Migration(migrations.Migration):
    initial = True

    operations = [  # noqa: RUF012  # Tortoise consumes the class-level operations list.
        ops.CreateModel(
            name="ItemRecord",
            fields=[
                (
                    "id",
                    fields.IntField(generated=True, primary_key=True, unique=True, db_index=True),
                ),
                ("name", fields.CharField(unique=True, max_length=100)),
                ("description", fields.CharField(null=True, max_length=1000)),
            ],
            options={
                "table": "items",
                "app": "items",
                "pk_attr": "id",
                "table_description": "An item with a database-enforced unique name.",
            },
            bases=["Model"],
        ),
    ]
