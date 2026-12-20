"""HTTP adapter for Items CRUD."""

from typing import Annotated

from fastapi import APIRouter, Path, Query, Response

from app.core.error_handlers import problem_documentation
from examples.database_module.dependencies import ItemServiceDependency
from examples.database_module.schemas import ItemPage, ItemResponse, ItemWrite

router = APIRouter(prefix="/items", tags=["items"])
ItemID = Annotated[int, Path(ge=1, le=2_147_483_647)]


@router.post("", status_code=201, responses=problem_documentation(409))
async def create_item(payload: ItemWrite, service: ItemServiceDependency) -> ItemResponse:
    """Create an item."""
    item = await service.create(payload.name, payload.description)
    return ItemResponse.model_validate(item)


@router.get("")
async def list_items(
    service: ItemServiceDependency,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> ItemPage:
    """List items with limit and offset pagination."""
    items = await service.list(limit, offset)
    return ItemPage(
        items=[ItemResponse.model_validate(item) for item in items], limit=limit, offset=offset
    )


@router.get("/{item_id}", responses=problem_documentation(404))
async def get_item(item_id: ItemID, service: ItemServiceDependency) -> ItemResponse:
    """Retrieve an item by ID."""
    return ItemResponse.model_validate(await service.get(item_id))


@router.put("/{item_id}", responses=problem_documentation(404, 409))
async def replace_item(
    item_id: ItemID, payload: ItemWrite, service: ItemServiceDependency
) -> ItemResponse:
    """Replace an item's editable fields."""
    item = await service.replace(item_id, payload.name, payload.description)
    return ItemResponse.model_validate(item)


@router.delete("/{item_id}", status_code=204, responses=problem_documentation(404))
async def delete_item(item_id: ItemID, service: ItemServiceDependency) -> Response:
    """Delete an item by ID."""
    await service.delete(item_id)
    return Response(status_code=204)
