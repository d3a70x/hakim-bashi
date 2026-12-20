# Add a module

1. Define the feature’s behavior and whether it needs a database or another external system.
2. Create `app/modules/<feature_name>/`. Start with `router.py`, `schemas.py`, and a `service.py` when you have business rules to test.
3. Use a module-level provider in `dependencies.py` when the service needs composition. Choose a repository and ORM models only for relational data. Add a protocol if the service needs a fake or interchangeable implementations.
4. In `app/main.py`, import the feature router and pass it in `create_app(api_routers=(feature_router,))`. The factory mounts these routers under `API_PREFIX`. Keep operational routes at the root.
5. Add service and HTTP tests, plus database tests and migrations where applicable. Update configuration and docs for changed behavior.

## Adopt the slug example

Copy the slug router, schemas, service, and dependency provider from [the example](../examples/stateless_module/) into `app/modules/slugs/`. Update imports from `examples.stateless_module` to `app.modules.slugs`. Register the router in `app/main.py`, then move or adapt the matching unit and integration tests. The example entry point demonstrates how to run just that feature with the operational core.

## Adopt the Items example

Copy the feature files and migrations from [the Items example](../examples/database_module/) to `app/modules/items/` and update package paths. Keep the migration app label consistent. Add the router and model registry explicitly when settings enable the database.

```python
from app.core.config import Settings
from app.factory import create_app

settings = Settings()
if settings.database_enabled:
    from app.modules.items.registration import ITEMS_DATABASE_APPS
    from app.modules.items.router import router as items_router

    app = create_app(settings, api_routers=(items_router,), database_apps=ITEMS_DATABASE_APPS)
else:
    app = create_app(settings)
```

Point the CLI config to the adopted registry, review [the migration workflow](database.md), and run the database suite. Keep model imports out of the disabled branch. When several modules need conditional wiring, collect registrations in a dedicated composition function called by the entry point.

As a feature grows, split it into internal `domain/`, `application/`, and `infrastructure/` packages. Keep its public service contracts and routing interface stable as internals move.
