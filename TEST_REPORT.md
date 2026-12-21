# Hakim Bashi validation report

Date: 2026-12-21

## Frontend validation

The Persian clinic frontend was built and run with Docker Compose against PostgreSQL. `make check` passed (31 base tests and 42 database/common tests), along with six Node tests in `tests/frontend/`. Ruff, formatting, the lockfile check, and Pyright passed.

A separate Compose database held fictional test data for the browser checks. The verified workflows were:

- Patient registration, approval, medical record creation, full name search, account linking, and sign-in.
- Booking from the 28-day Jalali calendar, rescheduling, cancellation, staff confirmation, and check-in. PostgreSQL and the calendar showed distinct states for a full day and a closed day.
- Draft and final examination, prescription defaults, invoice creation, a recorded test payment, and dispensing. Dispensing reduced stock from ten units to nine.
- Patient visit visibility without private notes, prescription and invoice PDF downloads, saved notification preferences, inline mobile validation, and logout.

The homepage was checked in RTL at 1,280 CSS pixels. The booking calendar and mobile navigation were checked at 838 CSS pixels with 28 day cells and no document overflow. The browser viewport override did not reach a 360 CSS pixel width. Live SMS delivery was outside this browser run.

## Automated checks

`PATH=/tmp/hakim-bashi-tools/bin:$PATH make check` completed successfully.

- Base install: 31 passed, 12 deselected.
- Database and common suite: 42 passed, 1 deselected.
- `uv lock --check`: passed.
- `ruff check .`: passed.
- `ruff format --check .`: 156 files already formatted.
- `pyright`: 0 errors, 0 warnings, 0 informations.

Coverage was measured with `uv run --no-sync pytest -m 'not base' --cov=app --cov-report=term:skip-covered -q`: 42 passed, 1 deselected, 80% application coverage (3,206 of 4,032 statements). The base-install test intentionally asserts that database packages are absent, so it runs separately under `make check` before the database extra is installed.

The 85% business-logic target is not met. Current service coverage is: appointments 70%, authentication 69%, billing 65%, clinical 58%, patients 70%, pharmacy 59%, and administration 61%. This report keeps those gaps visible rather than counting untested paths as verified.

## PostgreSQL and API smoke checks

An isolated Docker Compose project built and started using PostgreSQL 17. The migration service exited successfully, and both PostgreSQL and the API reported healthy. The API returned 200 from `/health` and `/ready`; `/openapi.json` returned 200 and contained 73 paths.

Twelve concurrent requests attempted to book the same doctor and time against PostgreSQL. The result was exactly one `201` and eleven `409` responses. Availability no longer returned the booked slot. The CLI smoke checks created the fictional demo patient and medication and ran the reminder command successfully (0 reminders due).

The initial-admin CLI was also exercised earlier in this isolated database run. Migration generation reported no model changes after the checked-in migrations were applied.

## Persian PDF checks

Generated prescription (A5) and invoice (A4) PDFs using the bundled IBM Plex Sans Arabic font. `pdftotext -layout` preserved Persian text and Latin identifiers after Unicode normalization. Both documents were rendered to images with `pdftoppm` and visually inspected for RTL shaping, clipping, and page fit.

## Remaining verification

- The 85% business-logic coverage goal remains open; several service modules are below that target as listed above.
- The configurable SMS webhook was not exercised against a live provider because no external credentials were supplied. Recovery was tested with an in-memory SMS capture provider; scheduled reminders were exercised with the development mock.
- Production deployment hardening and healthcare regulatory compliance have not been independently reviewed or certified.
