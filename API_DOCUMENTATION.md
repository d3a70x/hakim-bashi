# Hakim Bashi API

The API is mounted below `API_PREFIX` (default `/api/v1`). Clinic endpoints are enabled when `DATABASE_ENABLED=true`. Interactive OpenAPI documentation is available at `/docs` when `DOCS_ENABLED=true`.

Swagger tags combine the audience and feature, such as **Admin Auth**, **User Auth**, **Admin Appointments**, and **User Appointments**. Shared endpoints appear under the feature tag for each audience. Health and readiness probes are listed under **operations**.

Use `Authorization: Bearer <access_token>` for protected routes. Access tokens expire after the configured short lifetime; `/auth/refresh` rotates opaque refresh tokens. Responses use RFC 9457 Problem Details for application errors.

## Authentication and patient accounts

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/auth/admin/login` | Staff sign-in by username |
| POST | `/auth/patients/register` | Create a pending patient account |
| POST | `/auth/patients/login` | Patient sign-in by Iranian mobile |
| POST | `/auth/refresh` | Rotate refresh token |
| POST | `/auth/logout` | Revoke the current refresh token |
| POST | `/auth/change-password` | Change password and revoke sessions |
| POST | `/auth/recovery/request` | Send a time-limited recovery code |
| POST | `/auth/recovery/complete` | Reset password with the code |
| POST | `/auth/mobile-change/request` | Request mobile verification |
| POST | `/auth/mobile-change/verify` | Apply verified mobile number |

New patient accounts stay `PENDING` until an administrator approves them. Administrators review accounts at `/patients/accounts`, change status at `/patients/accounts/{id}/approve`, `/reject`, `/suspend`, and `/reactivate`, and can link an approved account to an existing record at `/patients/{record_id}/link-account`.

## Patient records and portal

Staff can create and search records with `POST /patients`, `GET /patients?search=...&limit=20&offset=0`, read/update at `/patients/{record_id}`, and archive with `DELETE /patients/{record_id}`. The patient portal uses `/patients/me/profile`, `/patients/me/preferences`, `/appointments`, `/examinations/me`, and `/prescriptions/me`. Ownership is derived from the signed-in account.

Super administrators can permanently delete a patient account with `DELETE /patients/accounts/{account_id}` or a medical record with `DELETE /patients/{record_id}/permanent`. Both operations also delete the explicitly linked account or record, if present, along with clinical records, appointments and sessions. The permanent record endpoint also accepts archived records. Invoice snapshots, items, and payment history remain available through the billing endpoints. Deleted patient, examination, and prescription links in an invoice are returned as null.

## Appointments and schedules

| Method | Path | Purpose |
| --- | --- | --- |
| POST/GET | `/appointments/schedule` | Create/list recurring or date-specific working periods |
| DELETE | `/appointments/schedule/{period_id}` | Remove a working period |
| GET | `/appointments/availability?doctor_id=1&start_date=1405-01-01&days=28&calendar=jalali` | List bookable slots |
| GET | `/appointments/doctors` | List the IDs and display names of active doctors |
| POST | `/appointments` | Staff-created appointment |
| POST | `/appointments/me` | Patient booking for the linked record |
| GET | `/appointments` | Filtered and paginated appointment list |
| GET | `/appointments/{id}` | Get an owned/authorized appointment |
| POST | `/appointments/{id}/confirm` | Confirm pending appointment |
| POST | `/appointments/{id}/check-in` | Mark patient checked in |
| POST | `/appointments/{id}/complete` | Complete checked-in appointment |
| POST | `/appointments/{id}/no-show` | Mark a missed appointment |
| POST | `/appointments/{id}/cancel` | Cancel with policy checks for patients |
| POST | `/appointments/{id}/reschedule` | Reschedule with policy checks for patients |
| GET | `/appointments/schedule/close-day/conflicts` | Review appointments affected by closure |
| POST | `/appointments/schedule/close-day` | Close a day after explicitly resolving conflicts |

Date query parameters accept Gregorian or Jalali input. Availability includes `date_iso`, `date_jalali`, and the availability state for each visit type (`AVAILABLE`, `FULL`, `CLOSED`, `UNAVAILABLE`, or `PAST`). Datetimes are timezone-aware and weekday numbering is Saturday=0 through Friday=6.

## Clinical visits and prescriptions

Doctors can create/update draft examinations at `/examinations`, finalize them at `/examinations/{id}/finalize`, and amend finalized notes at `/examinations/{id}/amend`. `/examinations/me` returns only finalized patient-visible fields. Private notes remain in staff responses.

Temperament templates are managed at `/temperament-templates` and problem categories at `/problem-categories`. Staff can list prescriptions for an authorized examination with `GET /prescriptions?examination_id={id}`. Prescription workflows use `POST /prescriptions`, `/prescriptions/{id}/items`, `/prescriptions/{id}/finalize`, and `GET /prescriptions/{id}/pdf`. Patient routes expose only finalized, visible prescriptions and their PDF. Medication names, prices, and instructions are snapshotted into prescription items.

## Pharmacy, invoices, and payments

The pharmacy API uses `/pharmacy/categories`, `/pharmacy/medications`, `/pharmacy/medications/{id}/price`, `/pharmacy/medications/bulk-price`, `/pharmacy/medications/{id}/stock`, and `/pharmacy/medications/{id}/history`.

Create an invoice from a finalized prescription with `POST /billing/invoices`. Totals are calculated on the server. Record a payment at `/billing/invoices/{id}/payments` with a unique idempotency key; refund via `/billing/invoices/{id}/refund`; dispense with `/billing/invoices/{id}/dispense`; cancel eligible unpaid invoices at `/billing/invoices/{id}/cancel`; retrieve or print with `/billing/invoices/{id}` and `/billing/invoices/{id}/pdf`.

All money values are whole **Toman** integers in request and response payloads. PostgreSQL stores exact decimal values. Issuing a prescription does not decrement stock; dispensing an invoice does, transactionally and idempotently.

## Administration and examples

`GET /admin/dashboard`, `GET/PATCH /admin/settings`, and `GET/POST /admin/staff` provide clinic operations and configuration. Creating staff is restricted to a super administrator. SMS reminders are dispatched by running `python -m app.cli send-reminders` from a scheduler.

Example patient registration:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/patients/register \
  -H 'Content-Type: application/json' \
  -d '{"first_name":"آزمایشی","last_name":"نمونه","mobile":"09120000000","birth_date":"1385-01-01","marital_status":"single","password":"example-password-2026","password_confirmation":"example-password-2026"}'
```

The full schema, request constraints, and response models are served from `/openapi.json`.
