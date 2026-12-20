# ADR 0002 · Apply Clean Architecture at concrete boundaries

**Status** Accepted

Keep business services independent of FastAPI and storage libraries. Use explicit API schemas and map ORM results to application values at repository boundaries. Add deeper domain or application subpackages when a feature’s complexity justifies them.
