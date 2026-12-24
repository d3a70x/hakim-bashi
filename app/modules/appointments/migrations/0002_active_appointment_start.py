"""Allow a cancelled appointment's time to be booked again."""

import re

from tortoise import migrations
from tortoise.migrations import operations as ops
from tortoise.migrations.constraints import UniqueConstraint


class RemoveStartConstraint(ops.RemoveConstraint):
    async def database_forward(self, app_label, old_state, new_state, state_editor=None):
        if state_editor is None or state_editor.DIALECT != "sqlite":
            return await super().database_forward(app_label, old_state, new_state, state_editor)

        # SQLite stores the old uniqueness rule inside the table definition.
        client = state_editor.client
        _, rows = await client.execute_query(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='appointments'"
        )
        definition, count = re.subn(
            r',\s*CONSTRAINT "uid_appointment_doctor__ce3fd3" UNIQUE \("doctor_id", "starts_at"\)',
            "",
            rows[0]["sql"],
        )
        if count != 1:
            raise RuntimeError("Unexpected appointments uniqueness constraint")
        definition = definition.replace(
            'CREATE TABLE "appointments"', 'CREATE TABLE "appointments_new"', 1
        )
        _, indexes = await client.execute_query(
            "SELECT sql FROM sqlite_master WHERE tbl_name='appointments' AND type IN ('index','trigger') "
            "AND sql IS NOT NULL"
        )
        await client.execute_query("PRAGMA foreign_keys=OFF")
        try:
            await client.execute_query("BEGIN IMMEDIATE")
            try:
                await client.execute_query(definition)
                await client.execute_query(
                    'INSERT INTO "appointments_new" SELECT * FROM "appointments"'
                )
                await client.execute_query('DROP TABLE "appointments"')
                await client.execute_query(
                    'ALTER TABLE "appointments_new" RENAME TO "appointments"'
                )
                for index in indexes:
                    await client.execute_query(index["sql"])
                _, violations = await client.execute_query("PRAGMA foreign_key_check")
                if violations:
                    raise RuntimeError("Appointment migration failed foreign key validation")
                await client.execute_query("COMMIT")
            except BaseException:
                await client.execute_query("ROLLBACK")
                raise
        finally:
            await client.execute_query("PRAGMA foreign_keys=ON")


class AddActiveStartConstraint(ops.AddConstraint):
    async def database_forward(self, app_label, old_state, new_state, state_editor=None):
        if state_editor is not None and state_editor.DIALECT == "sqlite":
            assert isinstance(self.constraint, UniqueConstraint)
            await state_editor.client.execute_query(
                'CREATE UNIQUE INDEX "active_appointment_start" ON "appointments" '
                f'("doctor_id", "starts_at") WHERE {self.constraint.condition}'
            )
            return
        return await super().database_forward(app_label, old_state, new_state, state_editor)

    async def database_backward(self, app_label, old_state, new_state, state_editor=None):
        if state_editor is not None and state_editor.DIALECT == "sqlite":
            await state_editor.client.execute_query('DROP INDEX "active_appointment_start"')
            return
        return await super().database_backward(app_label, old_state, new_state, state_editor)


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("appointments", "0001_initial")]
    operations = [
        AddActiveStartConstraint(
            model_name="Appointment",
            constraint=UniqueConstraint(
                fields=("doctor", "starts_at"),
                name="active_appointment_start",
                condition="status IN ('PENDING', 'CONFIRMED', 'CHECKED_IN')",
            ),
        ),
        RemoveStartConstraint(model_name="Appointment", fields=["doctor", "starts_at"]),
    ]
