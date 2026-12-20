"""Explicit composition of operational and versioned API routes."""

from collections.abc import Sequence

from fastapi import APIRouter

from app.core.error_handlers import problem_documentation
from app.modules.health.router import router as health_router


def create_router(api_prefix: str, api_routers: Sequence[APIRouter]) -> APIRouter:
    """Mount probes at the root and business routers under the configured prefix."""
    root = APIRouter()
    root.include_router(health_router)
    if api_routers:
        versioned = APIRouter(prefix=api_prefix, responses=problem_documentation(422))
        for router in api_routers:
            versioned.include_router(router)
        root.include_router(versioned)
    return root
