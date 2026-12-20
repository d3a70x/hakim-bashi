# Repository instructions

This repository is a reusable FastAPI template. It uses feature-based modules and pragmatic Clean Architecture. The default application serves operational probes. Use concrete code and explicit wiring, then add boundaries when the feature needs them.

## Source of truth

| Subject | Reference |
| --- | --- |
| Architecture and dependency rules | [Architecture](docs/architecture.md) and [decisions](docs/decisions/) |
| Python, HTTP, and async conventions | [Conventions](docs/conventions.md) |
| Settings and environment variables | [Configuration](docs/configuration.md) and [.env.example](.env.example) |
| Module layout and registration | [Module guide](docs/module-guide.md), [stateless example](examples/stateless_module/), and [database example](examples/database_module/) |
| Persistence, transactions, and migrations | [Database guide](docs/database.md) |
| Testing and CI | [Testing guide](docs/testing.md) and [CI workflow](.github/workflows/ci.yml) |

Ask agents that do not load this file automatically to read `AGENTS.md` before editing. Keep agent-specific instructions as pointers to this file.

## Architecture rules

- Place business features in `app/modules/<feature_name>/`. Follow the closest existing pattern and use the smallest file set that fits.
- Keep routers thin. Handle HTTP validation and dependency injection at the edge. Keep business rules in services that work independently of FastAPI and raise application exceptions.
- Keep ORM queries and records inside feature repositories. Use Tortoise ORM for relational persistence unless instructed otherwise. Add a feature-specific protocol when a fake or another adapter needs the same contract.
- Compose services and adapters explicitly with providers. Register routes and model modules explicitly. Keep database imports, dependencies, and startup work behind the `db` opt-in.
- Keep configuration and shared utilities independent of business features. Infrastructure may support services and repositories without depending on HTTP presentation. Avoid circular imports.
- Communicate across modules through public services or application contracts. Keep each module independently testable. Avoid direct cross-module repository or ORM model access.
- Preserve existing public behavior where practical. Add infrastructure only to serve a demonstrated requirement.

## Module workflow

1. Understand the requirement and its API or business behavior.
2. Determine whether it needs persistence.
3. Determine whether it needs external integrations.
4. Select the minimum module files.
5. Define request and response schemas and any application contracts.
6. Implement and test business rules in the service.
7. Add persistence or external adapters as required.
8. Wire dependencies at the HTTP or application composition boundary.
9. Register routes and applicable model modules explicitly.
10. Add tests for the relevant behavior and failure paths.
11. Update relevant guides and `.env.example` for configuration changes.
12. Run quality checks and both test modes when the change crosses the optional database boundary.

## Prohibited changes

- ORM queries in routers, `HTTPException` in services, or database dependencies in the base install
- Generic repositories, empty modules, or complex design patterns without a concrete use
- Dependencies with no documented purpose, silent architecture changes, unrelated edits, or rewrites of working code without a task requirement
- Disabling tests to pass CI or suppressing lint and type errors without a specific justification
- Secrets in commits, fixtures, logs, or configuration examples

## Commands and definition of done

| Task | Command |
| --- | --- |
| Install base / database extras | `uv sync --locked` / `uv sync --locked --extra db` |
| Serve the default app | `uv run uvicorn app.main:app --reload` |
| Format and verify formatting | `uv run --locked ruff format .` / `uv run --locked ruff format --check .` |
| Lint | `uv run --locked ruff check .` |
| Type check | `uv run --locked --extra db pyright` |
| Base tests | `make test` |
| Database and common tests | `make test-db` |
| Full local validation | `make check` |

A change is done when it follows the module and optional-infrastructure boundaries, has appropriate tests, passes applicable formatting, lint, type, and test checks, and documents configuration changes. Commit `uv.lock` with dependency changes. Report any checks you could not run and why.
