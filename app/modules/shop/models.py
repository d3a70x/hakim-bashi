"""Store catalog and guest orders."""

from enum import StrEnum
from typing import TYPE_CHECKING

from tortoise import fields
from tortoise.models import Model


class OrderStatus(StrEnum):
    AWAITING_PAYMENT = "AWAITING_PAYMENT"
    PAID = "PAID"
    SHIPPED = "SHIPPED"


class Category(Model):
    id = fields.IntField(primary_key=True)
    name = fields.CharField(max_length=100, unique=True)
    active = fields.BooleanField(default=True)
    deleted_at = fields.DatetimeField(null=True)

    class Meta(Model.Meta):
        table = "shop_categories"


class Product(Model):
    if TYPE_CHECKING:
        category_id: int

    id = fields.IntField(primary_key=True)
    category = fields.ForeignKeyField(
        "shop.Category", related_name="products", on_delete=fields.RESTRICT
    )
    name = fields.CharField(max_length=200)
    description = fields.TextField(default="")
    size = fields.CharField(max_length=100, default="")
    price = fields.BigIntField()
    stock = fields.IntField(default=0)
    active = fields.BooleanField(default=True)
    deleted_at = fields.DatetimeField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)
    updated_at = fields.DatetimeField(auto_now=True)

    class Meta(Model.Meta):
        table = "shop_products"


class ProductImage(Model):
    if TYPE_CHECKING:
        product_id: int

    id = fields.IntField(primary_key=True)
    product = fields.OneToOneField("shop.Product", related_name="image", on_delete=fields.CASCADE)
    content_type = fields.CharField(max_length=30)
    data = fields.BinaryField()

    class Meta(Model.Meta):
        table = "shop_product_images"


class Order(Model):
    id = fields.IntField(primary_key=True)
    first_name = fields.CharField(max_length=100)
    last_name = fields.CharField(max_length=100)
    phone = fields.CharField(max_length=20)
    address = fields.TextField()
    total = fields.BigIntField()
    status = fields.CharEnumField(OrderStatus, max_length=20, default=OrderStatus.AWAITING_PAYMENT)
    request_key = fields.CharField(max_length=36, unique=True, null=True)
    request_hash = fields.CharField(max_length=64, null=True)
    payment_reference = fields.CharField(max_length=120, null=True)
    paid_at = fields.DatetimeField(null=True)
    shipped_at = fields.DatetimeField(null=True)
    created_at = fields.DatetimeField(auto_now_add=True)

    class Meta(Model.Meta):
        table = "shop_orders"


class OrderItem(Model):
    if TYPE_CHECKING:
        order_id: int
        product_id: int

    id = fields.IntField(primary_key=True)
    order = fields.ForeignKeyField("shop.Order", related_name="items", on_delete=fields.CASCADE)
    product = fields.ForeignKeyField(
        "shop.Product", related_name="order_items", on_delete=fields.RESTRICT
    )
    product_name = fields.CharField(max_length=200)
    quantity = fields.IntField()
    unit_price = fields.BigIntField()

    class Meta(Model.Meta):
        table = "shop_order_items"


__models__ = (Category, Product, ProductImage, Order, OrderItem)
