"""Shared dependency providers at the HTTP boundary."""

from typing import Annotated

from fastapi import Depends, Request

from app.core.lifespan import Runtime, get_runtime


async def request_runtime(request: Request) -> Runtime:
    """Resolve the current app instance's runtime."""
    return get_runtime(request.app)


RuntimeDependency = Annotated[Runtime, Depends(request_runtime)]
