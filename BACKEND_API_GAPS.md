# Backend API gaps

Suggested route names below describe missing contracts. The frontend calls only endpoints present in the generated OpenAPI specification.

| Requested workflow | Missing contract in this backend | Current behavior |
| --- | --- | --- |
| Patient and receptionist doctor discovery | A patient/staff-safe `GET /doctors`; `GET /admin/staff` is super-admin only | Super admins use the staff list. Portal booking uses the configured doctor IDs or a doctor ID supplied by the clinic. |
| Public membership status | A patient-safe status lookup, such as `GET /auth/registration-status`, with proof of ownership and separate rejected/suspended states | Registration and pending login show pending state. Rejected and suspended states are available to staff. Patient login returns a common denial for both. |
| Account metadata and direct edits | Account-specific editable detail and last-successful-login timestamp, such as `GET/PATCH /patients/accounts/{id}` | Staff see available account fields and audit history. Linked clinical records have their own editor. |
| Change staff or permission policy | `PATCH /admin/staff/{id}` or editable permission policy | Super admins list and create staff with existing fixed roles. |
| Patient-specific sort and server-side filters | Sort fields for `GET /patients`; `patient_id` on appointment and invoice list endpoints | Patient list offers page-local name sorting. Staff record pages filter authorized appointment and invoice pages locally. |
| Staff prescription history | `GET /prescriptions` with patient/examination filters | Staff open prescriptions by known ID or immediately after creation. The patient portal uses the authorized finalized history at `GET /prescriptions/me`. |
| Cross-link patient visits and prescriptions | Patient-visible examination identifier on prescription responses | The portal presents visit and prescription histories and a link between the two sections. |
| Medication detail read | `GET /pharmacy/medications/{medication_id}` | Deep links locate the item through the authorized, paginated catalog. |
| Rename medication categories | Category update accepting a name, such as `PUT /pharmacy/categories/{id}` | Category creation and activate/deactivate work with existing routes. |
| Distinguish closed, full and off-schedule days | An availability day-state field beyond the slot list | Date cells classify available, unavailable, past or undetermined. |
| Block arbitrary appointment intervals and reopen days | Blocked-period CRUD; the current API supports full-day closure only | The existing closure workflow previews conflicts and sends the exact affected IDs. Schedules support recurring and date-specific periods. |
| Dedicated booking reference | A separate tracking code on appointment responses | The UI displays the server-returned appointment ID. |
| Independent paper-size selection per document | A per-document PDF size parameter | Staff set clinic paper size in settings. The browser preview uses the backend-generated PDF. |
| Historical customization flag | A persisted per-item customization marker or default snapshot | Prescription items always display server-saved names, prices and instructions. The editor indicates changes made during the current session. |
| Clear optional values | Some update services ignore null, including profile optional fields and parts of prescription items | Existing backend semantics determine whether a blank field removes a value. |
| SMS delivery and OTP read-back in test mode | Production SMS credentials, or a separately configured capture provider for browser tests | The API's mock mode accepts recovery requests and omits actual delivery. Live provider delivery was excluded from browser QA. |

The supplied brief contained no Stitch asset, URL or export. Authentication, dashboard, accounts, record, exam, pharmacy, prescription, billing, appointment calendar, patient portal and print screens use the fallback design and cannot be compared to Stitch. The spine input uses labeled region choices because no reference illustration was supplied.
