# ADR 0006 · Add abstractions for demonstrated needs

**Status** Accepted

Start with direct, feature-specific code. Introduce a port when a fake, another adapter, or a stable cross-boundary contract is needed. This keeps small features simple and gives growing features a path to evolve with evidence from their callers and tests.
