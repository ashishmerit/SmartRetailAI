"""add multi-store catalog and activity relationships

Revision ID: a17f3c92b640
Revises: 38c1d68dc0b7
Create Date: 2027-01-01
"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a17f3c92b640"
down_revision: Union[str, None] = "38c1d68dc0b7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _timestamp(value):
    return value if value is not None else datetime.now(timezone.utc).replace(tzinfo=None)


def upgrade() -> None:
    op.create_table(
        "stores",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("area", sa.String(length=160), nullable=False),
        sa.Column("address", sa.String(length=500), nullable=False),
        sa.Column("contact_phone", sa.String(length=40), nullable=True),
        sa.Column("opening_hours", sa.String(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_public", sa.Boolean(), nullable=False),
        sa.Column("setup_required", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stores_slug", "stores", ["slug"], unique=True)
    op.create_index("ix_stores_name", "stores", ["name"], unique=False)
    op.create_index("ix_stores_is_active", "stores", ["is_active"], unique=False)
    op.create_index("ix_stores_id", "stores", ["id"], unique=False)

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("brand", sa.String(length=120), nullable=True),
        sa.Column("barcode", sa.String(length=80), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("image_url", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_products_name", "products", ["name"], unique=False)
    op.create_index("ix_products_category", "products", ["category"], unique=False)
    op.create_index("ix_products_barcode", "products", ["barcode"], unique=False)
    op.create_index("ix_products_id", "products", ["id"], unique=False)

    op.create_table(
        "store_products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("store_id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("sku", sa.String(length=64), nullable=False),
        sa.Column("price", sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column("location", sa.String(length=160), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("low_stock_threshold", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["store_id"], ["stores.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("store_id", "product_id", name="uq_store_products_store_product"),
        sa.UniqueConstraint("store_id", "sku", name="uq_store_products_store_sku"),
    )
    op.create_index("ix_store_products_store_id", "store_products", ["store_id"], unique=False)
    op.create_index("ix_store_products_product_id", "store_products", ["product_id"], unique=False)
    op.create_index("ix_store_products_is_active", "store_products", ["is_active"], unique=False)
    op.create_index("ix_store_products_id", "store_products", ["id"], unique=False)

    with op.batch_alter_table("stock_movements") as batch_op:
        batch_op.add_column(sa.Column("store_product_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_stock_movements_store_product_id_store_products",
            "store_products",
            ["store_product_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        batch_op.create_index("ix_stock_movements_store_product_id", ["store_product_id"], unique=False)

    for table_name in ("visits", "reviews", "chat_logs"):
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.add_column(sa.Column("store_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(
                f"fk_{table_name}_store_id_stores",
                "stores",
                ["store_id"],
                ["id"],
                ondelete="SET NULL",
            )
            batch_op.create_index(f"ix_{table_name}_store_id", ["store_id"], unique=False)

    bind = op.get_bind()
    legacy_products = sa.Table("catalog_products", sa.MetaData(), autoload_with=bind)
    legacy_movements = sa.Table("stock_movements", sa.MetaData(), autoload_with=bind)
    product_rows = bind.execute(sa.select(legacy_products)).mappings().all()

    if product_rows:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        stores = sa.Table("stores", sa.MetaData(), autoload_with=bind)
        store_result = bind.execute(
            sa.insert(stores).values(
                slug="legacy-catalog-needs-review",
                name="Legacy catalog — store details need review",
                area="",
                address="",
                contact_phone=None,
                opening_hours=None,
                is_active=False,
                is_public=False,
                setup_required=True,
                created_at=now,
                updated_at=now,
            )
        )
        store_id = store_result.inserted_primary_key[0]

        products = sa.Table("products", sa.MetaData(), autoload_with=bind)
        listings = sa.Table("store_products", sa.MetaData(), autoload_with=bind)
        listing_by_legacy_id = {}
        for old in product_rows:
            created_at = _timestamp(old["created_at"])
            updated_at = _timestamp(old["updated_at"])
            product_result = bind.execute(
                sa.insert(products).values(
                    name=old["name"],
                    category=old["category"],
                    brand=None,
                    barcode=None,
                    description=old["description"],
                    image_url=old["image_url"],
                    created_at=created_at,
                    updated_at=updated_at,
                )
            )
            product_id = product_result.inserted_primary_key[0]
            listing_result = bind.execute(
                sa.insert(listings).values(
                    store_id=store_id,
                    product_id=product_id,
                    sku=old["sku"],
                    price=old["price"],
                    location=old["location"],
                    quantity=old["quantity"],
                    low_stock_threshold=old["low_stock_threshold"],
                    is_active=old["is_active"],
                    created_at=created_at,
                    updated_at=updated_at,
                )
            )
            listing_by_legacy_id[old["id"]] = listing_result.inserted_primary_key[0]

        for legacy_id, listing_id in listing_by_legacy_id.items():
            bind.execute(
                legacy_movements.update()
                .where(legacy_movements.c.product_id == legacy_id)
                .values(store_product_id=listing_id)
            )


def downgrade() -> None:
    for table_name in ("chat_logs", "reviews", "visits"):
        with op.batch_alter_table(table_name) as batch_op:
            batch_op.drop_index(f"ix_{table_name}_store_id")
            batch_op.drop_constraint(f"fk_{table_name}_store_id_stores", type_="foreignkey")
            batch_op.drop_column("store_id")

    with op.batch_alter_table("stock_movements") as batch_op:
        batch_op.drop_index("ix_stock_movements_store_product_id")
        batch_op.drop_constraint(
            "fk_stock_movements_store_product_id_store_products",
            type_="foreignkey",
        )
        batch_op.drop_column("store_product_id")

    op.drop_index("ix_store_products_id", table_name="store_products")
    op.drop_index("ix_store_products_is_active", table_name="store_products")
    op.drop_index("ix_store_products_product_id", table_name="store_products")
    op.drop_index("ix_store_products_store_id", table_name="store_products")
    op.drop_table("store_products")
    op.drop_index("ix_products_id", table_name="products")
    op.drop_index("ix_products_barcode", table_name="products")
    op.drop_index("ix_products_category", table_name="products")
    op.drop_index("ix_products_name", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_stores_id", table_name="stores")
    op.drop_index("ix_stores_is_active", table_name="stores")
    op.drop_index("ix_stores_name", table_name="stores")
    op.drop_index("ix_stores_slug", table_name="stores")
    op.drop_table("stores")
