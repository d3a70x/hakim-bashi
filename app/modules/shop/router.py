"""Administrative store APIs and public catalog/guest order endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Path, Query, Request, Response

from app.core.exceptions import AuthenticationError, NotFoundError
from app.modules.auth.dependencies import require_roles
from app.modules.auth.dependencies_provider import AuthServiceDependency
from app.modules.auth.models import Role, UserRecord
from app.modules.auth.schemas import RecoveryRequest
from app.modules.auth.service import normalize_iranian_mobile
from app.modules.shop.dependencies import ShopServiceDependency
from app.modules.shop.models import OrderStatus, Product
from app.modules.shop.schemas import (
    CategoryResponse,
    CategoryWrite,
    CheckoutOrder,
    OrderCreate,
    OrderLineResponse,
    OrderPage,
    OrderReceipt,
    OrderResponse,
    PaymentConfirmation,
    ProductCreate,
    ProductPage,
    ProductResponse,
    ProductUpdate,
    StockChange,
)
from app.modules.shop.service import ShopService

router = APIRouter()
admin = APIRouter(prefix="/admin/shop", tags=["Admin Shop"])
public = APIRouter(prefix="/shop", tags=["Shop"])
Admin = Annotated[UserRecord, Depends(require_roles(Role.SUPER_ADMIN, Role.DOCTOR))]
ID = Annotated[int, Path(ge=1)]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0, le=1_000_000)]


def product_response(row: Product, request: Request, *, public: bool = False) -> ProductResponse:
    return ProductResponse(
        id=row.id,
        category=CategoryResponse.model_validate(row.category),
        name=row.name,
        description=row.description,
        size=row.size,
        price=row.price,
        stock=row.stock,
        active=row.active,
        image_url=request.url_for(
            "shop_product_image" if public else "admin_shop_product_image", product_id=row.id
        ).path,
    )


async def order_response(row, service: ShopService) -> OrderResponse:
    return OrderResponse(
        id=row.id,
        total=row.total,
        status=row.status,
        first_name=row.first_name,
        last_name=row.last_name,
        phone=row.phone,
        address=row.address,
        payment_reference=row.payment_reference,
        paid_at=row.paid_at,
        shipped_at=row.shipped_at,
        created_at=row.created_at,
        items=[
            OrderLineResponse.model_validate(item)
            for item in await service.repository.order_items(row.id)
        ],
    )


@admin.get("/categories", response_model=list[CategoryResponse])
async def admin_categories(service: ShopServiceDependency, _: Admin):
    return await service.repository.categories()


@admin.post("/categories", response_model=CategoryResponse, status_code=201)
async def create_category(payload: CategoryWrite, service: ShopServiceDependency, _: Admin):
    return await service.save_category(payload.model_dump())


@admin.put("/categories/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: ID, payload: CategoryWrite, service: ShopServiceDependency, _: Admin
):
    return await service.save_category(payload.model_dump(), category_id)


@admin.delete("/categories/{category_id}", status_code=204)
async def delete_category(category_id: ID, service: ShopServiceDependency, _: Admin):
    await service.delete_category(category_id)
    return Response(status_code=204)


@admin.get("/products", response_model=ProductPage)
async def admin_products(
    service: ShopServiceDependency,
    request: Request,
    _: Admin,
    active: bool | None = None,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    rows, total = await service.repository.products(
        False, active, category_id, search, limit, offset
    )
    return ProductPage(
        items=[product_response(row, request) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@admin.get("/products/{product_id}", response_model=ProductResponse)
async def admin_product(product_id: ID, service: ShopServiceDependency, request: Request, _: Admin):
    return product_response(await service.product(product_id), request)


@admin.post("/products", response_model=ProductResponse, status_code=201)
async def create_product(
    payload: ProductCreate, service: ShopServiceDependency, request: Request, _: Admin
):
    return product_response(await service.save_product(payload.model_dump()), request)


@admin.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: ID,
    payload: ProductUpdate,
    service: ShopServiceDependency,
    request: Request,
    _: Admin,
):
    return product_response(await service.save_product(payload.model_dump(), product_id), request)


@admin.patch("/products/{product_id}/stock", response_model=ProductResponse)
async def adjust_stock(
    product_id: ID, payload: StockChange, service: ShopServiceDependency, request: Request, _: Admin
):
    return product_response(await service.change_stock(product_id, payload.quantity_delta), request)


@admin.get("/products/{product_id}/image", name="admin_shop_product_image", response_class=Response)
async def admin_product_image(product_id: ID, service: ShopServiceDependency, _: Admin):
    await service.product(product_id)
    image = await service.repository.image(product_id)
    if image is None:
        raise NotFoundError("Shop product image not found.")
    return Response(
        content=image.data,
        media_type=image.content_type,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )


@admin.delete("/products/{product_id}", status_code=204)
async def delete_product(product_id: ID, service: ShopServiceDependency, _: Admin):
    await service.delete_product(product_id)
    return Response(status_code=204)


@admin.get("/orders", response_model=OrderPage)
async def admin_orders(
    service: ShopServiceDependency,
    _: Admin,
    status: OrderStatus | None = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    rows, total = await service.repository.orders(status, limit, offset)
    return OrderPage(
        items=[await order_response(row, service) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@admin.get("/orders/{order_id}", response_model=OrderResponse)
async def admin_order(order_id: ID, service: ShopServiceDependency, _: Admin):
    return await order_response(await service.order(order_id), service)


@admin.post("/orders/{order_id}/confirm-payment", response_model=OrderResponse)
async def confirm_payment(
    order_id: ID, payload: PaymentConfirmation, service: ShopServiceDependency, _: Admin
):
    return await order_response(await service.confirm_payment(order_id, payload.reference), service)


@admin.post("/orders/{order_id}/confirm-shipment", response_model=OrderResponse)
async def confirm_shipment(order_id: ID, service: ShopServiceDependency, _: Admin):
    return await order_response(await service.confirm_shipment(order_id), service)


@public.get("/categories", response_model=list[CategoryResponse])
async def public_categories(service: ShopServiceDependency):
    return await service.repository.categories(public=True)


@public.get("/products", response_model=ProductPage)
async def public_products(
    service: ShopServiceDependency,
    request: Request,
    category_id: Annotated[int | None, Query(gt=0)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    limit: Limit = 20,
    offset: Offset = 0,
):
    rows, total = await service.repository.products(True, None, category_id, search, limit, offset)
    return ProductPage(
        items=[product_response(row, request, public=True) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@public.get("/products/{product_id}/image", name="shop_product_image", response_class=Response)
async def product_image(product_id: ID, service: ShopServiceDependency):
    product = await service.product(product_id)
    if not product.active or not product.category.active:
        raise NotFoundError("Shop product not found.")
    image = await service.repository.image(product_id)
    if image is None:
        raise NotFoundError("Shop product image not found.")
    return Response(
        content=image.data,
        media_type=image.content_type,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-cache"},
    )


@public.post("/orders/verify/request", status_code=202)
async def request_checkout_code(payload: RecoveryRequest, auth: AuthServiceDependency):
    await auth.request_code(payload.mobile, "shop-checkout")
    return {"message": "Verification code sent."}


@public.post("/orders", response_model=OrderReceipt, status_code=201)
async def create_guest_order(
    payload: CheckoutOrder,
    service: ShopServiceDependency,
    auth: AuthServiceDependency,
    idempotency_key: Annotated[UUID | None, Header(alias="Idempotency-Key")] = None,
):
    mobile = normalize_iranian_mobile(payload.phone)
    order = OrderCreate.model_validate(
        {**payload.model_dump(exclude={"code"}), "phone": "0" + mobile.removeprefix("+98")}
    )
    key = str(idempotency_key) if idempotency_key else None
    async with auth.transaction():
        existing = await service.repository.order_by_key(key) if key else None
        if existing or await auth.consume_code(mobile, "shop-checkout", payload.code):
            row = await service.create_order(order, key)
            return OrderReceipt(id=row.id, total=row.total, status=row.status)
    raise AuthenticationError("The verification code is invalid or expired.")


router.include_router(admin)
router.include_router(public)
