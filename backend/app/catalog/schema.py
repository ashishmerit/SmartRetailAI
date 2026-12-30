from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CatalogProductCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=160)
    category: str = Field(min_length=1, max_length=100)
    description: str | None = None
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    image_url: str | None = Field(default=None, max_length=500)
    location: str = Field(min_length=1, max_length=160)
    quantity: int = Field(ge=0)
    low_stock_threshold: int = Field(ge=0)

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        return value.upper()


class CatalogProductUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    sku: str | None = Field(default=None, min_length=1, max_length=64)
    name: str | None = Field(default=None, min_length=1, max_length=160)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    price: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )
    image_url: str | None = Field(default=None, max_length=500)
    location: str | None = Field(default=None, min_length=1, max_length=160)
    low_stock_threshold: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @field_validator(
        "sku",
        "name",
        "category",
        "price",
        "location",
        "low_stock_threshold",
        "is_active",
    )
    @classmethod
    def reject_null_for_required_product_fields(cls, value):
        if value is None:
            raise ValueError("This field cannot be null.")
        return value

    @field_validator("sku")
    @classmethod
    def normalize_sku(cls, value: str) -> str:
        return value.upper()


class CatalogProductAdminResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    category: str
    description: str | None
    price: Decimal
    image_url: str | None
    location: str
    quantity: int
    low_stock_threshold: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ShopProductResponse(BaseModel):
    id: int
    sku: str
    name: str
    category: str
    description: str | None
    price: Decimal
    image_url: str | None
    location: str
    in_stock: bool


class StockMovementCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    movement_type: Literal["received", "adjusted", "damaged"]
    # For adjusted, quantity is the new on-hand total. For received/damaged,
    # it is the number of units added or removed.
    quantity: int = Field(ge=0)
    note: str | None = Field(default=None, max_length=500)


class StockMovementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    movement_type: str
    quantity_change: int
    quantity_before: int
    quantity_after: int
    note: str | None
    actor_user_id: int
    created_at: datetime
