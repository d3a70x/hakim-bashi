"""Store API contracts. Prices are whole Toman."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.shop.models import OrderStatus


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class CategoryWrite(Input):
    name: str = Field(min_length=1, max_length=100)
    active: bool = True


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    active: bool


class ProductWrite(Input):
    category_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    size: str = Field(default="", max_length=100)
    price: int = Field(ge=0, le=9_000_000_000_000)
    active: bool = True


class ProductCreate(ProductWrite):
    stock: int = Field(default=0, ge=0, le=1_000_000_000)
    image_data: str = Field(min_length=1, max_length=2_800_000)


class ProductUpdate(ProductWrite):
    image_data: str | None = Field(default=None, min_length=1, max_length=2_800_000)


class StockChange(Input):
    quantity_delta: int = Field(ge=-1_000_000_000, le=1_000_000_000)

    @field_validator("quantity_delta")
    @classmethod
    def nonzero(cls, value: int) -> int:
        if not value:
            raise ValueError("Quantity change must not be zero.")
        return value


class ProductResponse(BaseModel):
    id: int
    category: CategoryResponse
    name: str
    description: str
    size: str
    price: int
    stock: int
    active: bool
    image_url: str


class ProductPage(BaseModel):
    items: list[ProductResponse]
    total: int
    limit: int
    offset: int


class OrderLineCreate(Input):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=1, le=1000)


class OrderCreate(Input):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=7, max_length=20)
    address: str = Field(min_length=1, max_length=2000)
    items: list[OrderLineCreate] = Field(min_length=1, max_length=100)

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        value = value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        value = "".join(c for c in value if c not in " -()")
        if not value.removeprefix("+").isascii() or not value.removeprefix("+").isdigit():
            raise ValueError("Invalid phone number.")
        if not 7 <= len(value.removeprefix("+")) <= 15:
            raise ValueError("Invalid phone number.")
        return value

    @field_validator("items")
    @classmethod
    def unique_products(cls, value: list[OrderLineCreate]) -> list[OrderLineCreate]:
        if len({item.product_id for item in value}) != len(value):
            raise ValueError("Product IDs must be unique.")
        return value


class CheckoutOrder(OrderCreate):
    code: str = Field(pattern=r"^[0-9]{6}$")


class PaymentConfirmation(Input):
    reference: str = Field(min_length=1, max_length=120)


class OrderLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    product_id: int
    product_name: str
    quantity: int
    unit_price: int


class OrderReceipt(BaseModel):
    id: int
    total: int
    status: OrderStatus


class OrderResponse(OrderReceipt):
    first_name: str
    last_name: str
    phone: str
    address: str
    payment_reference: str | None
    paid_at: datetime | None
    shipped_at: datetime | None
    created_at: datetime
    items: list[OrderLineResponse]


class OrderPage(BaseModel):
    items: list[OrderResponse]
    total: int
    limit: int
    offset: int
