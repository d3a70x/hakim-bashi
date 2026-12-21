# Frontend verification report

**Date:** 2026-12-21  
**Target:** React frontend served by the production-style Nginx image, backed by the clinic FastAPI service and an isolated PostgreSQL Compose volume. The browser suite ran in installed Google Chrome.

## Automated checks

| Check | Result |
| --- | --- |
| `make check` | Passed. 31 base tests and 42 database/common tests passed; Ruff, formatting, Pyright and lock verification passed. |
| `npm run lint` | Passed. |
| `npm test` | Passed. 7 tests across Jalali formatting and calendar grid behavior. |
| `npm run build` | Passed, including `tsc --noEmit`. Vite reports two non-fatal annotation-position warnings from Zod's bundled source. |
| `npm run test:e2e -- --reporter=list` | Passed. 9 browser tests against the Compose stack and PostgreSQL. |
| OpenAPI reproducibility | Passed. Regenerating types from the Compose API's OpenAPI document produced a byte-for-byte match. The document has 73 paths and 92 operations. |
| Compose and routing | Passed. `docker compose up --build -d --wait` brought up PostgreSQL, migrations, API and Nginx. The SPA and same-origin versioned API worked in browser tests. |

## Browser coverage

The nine tests cover these end-to-end workflows:

1. Change clinic print settings and create a receptionist.
2. Add a doctor schedule, book a staff appointment, reschedule it, and close a day with a booked appointment after reviewing affected appointments.
3. Show a live booking conflict, complete a valid patient booking, and cancel it.
4. Register a patient, verify pending access, approve the account, create and link a clinical record, edit the record, reject a duplicate record, search the record, update patient notification preferences, and open the patient dashboard and profile.
5. Reject an account with a reason, open status history, reactivate it, suspend it, and reactivate it again.
6. Guard protected routes, restore a patient session after reload, refresh a real session after a forced 401, deny an incorrect role, and log out.
7. Open both sign-in routes and submit a password-recovery request in the configured mock-SMS test mode.
8. Add a medication category and medication, change price, adjust stock, bulk-change price, save a clinical draft, edit a seeded recommendation, finalize and amend the exam, finalize the prescription, refund part of a payment, pay the balance, preview and download print files, dispense medication, verify stock deduction, cancel a separate unpaid invoice, and confirm the patient cannot see private notes or prices.
9. Check RTL direction, horizontal overflow, and reachable navigation at 360, 390, 768, 1280 and 1440 pixels.

The booking workflow uses a real 28-day Jalali grid. The suite also checks the responsive patient booking at mobile and desktop widths and reads the finalized visit, recommendation, prescription and private-note behavior from both staff and patient sessions.

## Print verification

Both downloads started with a PDF signature and returned `application/pdf`. Their pages were rasterized and visually inspected. The invoice is one page at A4 size, and the prescription is one page at A5 size after changing the clinic print setting.

The invoice preview iframe is present and the authenticated PDF endpoint returns a valid document. Headless Chrome leaves its built-in PDF viewer black in a screenshot, so the preview screenshot is not evidence of page rendering. The downloaded documents were separately rendered with Poppler and inspected here:

- [Invoice PDF, A4](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/invoice-print.pdf)
- [Invoice page render](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/invoice-page.png)
- [Prescription PDF, A5](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/prescription-print.pdf)
- [Prescription page render](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/prescription-page.png)

## Screenshots

Screenshots use fictional records from the isolated QA database.

- [Registration](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/01-registration.png), [admin dashboard](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/03-admin-dashboard.png), [account decision](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/04-approval.png)
- [Patient booking on mobile](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/15-booking-mobile.png), [booking on desktop](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/16-booking-desktop.png)
- [Examination form](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/19-examination.png), [prescription](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/20-prescription.png), [clinic settings](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/26-clinic-settings.png), [staff settings](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/27-staff.png)
- [Day closure with affected appointment](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/28-schedule-closure.png), [clinical amendment](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/28-amended-examination.png)
- [360px](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/25-dashboard-360.png), [390px](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/25-dashboard-390.png), [768px](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/25-dashboard-768.png), [1280px](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/25-dashboard-1280.png), [1440px](../../.codex/visualizations/2026/12/20/01a295c4-5797-7be2-9b61-94e3af7cccf0/frontend-qa/25-dashboard-1440.png)

## Remaining verification limits

- No Google Stitch URL or export was supplied or found in the repository. The fallback palette is implemented, but a pixel-level comparison needs those references.
- The browser suite tests the API's mock recovery flow. It does not send SMS through a production provider.
- Available backend contracts limit patient-safe doctor discovery, public registration-status lookup, some staff edits, arbitrary appointment blocking, independent paper size per document, and certain filters. See [the full API gap list](BACKEND_API_GAPS.md).
- The run covers the main role and transaction journeys, but it does not assert every input-validation branch, password-reset confirmation with a captured verification code, or separate doctor and receptionist views for every screen.
- Headless Chrome does not rasterize its native PDF plugin for screenshots. PDF downloads and page layouts were verified separately as described above.
