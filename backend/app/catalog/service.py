from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.catalog.model import (
    CatalogProduct,
    Product,
    StockMovement,
    Store,
    StoreProduct,
)
from app.catalog.schema import (
    CatalogProductCreate,
    CatalogProductUpdate,
    SharedProductCreate,
    StoreCreate,
    StoreProductCreate,
)


class ProductNotFoundError(Exception):
    pass


class InsufficientStockError(Exception):
    pass


class StoreNotFoundError(Exception):
    pass


class StoreSetupRequiredError(Exception):
    pass


class SharedProductNotFoundError(Exception):
    pass


def list_public_stores(db: Session, search: str | None = None):
    query = db.query(Store).filter(
        Store.is_active.is_(True),
        Store.is_public.is_(True),
        Store.setup_required.is_(False),
    )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(Store.name.ilike(pattern) | Store.area.ilike(pattern))
    return query.order_by(Store.name.asc(), Store.id.asc()).all()


def get_public_store(db: Session, slug: str):
    return (
        db.query(Store)
        .filter(
            Store.slug == slug,
            Store.is_active.is_(True),
            Store.is_public.is_(True),
            Store.setup_required.is_(False),
        )
        .first()
    )


def list_admin_stores(db: Session):
    return db.query(Store).order_by(Store.name.asc(), Store.id.asc()).all()


def create_store(db: Session, payload: StoreCreate):
    store = Store(**payload.model_dump())
    db.add(store)
    try:
        db.commit()
        db.refresh(store)
        return store
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("A store with this slug already exists.") from exc


def _store_product_response(listing: StoreProduct, product: Product):
    return {
        "id": listing.id,
        "product_id": product.id,
        "sku": listing.sku,
        "name": product.name,
        "category": product.category,
        "description": product.description,
        "price": listing.price,
        "image_url": product.image_url,
        "location": listing.location,
        "in_stock": listing.quantity > 0,
        "updated_at": listing.updated_at,
    }


def list_public_store_products(
    db: Session,
    store_slug: str,
    search: str | None,
    category: str | None,
    limit: int,
    offset: int,
):
    store = get_public_store(db, store_slug)
    if store is None:
        raise StoreNotFoundError

    query = (
        db.query(StoreProduct, Product)
        .join(Product, Product.id == StoreProduct.product_id)
        .filter(StoreProduct.store_id == store.id, StoreProduct.is_active.is_(True))
    )
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(
            Product.name.ilike(pattern)
            | StoreProduct.sku.ilike(pattern)
            | Product.category.ilike(pattern)
            | Product.description.ilike(pattern)
        )
    if category:
        query = query.filter(Product.category.ilike(category.strip()))

    rows = (
        query.order_by(Product.name.asc(), StoreProduct.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_store_product_response(listing, product) for listing, product in rows]


def list_public_store_categories(db: Session, store_slug: str):
    store = get_public_store(db, store_slug)
    if store is None:
        raise StoreNotFoundError
    return [
        category
        for (category,) in (
            db.query(Product.category)
            .join(StoreProduct, StoreProduct.product_id == Product.id)
            .filter(
                StoreProduct.store_id == store.id,
                StoreProduct.is_active.is_(True),
            )
            .distinct()
            .order_by(Product.category.asc())
            .all()
        )
    ]


def get_public_store_product(db: Session, store_slug: str, listing_id: int):
    store = get_public_store(db, store_slug)
    if store is None:
        raise StoreNotFoundError
    row = (
        db.query(StoreProduct, Product)
        .join(Product, Product.id == StoreProduct.product_id)
        .filter(
            StoreProduct.id == listing_id,
            StoreProduct.store_id == store.id,
            StoreProduct.is_active.is_(True),
        )
        .first()
    )
    if row is None:
        raise ProductNotFoundError
    return _store_product_response(*row)


def list_admin_store_products(db: Session, store_id: int):
    store = db.query(Store.id).filter(Store.id == store_id).first()
    if store is None:
        raise StoreNotFoundError
    rows = (
        db.query(StoreProduct, Product)
        .join(Product, Product.id == StoreProduct.product_id)
        .filter(StoreProduct.store_id == store_id)
        .order_by(Product.name.asc(), StoreProduct.id.asc())
        .all()
    )
    result = []
    for listing, product in rows:
        item = _store_product_response(listing, product)
        item.update(
            store_id=listing.store_id,
            quantity=listing.quantity,
            low_stock_threshold=listing.low_stock_threshold,
            is_active=listing.is_active,
            created_at=listing.created_at,
        )
        result.append(item)
    return result


def create_store_product(db: Session, store_id: int, payload: StoreProductCreate):
    store = db.query(Store).filter(Store.id == store_id).first()
    if store is None:
        raise StoreNotFoundError
    if store.setup_required:
        raise StoreSetupRequiredError

    if payload.product_id is not None:
        product = db.query(Product).filter(Product.id == payload.product_id).first()
        if product is None:
            raise SharedProductNotFoundError
    else:
        product_fields: SharedProductCreate = payload.product
        product = Product(**product_fields.model_dump())
        db.add(product)
        db.flush()

    listing = StoreProduct(
        store_id=store_id,
        product_id=product.id,
        sku=payload.sku,
        price=payload.price,
        location=payload.location,
        quantity=0,
        low_stock_threshold=payload.low_stock_threshold,
    )
    db.add(listing)
    try:
        db.commit()
        db.refresh(listing)
        result = _store_product_response(listing, product)
        result.update(
            store_id=listing.store_id,
            quantity=listing.quantity,
            low_stock_threshold=listing.low_stock_threshold,
            is_active=listing.is_active,
            created_at=listing.created_at,
        )
        return result
    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "This store already has a listing for the product or SKU."
        ) from exc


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
