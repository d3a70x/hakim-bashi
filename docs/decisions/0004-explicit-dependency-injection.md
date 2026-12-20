# ADR 0004 · Wire dependencies explicitly

**Status** Accepted

Use constructors for service dependencies and FastAPI providers at the HTTP boundary. The factory composes routers and model registrations. Tests can pass fakes directly, and application wiring stays readable without a container or discovery system.
