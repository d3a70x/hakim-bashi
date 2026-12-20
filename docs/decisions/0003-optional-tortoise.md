# ADR 0003 · Make Tortoise ORM opt-in

**Status** Accepted

Use the `db` extra, conditional imports, and lifespan-managed Tortoise connections. PostgreSQL uses asyncpg and local tests use SQLite. Tortoise 1.1 supplies the migration tool. Separate migration and app startup commands keep schema changes under explicit deployment control.
