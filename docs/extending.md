# Extend the template

Add shared clients to application lifespan when they own connections or pools. Use typed settings for credentials, endpoints, and timeouts. Inject adapters into services from composition code and use explicit startup validation when a new integration is required.

| Capability | Placement and integration |
| --- | --- |
| PostgreSQL | Use the `db` extra and migrate explicitly. Keep feature queries in repositories |
| Redis or caching | Place client lifecycle under `app/infrastructure/cache/`. Put key and expiration rules in the owning feature and define cache behavior for failures |
| External REST APIs | Use a shared lifespan-managed `httpx.AsyncClient` with explicit timeouts. Put feature-specific payload mapping in its adapter. Promote HTTPX to runtime dependencies when adopted |
| Background task processing | Add worker entry points outside the web server. Delegate to services and make retried jobs idempotent |
| Scheduled jobs and queues | Use a scheduler or broker adapter and invoke the same services that own the workflow. Decide how to handle retries and duplicate delivery |
| Authentication and authorization | Compose identity extraction and verification at the HTTP edge or in a dedicated identity module. Enforce business authorization in services using a typed identity or policy |
| Webhooks | Give the owning feature a router. Verify signatures at the boundary, enforce replay rules, and hand accepted events to a service |
| WebSockets | Register a feature WebSocket router explicitly. Keep connection handling at the edge and session rules in services |
| File storage | Use a feature port and a storage adapter under the feature or shared infrastructure when several features require it |
| AI and LLM integrations | Put provider calls and timeout or retry policies in an adapter. Keep prompts, output validation, and fallback rules in the owning feature |
| Vector databases | Add a feature-specific search or storage port if the service must work with a replaceable backend |
| Observability | Instrument the application boundary with OpenTelemetry or another adapter. Propagate trace context to clients, use route templates for metrics labels, and configure exporters and redaction before enabling export |

Probes should account for dependencies that the service actually needs to accept traffic. Bound each check and return public status without connection details.
