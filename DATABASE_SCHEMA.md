# Database schema

Clinic data is registered explicitly in `app/modules/clinic/registration.py` and migrated through Tortoise migrations. The initial migration packages are ordered by dependency: `users`, then `patients`, `appointments` and `pharmacy`, then `clinical`, `billing`, and `admin`.

## Feature tables

| Module | Tables | Important relationships and behavior |
| --- | --- | --- |
| users/auth | `user_accounts`, `refresh_sessions`, `otp_challenges`, `login_attempts`, `account_status_events` | Unique username/mobile; role and approval status; token hashes only; OTP hashes and expiry; status audit |
| patients | `medical_records`, `patient_notification_preferences` | Unique generated record number; optional one-to-one account; archival timestamp; notification preferences |
| appointments | `schedule_periods`, `blocked_periods`, `appointments`, `appointment_events` | Doctor and patient foreign keys; unique doctor/start; schedule indexes; lifecycle and rescheduling history |
| pharmacy | `medication_categories`, `medications`, `medication_price_history`, `inventory_movements` | Unique medication code; exact integer-valued decimal price; stock changes recorded as movements |
| clinical | `examinations`, `examination_amendments`, `recommendation_templates`, `examination_recommendations`, `medical_problem_categories`, `examination_problems`, `prescriptions`, `prescription_items` | Visit ownership; audit snapshots; patient-specific recommendations; medication names/prices/instructions copied into prescription items |
| billing | `invoices`, `invoice_items`, `payments`, `invoice_events` | Invoice snapshots; unique invoice and idempotency keys; payment/refund history; transactional dispense timestamp |
| admin | `clinic_settings`, `admin_audit_events` | Clinic policy, SMS, fee, and document settings; actor/action audit records |

## Consistency rules

- Timestamps use timezone-aware Tortoise fields and the application normalizes local scheduling boundaries with the configured IANA timezone (default `Asia/Tehran`).
- Calendar dates are stored as Gregorian `DATE`; Jalali strings are parsed and rendered at the API boundary.
- Prices are whole Toman amounts. Models use `DecimalField` with zero decimal places; API schemas accept integers.
- Foreign keys preserve historical records. Patient archives and disabled catalog entries are soft state changes.
- Booking and dispensing execute within transactions. Appointment creation/rescheduling lock the doctor row so overlapping requests serialize on PostgreSQL; an exact doctor/start unique constraint is an additional guard.
- Invoice totals and item snapshots are calculated from a finalized prescription and never trusted from the client.

## Migration commands

```bash
uv sync --locked --extra db
export DATABASE_ENABLED=true
export DATABASE_URL='postgres://app:password@localhost:5432/app'
export AUTH_TOKEN_SECRET="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')"
uv run --locked --extra db tortoise -c app.modules.clinic.migration_config.TORTOISE_ORM history
uv run --locked --extra db tortoise -c app.modules.clinic.migration_config.TORTOISE_ORM migrate
```

Always review generated migrations before applying them. The command `makemigrations` is a development aid; production deployment applies the reviewed migration files with `migrate`.
