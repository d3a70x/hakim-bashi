"""HTTP adapter for the slug service."""

from fastapi import APIRouter

from examples.stateless_module.dependencies import SlugServiceDependency
from examples.stateless_module.schemas import SlugRequest, SlugResponse

router = APIRouter(tags=["slugs"])


@router.post("/slugs")
async def create_slug(payload: SlugRequest, service: SlugServiceDependency) -> SlugResponse:
    """Generate a slug from submitted text."""
    return SlugResponse(slug=service.generate(payload.text))
