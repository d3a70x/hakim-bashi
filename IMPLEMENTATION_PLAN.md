# Hakim Bashi implementation checklist

## Analysis

- [x] Read the repository instructions, architecture and module guidance, dependency setup, migrations, Docker files, tests, and complete feature brief.
- [x] Inspect the FastAPI composition and the Google Stitch screens as a Persian RTL clinic management reference.
- [x] Confirm Python, uv, Tortoise migrations, PostgreSQL, and Docker are available.

## Implementation

- [x] Add secure staff/patient authentication, refresh rotation/revocation, password recovery, account approval, role guards, and audit history.
- [x] Add patient records, record linking, search/pagination, archive, preferences, and patient-owned routes.
- [x] Add Jalali conversion, Persian digit parsing, Tehran timezone boundaries, and rolling availability.
- [x] Add working schedules, appointment lifecycle/history, closure conflict resolution, and transactional doctor-row locking.
- [x] Add examinations, private/patient-visible data boundaries, amendments, temperament recommendation snapshots, problem categories, and prescriptions.
- [x] Add pharmacy catalog, immutable price changes, stock ledger, bulk price changes, and default medication instructions.
- [x] Add invoice/payment/refund history, idempotency, transactional dispensing, and patient/staff PDF routes.
- [x] Add admin dashboard/settings/staff creation and provider-independent SMS workflows with a mock provider and scheduled reminder CLI.
- [x] Register feature routers, models, and initial migrations explicitly behind the database opt-in.
- [x] Add secure initial administrator creation and fictional development seed commands.
- [x] Document API, schema, startup, migrations, Docker, and application configuration.

## Verification

- [x] Add unit tests for calendar boundaries, scheduling primitives, money calculations, auth primitives, and PDF bytes.
- [x] Add API/database tests for approval and ownership, Jalali availability and booking, closure conflicts, doctor-scoped clinical records, and invoice/payment/dispensing idempotency.
- [x] Confirm current model state matches reviewed migrations (`makemigrations` reports no changes).
- [x] Run formatter, lint, type checks, and locked-dependency checks after the latest code changes.
- [x] Rerun complete base and database test modes after the final fixes (`31` base tests and `42` database/common tests passed).
- [x] Build and start the isolated PostgreSQL Compose stack; verify migrations, probes, OpenAPI, and concurrent bookings against PostgreSQL.
- [x] Run practical PDF text/layout smoke checks and record test coverage in `TEST_REPORT.md`.
- [x] Record final results and unverified external conditions in `TEST_REPORT.md`.

Coverage note: measured application coverage is 80%; the requested 85% business-logic target remains unmet. The report lists the service-module coverage so the shortfall is visible.
