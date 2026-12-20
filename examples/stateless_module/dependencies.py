"""Compose the stateless slug service for the HTTP adapter."""

from typing import Annotated

from fastapi import Depends

from examples.stateless_module.service import SlugService


async def get_slug_service() -> SlugService:
    """Build the service for a request."""
    return SlugService()


SlugServiceDependency = Annotated[SlugService, Depends(get_slug_service)]
