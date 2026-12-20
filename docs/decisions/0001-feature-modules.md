# ADR 0001 · Organize code by feature

**Status** Accepted

Group each feature’s HTTP interface, services, and optional persistence under `app/modules/`. Feature-local changes stay together as the API grows. Cross-feature operations use public contracts, which requires explicit composition when a workflow spans modules.
