# Architecture

The project groups capabilities by feature. Input validation, application logic, and persistence have independent responsibilities. Simple features can start with a router and schemas. Add services for business behavior, and add ports and adapters when a boundary improves testing or supports interchangeable implementations.

| Area | Owns | Dependency boundary |
| --- | --- | --- |
| `app/factory.py`, `app/api/router.py` | Application assembly and route registration | Composition may import feature interfaces and infrastructure wiring |
| `app/core/` | Settings, lifecycle, logging, and common error handling | Core configuration stays independent of business modules |
| Feature router and schemas | HTTP parameters, response contracts, and dependency injection | Call services and convert return values into API schemas |
| Feature service | Business rules and transaction boundaries | Use application types and explicit ports. Keep FastAPI and ORM details at the edges |
| Feature repository and models | Queries, integrity constraints, and record mapping | Keep ORM records and query objects inside persistence |
| `app/infrastructure/` | Lifecycle and connection setup for reusable integrations | Keep HTTP presentation outside the infrastructure layer |

A service can call another feature’s public service or application contract explicitly when a workflow spans modules. Move shared business rules only after a common contract emerges. A `shared/` package is optional and should have a clear cross-feature responsibility before it is introduced.

The application factory accepts settings, business routers, and named model registrations. The core installs request ID tracking, then optional CORS, then the unexpected-error boundary, then the optional ORM context. Expected failures are mapped by HTTP exception handlers. The request boundary owns logging and context propagation.

`/health` confirms the process is responding. `/ready` confirms lifespan startup and probes the database when enabled. The database probe checks connectivity. Apply migrations before serving schema-dependent traffic.

See the [decisions](decisions/) for the rationale and the [module guide](module-guide.md) for implementation steps.
