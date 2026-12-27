"""Pharmacy catalog, price, and inventory endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.modules.auth.dependencies import require_roles
from app.modules.auth.models import Role, UserRecord
from app.modules.pharmacy.dependencies import PharmacyServiceDependency
from app.modules.pharmacy.models import Medication
from app.modules.pharmacy.schemas import (
    BulkPriceChange,
    InventoryAdjustment,
    InventoryMovementResponse,
    MedicationCategoryResponse,
    MedicationCategoryWrite,
    MedicationPage,
    MedicationResponse,
    MedicationWrite,
    PriceChange,
    PriceHistoryResponse,
)

router = APIRouter(prefix="/pharmacy", tags=["Admin Pharmacy"])
MedicationID = Annotated[int, Path(ge=1)]
Pharmacist = Annotated[
    UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR, Role.RECEPTIONIST))
]
Manager = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]


def medication_response(row: Medication) -> MedicationResponse:
    return MedicationResponse(
        id=row.id,
        code=row.code,
        name=row.name,
        category_id=row.category_id,
        category_name=row.category.name,
        pharmaceutical_form=row.pharmaceutical_form,
        unit=row.unit,
        sale_price=int(row.sale_price),
        stock_quantity=row.stock_quantity,
        low_stock_threshold=row.low_stock_threshold,
        description=row.description,
        active=row.active,
        default_dosage=row.default_dosage,
        default_frequency=row.default_frequency,
        default_timing=row.default_timing,
        default_duration_days=row.default_duration_days,
        default_method=row.default_method,
        default_instructions=row.default_instructions,
        additional_instructions=row.additional_instructions,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get("/categories", response_model=list[MedicationCategoryResponse])
async def list_categories(service: PharmacyServiceDependency, _: Pharmacist):
    return [MedicationCategoryResponse.model_validate(row) for row in await service.categories()]


@router.post("/categories", response_model=MedicationCategoryResponse, status_code=201)
async def create_category(
    payload: MedicationCategoryWrite, service: PharmacyServiceDependency, _: Manager
):
    row = await service.create_category(payload.name)
    return MedicationCategoryResponse.model_validate(row)


@router.patch("/categories/{category_id}", response_model=MedicationCategoryResponse)
async def set_category_active(
    category_id: MedicationID, active: bool, service: PharmacyServiceDependency, _: Manager
):
    return MedicationCategoryResponse.model_validate(
        await service.set_category_active(category_id, active)
    )


@router.put("/categories/{category_id}", response_model=MedicationCategoryResponse)
async def update_category(
    category_id: MedicationID,
    payload: MedicationCategoryWrite,
    service: PharmacyServiceDependency,
    _: Manager,
):
    return MedicationCategoryResponse.model_validate(
        await service.update_category(category_id, payload.name, payload.active)
    )


@router.delete("/categories/{category_id}", status_code=204)
async def delete_category(
    category_id: MedicationID, service: PharmacyServiceDependency, _: Manager
):
    await service.delete_category(category_id)
    return Response(status_code=204)


@router.post("/medications", response_model=MedicationResponse, status_code=201)
async def create_medication(
    payload: MedicationWrite, service: PharmacyServiceDependency, _: Manager
) -> MedicationResponse:
    return medication_response(await service.create_medication(payload.model_dump()))


@router.get("/medications", response_model=MedicationPage)
async def list_medications(
    service: PharmacyServiceDependency,
    _: Pharmacist,
    search: str | None = None,
    category_id: int | None = Query(default=None, gt=0),
    low_stock: bool = False,
    active: bool | None = True,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0, le=1_000_000)] = 0,
) -> MedicationPage:
    rows, total = await service.list_medications(
        search, category_id, low_stock, active, limit, offset
    )
    return MedicationPage(
        items=[medication_response(row) for row in rows], total=total, limit=limit, offset=offset
    )


@router.put("/medications/{medication_id}", response_model=MedicationResponse)
async def update_medication(
    medication_id: MedicationID,
    payload: MedicationWrite,
    service: PharmacyServiceDependency,
    _: Manager,
) -> MedicationResponse:
    return medication_response(
        await service.update_medication(medication_id, payload.model_dump(exclude_unset=True))
    )


@router.patch("/medications/{medication_id}/active", response_model=MedicationResponse)
async def set_medication_active(
    medication_id: MedicationID, active: bool, service: PharmacyServiceDependency, _: Manager
) -> MedicationResponse:
    return medication_response(await service.set_active(medication_id, active))


@router.post("/medications/{medication_id}/price", response_model=MedicationResponse)
async def change_price(
    medication_id: MedicationID,
    payload: PriceChange,
    service: PharmacyServiceDependency,
    actor: Manager,
) -> MedicationResponse:
    return medication_response(await service.change_price(medication_id, payload.sale_price, actor))


@router.post("/medications/bulk-price", response_model=list[MedicationResponse])
async def bulk_change_prices(
    payload: BulkPriceChange, service: PharmacyServiceDependency, actor: Manager
) -> list[MedicationResponse]:
    rows = await service.bulk_change_prices(
        [(item.medication_id, item.sale_price) for item in payload.items], actor
    )
    return [medication_response(row) for row in rows]


@router.post("/medications/{medication_id}/stock", response_model=MedicationResponse)
async def adjust_stock(
    medication_id: MedicationID,
    payload: InventoryAdjustment,
    service: PharmacyServiceDependency,
    actor: Pharmacist,
) -> MedicationResponse:
    return medication_response(
        await service.adjust_stock(medication_id, payload.quantity_delta, payload.note, actor)
    )


@router.get("/medications/{medication_id}/history")
async def medication_history(
    medication_id: MedicationID, service: PharmacyServiceDependency, _: Pharmacist
):
    prices, movements = await service.history(medication_id)
    return {
        "prices": [
            PriceHistoryResponse(
                id=row.id,
                old_price=int(row.old_price),
                new_price=int(row.new_price),
                changed_by_id=row.changed_by_id,
                created_at=row.created_at,
            )
            for row in prices
        ],
        "movements": [
            InventoryMovementResponse(
                id=row.id,
                medication_id=row.medication_id,
                movement_type=row.movement_type.value,
                quantity_delta=row.quantity_delta,
                note=row.note,
                created_at=row.created_at,
            )
            for row in movements
        ],
    }
