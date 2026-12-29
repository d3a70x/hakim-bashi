"""Keep invoice snapshots when an account and its clinical records are removed."""

from tortoise import fields, migrations
from tortoise.migrations import operations as ops

POSTGRES_SQL = """
ALTER TABLE invoices
    ADD COLUMN patient_name VARCHAR(201) NOT NULL DEFAULT '',
    ADD COLUMN patient_record_number VARCHAR(24) NOT NULL DEFAULT '',
    ADD COLUMN doctor_id INTEGER,
    ALTER COLUMN patient_id DROP NOT NULL,
    DROP CONSTRAINT invoices_patient_id_fkey,
    DROP CONSTRAINT invoices_examination_id_fkey,
    DROP CONSTRAINT invoices_prescription_id_fkey,
    ADD FOREIGN KEY (patient_id) REFERENCES medical_records(id) ON DELETE SET NULL,
    ADD FOREIGN KEY (examination_id) REFERENCES examinations(id) ON DELETE SET NULL,
    ADD FOREIGN KEY (prescription_id) REFERENCES prescriptions(id) ON DELETE SET NULL;
UPDATE invoices AS i
SET patient_name = p.first_name || ' ' || p.last_name,
    patient_record_number = p.record_number,
    doctor_id = (SELECT doctor_id FROM examinations WHERE id = i.examination_id)
FROM medical_records AS p WHERE p.id = i.patient_id;
ALTER TABLE invoices
    ALTER COLUMN patient_name DROP DEFAULT,
    ALTER COLUMN patient_record_number DROP DEFAULT;
"""

# SQLite must rebuild invoices. Disable foreign keys outside the transaction so the
# temporary table replacement cannot cascade to invoice items, payments or events.
SQLITE_SQL = """
PRAGMA foreign_keys = OFF;
BEGIN IMMEDIATE;
CREATE TABLE new_invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    invoice_number VARCHAR(24) NOT NULL UNIQUE,
    consultation_fee VARCHAR(40) NOT NULL,
    medication_subtotal VARCHAR(40) NOT NULL,
    discount VARCHAR(40) NOT NULL,
    total VARCHAR(40) NOT NULL,
    status VARCHAR(20) NOT NULL,
    dispensed_at TIMESTAMP,
    cancelled_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL,
    created_by_id INT NOT NULL REFERENCES user_accounts(id) ON DELETE CASCADE,
    examination_id INT REFERENCES examinations(id) ON DELETE SET NULL,
    patient_id INT REFERENCES medical_records(id) ON DELETE SET NULL,
    prescription_id INT UNIQUE REFERENCES prescriptions(id) ON DELETE SET NULL,
    patient_name VARCHAR(201) NOT NULL,
    patient_record_number VARCHAR(24) NOT NULL,
    doctor_id INT
);
INSERT INTO new_invoices (
    id, invoice_number, consultation_fee, medication_subtotal, discount, total,
    status, dispensed_at, cancelled_at, created_at, created_by_id, examination_id,
    patient_id, prescription_id, patient_name, patient_record_number, doctor_id
)
SELECT i.id, i.invoice_number, i.consultation_fee, i.medication_subtotal, i.discount,
       i.total, i.status, i.dispensed_at, i.cancelled_at, i.created_at, i.created_by_id,
       i.examination_id, i.patient_id, i.prescription_id,
       p.first_name || ' ' || p.last_name, p.record_number, e.doctor_id
FROM invoices i JOIN medical_records p ON p.id = i.patient_id
LEFT JOIN examinations e ON e.id = i.examination_id;
INSERT INTO sqlite_sequence (name, seq)
SELECT 'new_invoices', seq FROM sqlite_sequence WHERE name = 'invoices'
    AND NOT EXISTS (SELECT 1 FROM sqlite_sequence WHERE name = 'new_invoices');
UPDATE sqlite_sequence SET seq = MAX(seq, COALESCE(
    (SELECT seq FROM sqlite_sequence WHERE name = 'invoices'), 0
)) WHERE name = 'new_invoices';
DROP TABLE invoices;
ALTER TABLE new_invoices RENAME TO invoices;
COMMIT;
PRAGMA foreign_keys = ON;
"""

FIELDS = [
    ops.AddField("Invoice", "patient_name", fields.CharField(max_length=201, default="")),
    ops.AddField("Invoice", "patient_record_number", fields.CharField(max_length=24, default="")),
    ops.AddField("Invoice", "doctor_id", fields.IntField(null=True)),
    ops.AlterField(
        "Invoice",
        "patient",
        fields.ForeignKeyField(
            "patients.MedicalRecord", related_name="invoices", null=True, on_delete=fields.SET_NULL
        ),
    ),
    ops.AlterField(
        "Invoice",
        "examination",
        fields.ForeignKeyField(
            "clinical.Examination", related_name="invoices", null=True, on_delete=fields.SET_NULL
        ),
    ),
    ops.AlterField(
        "Invoice",
        "prescription",
        fields.OneToOneField(
            "clinical.Prescription", related_name="invoice", null=True, on_delete=fields.SET_NULL
        ),
    ),
]


class PreserveInvoices(ops.TortoiseOperation):
    # After a record is erased its required foreign keys cannot be reconstructed.
    reversible = False

    def state_forward(self, app_label, state):
        for operation in FIELDS:
            operation.state_forward(app_label, state)

    async def database_forward(self, app_label, old_state, new_state, state_editor=None):
        if state_editor is None:
            return
        if state_editor.client.capabilities.dialect != "sqlite":
            await ops.RunSQL(POSTGRES_SQL).database_forward(
                app_label, old_state, new_state, state_editor
            )
            return
        try:
            await ops.RunSQL(SQLITE_SQL).database_forward(
                app_label, old_state, new_state, state_editor
            )
        except Exception:
            await state_editor.client.execute_query("ROLLBACK")
            await state_editor.client.execute_query("PRAGMA foreign_keys = ON")
            raise


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("billing", "0001_initial")]
    operations = [PreserveInvoices()]
