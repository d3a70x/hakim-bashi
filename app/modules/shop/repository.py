"""Persistence for the store catalog and orders."""

from typing import Any

from tortoise.expressions import Q

from app.modules.shop.models import Category, Order, OrderItem, OrderStatus, Product, ProductImage


class ShopRepository:
    async def categories(self, public: bool = False):
        query = Category.filter(deleted_at=None)
        if public:
            query = query.filter(active=True)
        return await query.order_by("name")

    async def category(self, category_id: int, lock: bool = False):
        query = Category.filter(id=category_id, deleted_at=None)
        return await (query.select_for_update() if lock else query).first()

    async def deleted_category_named(self, name: str):
        return (
            await Category.filter(name=name, deleted_at__not_isnull=True)
            .select_for_update()
            .first()
        )

    async def create_category(self, values: dict[str, Any]):
        return await Category.create(**values)

    async def category_has_products(self, category_id: int) -> bool:
        return await Product.filter(category_id=category_id, deleted_at=None).exists()

    async def product(self, product_id: int, lock: bool = False):
        query = Product.filter(id=product_id, deleted_at=None).select_related("category")
        if lock:
            query = query.select_for_update(of=("shop_products",))
        return await query.first()

    async def products(
        self,
        public: bool,
        active: bool | None,
        category_id: int | None,
        search: str | None,
        limit: int,
        offset: int,
    ):
        query = Product.filter(deleted_at=None).select_related("category")
        if public:
            query = query.filter(active=True, category__active=True)
        elif active is not None:
            query = query.filter(active=active)
        if category_id is not None:
            query = query.filter(category_id=category_id)
        if search:
            query = query.filter(Q(name__icontains=search) | Q(description__icontains=search))
        total = await query.count()
        return await query.order_by("-id").offset(offset).limit(limit), total

    async def create_product(self, values: dict[str, Any]):
        row = await Product.create(**values)
        return await self.product(row.id)

    async def save_image(self, product_id: int, content_type: str, data: bytes):
        await ProductImage.update_or_create(
            defaults={"content_type": content_type, "data": data}, product_id=product_id
        )

    async def image(self, product_id: int):
        return await ProductImage.filter(product_id=product_id).first()

    async def create_order(self, values: dict[str, Any], items: list[dict[str, Any]]):
        row = await Order.create(**values)
        await OrderItem.bulk_create([OrderItem(order_id=row.id, **item) for item in items])
        return row

    async def order_by_key(self, key: str):
        return await Order.filter(request_key=key).first()

    async def order(self, order_id: int, lock: bool = False):
        query = Order.filter(id=order_id)
        return await (query.select_for_update() if lock else query).first()

    async def order_items(self, order_id: int):
        return await OrderItem.filter(order_id=order_id).order_by("id")

    async def orders(self, status: OrderStatus | None, limit: int, offset: int):
        query = Order.all()
        if status is not None:
            query = query.filter(status=status)
        total = await query.count()
        return await query.order_by("-id").offset(offset).limit(limit), total
