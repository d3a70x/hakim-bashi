"""Unversioned liveness and readiness endpoints."""

from fastapi import APIRouter, HTTPException

from app.api.dependencies import RuntimeDependency
from app.core.error_handlers import problem_documentation
from app.modules.health.schemas import HealthResponse, ReadinessResponse

router = APIRouter(tags=["operations"])


@router.get("/health")
async def health() -> HealthResponse:
    """Report that the process is responding."""
    return HealthResponse()


@router.get("/ready", responses=problem_documentation(503))
async def ready(runtime: RuntimeDependency) -> ReadinessResponse:
    """Report whether startup completed and required dependencies are reachable."""
    if not runtime.started or (
        runtime.database is not None
        and not await runtime.database.is_ready(runtime.settings.database_readiness_timeout)
    ):
        raise HTTPException(status_code=503)
    return ReadinessResponse()
