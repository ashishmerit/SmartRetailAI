from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.utils.helpers import current_timestamp


class Store(Base):
    __tablename__ = "stores"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), nullable=False, unique=True, index=True)
    name = Column(String(160), nullable=False, index=True)
    area = Column(String(160), nullable=False, default="")
    address = Column(String(500), nullable=False, default="")
    contact_phone = Column(String(40), nullable=True)
    opening_hours = Column(String(500), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    is_public = Column(Boolean, nullable=False, default=True)
    setup_required = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=current_timestamp)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=current_timestamp,
        onupdate=current_timestamp,
    )

    listings = relationship("StoreProduct", back_populates="store")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    brand = Column(String(120), nullable=True)
    barcode = Column(String(80), nullable=True, index=True)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, nullable=False, default=current_timestamp)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=current_timestamp,
        onupdate=current_timestamp,
    )

    listings = relationship("StoreProduct", back_populates="product")


class StoreProduct(Base):
    __tablename__ = "store_products"
    __table_args__ = (
        UniqueConstraint("store_id", "product_id", name="uq_store_products_store_product"),
        UniqueConstraint("store_id", "sku", name="uq_store_products_store_sku"),
    )

    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    sku = Column(String(64), nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    location = Column(String(160), nullable=False, default="")
    quantity = Column(Integer, nullable=False, default=0)
    low_stock_threshold = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    created_at = Column(DateTime, nullable=False, default=current_timestamp)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=current_timestamp,
        onupdate=current_timestamp,
    )

    store = relationship("Store", back_populates="listings")
    product = relationship("Product", back_populates="listings")
    stock_movements = relationship("StockMovement", back_populates="store_product")


class CatalogProduct(Base):
    __tablename__ = "catalog_products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(160), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    price = Column(Numeric(10, 2), nullable=False)
    image_url = Column(String(500), nullable=True)
    location = Column(String(160), nullable=False, default="")
    quantity = Column(Integer, nullable=False, default=0)
    low_stock_threshold = Column(Integer, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=True, index=True)
    created_at = Column(DateTime, nullable=False, default=current_timestamp)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=current_timestamp,
        onupdate=current_timestamp,
    )

    stock_movements = relationship(
        "StockMovement",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="StockMovement.created_at.desc()",
    )


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(
        Integer,
        ForeignKey("catalog_products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Nullable while the catalog API transitions from legacy products to store listings.
    store_product_id = Column(
        Integer,
        ForeignKey("store_products.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    movement_type = Column(String(20), nullable=False)
    quantity_change = Column(Integer, nullable=False)
    quantity_before = Column(Integer, nullable=False)
    quantity_after = Column(Integer, nullable=False)
    note = Column(String(500), nullable=True)
    actor_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, nullable=False, default=current_timestamp)

    product = relationship("CatalogProduct", back_populates="stock_movements")
    store_product = relationship("StoreProduct", back_populates="stock_movements")
