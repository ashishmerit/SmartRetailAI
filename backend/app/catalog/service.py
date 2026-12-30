from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog.model import CatalogProduct, StockMovement
from app.catalog.schema import CatalogProductCreate, CatalogProductUpdate


class ProductNotFoundError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


def list_shop_products(
    db: Session,
    search: str | None,
    category: str | None,
    limit: int,
    offset: int,
):
    query = db.query(CatalogProduct).filter(CatalogProduct.is_active.is_(True))

    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            CatalogProduct.name.ilike(pattern)
            | CatalogProduct.sku.ilike(pattern)
            | CatalogProduct.category.ilike(pattern)
            | CatalogProduct.description.ilike(pattern)
        )

    if category:
        query = query.filter(CatalogProduct.category.ilike(category.strip()))

    products = query.order_by(CatalogProduct.name.asc()).offset(offset).limit(limit).all()
    return [
        {
            "id": product.id,
            "sku": product.sku,
            "name": product.name,
            "category": product.category,
            "description": product.description,
            "price": product.price,
            "image_url": product.image_url,
            "location": product.location,
            "in_stock": product.quantity > 0,
        }
        for product in products
    ]


def get_shop_product(db: Session, product_id: int):
    product = (
        db.query(CatalogProduct)
        .filter(
            CatalogProduct.id == product_id,
            CatalogProduct.is_active.is_(True),
        )
        .first()
    )
    if product is None:
        raise ProductNotFoundError

    return {
        "id": product.id,
        "sku": product.sku,
        "name": product.name,
        "category": product.category,
        "description": product.description,
        "price": product.price,
        "image_url": product.image_url,
        "location": product.location,
        "in_stock": product.quantity > 0,
    }


def list_admin_products(db: Session):
    return db.query(CatalogProduct).order_by(CatalogProduct.name.asc()).all()


def list_shop_categories(db: Session):
    return [
        category
        for (category,) in (
            db.query(CatalogProduct.category)
            .filter(CatalogProduct.is_active.is_(True))
            .distinct()
            .order_by(CatalogProduct.category.asc())
            .all()
        )
    ]


def list_low_stock_products(db: Session):
    return (
        db.query(CatalogProduct)
        .filter(
            CatalogProduct.is_active.is_(True),
            CatalogProduct.quantity <= CatalogProduct.low_stock_threshold,
        )
        .order_by(CatalogProduct.quantity.asc(), CatalogProduct.name.asc())
        .all()
    )


def create_catalog_product(
    db: Session,
    payload: CatalogProductCreate,
    actor_user_id: int,
):
    product = CatalogProduct(
        sku=payload.sku,
        name=payload.name,
        category=payload.category,
        description=payload.description,
        price=payload.price,
        image_url=payload.image_url,
        location=payload.location,
        quantity=payload.quantity,
        low_stock_threshold=payload.low_stock_threshold,
    )
    db.add(product)

    try:
        db.flush()
        if payload.quantity > 0:
            db.add(
                StockMovement(
                    product_id=product.id,
                    movement_type="adjusted",
                    quantity_change=payload.quantity,
                    quantity_before=0,
                    quantity_after=payload.quantity,
                    note="Opening stock",
                    actor_user_id=actor_user_id,
                )
            )
        db.commit()
        db.refresh(product)
        return product
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("A product with this SKU already exists.") from exc


def update_catalog_product(
    db: Session,
    product_id: int,
    payload: CatalogProductUpdate,
):
    product = db.query(CatalogProduct).filter(CatalogProduct.id == product_id).first()
    if product is None:
        raise ProductNotFoundError

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    try:
        db.commit()
        db.refresh(product)
        return product
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("A product with this SKU already exists.") from exc


def record_stock_movement(
    db: Session,
    product_id: int,
    movement_type: str,
    quantity: int,
    note: str | None,
    actor_user_id: int,
):
    product = (
        db.query(CatalogProduct)
        .filter(CatalogProduct.id == product_id)
        .with_for_update()
        .first()
    )
    if product is None:
        raise ProductNotFoundError

    before = product.quantity
    if movement_type == "received":
        if quantity < 1:
            raise ValueError("Received quantity must be greater than zero.")
        after = before + quantity
    elif movement_type == "damaged":
        if quantity < 1:
            raise ValueError("Damaged quantity must be greater than zero.")
        after = before - quantity
        if after < 0:
            raise InsufficientStockError
    else:
        after = quantity

    product.quantity = after
    movement = StockMovement(
        product_id=product.id,
        movement_type=movement_type,
        quantity_change=after - before,
        quantity_before=before,
        quantity_after=after,
        note=note,
        actor_user_id=actor_user_id,
    )
    db.add(movement)
    db.commit()
    db.refresh(movement)
    return movement


def list_product_movements(db: Session, product_id: int):
    product_exists = (
        db.query(CatalogProduct.id)
        .filter(CatalogProduct.id == product_id)
        .first()
    )
    if product_exists is None:
        raise ProductNotFoundError

    return (
        db.query(StockMovement)
        .filter(StockMovement.product_id == product_id)
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
        .all()
    )
