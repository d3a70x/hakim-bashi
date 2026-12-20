# Conventions

- Use Python 3.12 typing and public type annotations. Prefer clear names and docstrings that explain behavior callers rely on. Run Ruff for lint and formatting and Pyright for type checking.
- Put I/O in async adapters. Use plain functions for pure calculations. Set explicit timeouts for network I/O and close shared clients in lifespan.
- Keep Pydantic API contracts separate from database models. Use explicit response fields and return conventional HTTP statuses. Keep success payloads specific to the endpoint.
- Raise expected errors with stable application codes and intentionally public detail. Core handlers map those errors to `application/problem+json`. Validation errors include locations and error codes. [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html)
- Use short, opaque `X-Request-ID` values. Valid IDs use 1–64 ASCII letters, digits, dots, underscores or hyphens, beginning with a letter or digit. Missing, invalid, and duplicate IDs receive generated UUIDs.
- Keep passwords, tokens, authorization headers, connection strings, sensitive bodies, and query parameters out of logs. Request logs use registered route templates. Unexpected errors use exception classes and source locations for server diagnostics. Treat application log messages and fields as potentially exported.
- Define a transaction in the service when related operations must succeed together. Let the repository translate known integrity errors and keep ORM lookups parameterized.
