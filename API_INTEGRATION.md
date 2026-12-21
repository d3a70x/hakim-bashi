# Frontend API integration

The React application consumes the FastAPI OpenAPI contract. The checked-in TypeScript types were generated from the enabled clinic API with its default `/api/v1` prefix. Health and readiness are served separately by the backend.

| Frontend area | Verified API groups |
| --- | --- |
| Sign-in, registration, recovery and account changes | `/auth` login, registration, refresh, logout, recovery, password and mobile change |
| Staff operations | `/admin/dashboard`, `/admin/settings`, `/admin/staff` |
| Patient management | `/patients` records, linking, account actions, status history, own profile and preferences |
| Schedules and bookings | `/appointments` schedule, availability, closure conflicts, closure, booking and lifecycle actions |
| Clinical settings and care | `/problem-categories`, `/temperament-templates`, `/examinations`, `/prescriptions` including item defaults, finalization and PDF |
| Pharmacy | `/pharmacy` catalog, categories, price history, bulk prices and stock |
| Invoices | `/billing/invoices` create, list, detail, payment, refund, dispense, cancellation and PDF |

The centralized client uses `openapi-fetch`, normalizes Problem Details to Persian feedback and retries an authenticated request once after a successful refresh. Concurrent 401 responses share a single refresh. The access token stays in memory. The opaque refresh token lives in the current tab's session storage for restoration on reload. User-specific query cache is cleared on account changes or logout. The API is the authority for identity, roles, data access, appointment availability and totals.

TanStack Query manages server-state caching, abort signals and mutation invalidation. The booking grid uses UTC date arithmetic for consecutive dates and the configured clinic timezone for today's date and display. Dates cross the API boundary as normalized Gregorian strings where that contract accepts them, and slots are submitted using the exact start timestamp returned by the server.

PDF preview and download fetch authenticated backend blobs. Print previews use the backend's configured paper size and font. The invoice payment modal keeps an idempotency key across retries of the same submission.

## Regenerate types

Run the clinic backend with docs enabled and its default API prefix, then from the repository root:

```bash
curl -fsS http://127.0.0.1:8000/openapi.json -o /tmp/hakim-bashi-openapi.json
npm --prefix frontend run api:generate -- /tmp/hakim-bashi-openapi.json -o src/lib/openapi.ts
```

The Vite dev server proxies API requests to `API_PROXY_TARGET`. In Compose, Nginx serves the SPA and proxies the configured `API_PREFIX` to FastAPI on the internal network. Runtime settings for prefix, timezone and configured doctor IDs are injected into `runtime-config.js` when the web container starts. These settings are public and must contain only non-secret values.
