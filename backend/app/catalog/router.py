from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import require_admin
from app.auth.model import User
from app.catalog.schema import (
    CatalogProductAdminResponse,
    CatalogProductCreate,
    CatalogProductUpdate,
    ShopProductResponse,
    StoreAdminResponse,
    StoreCatalogProductResponse,
    StoreCreate,
    StoreDirectoryResponse,
    StoreProductAdminResponse,
    StoreProductCreate,
    StockMovementCreate,
    StockMovementResponse,
)
from app.catalog.service import (
    InsufficientStockError,
    ProductNotFoundError,
    SharedProductNotFoundError,
    StoreNotFoundError,
    StoreSetupRequiredError,
    create_store,
    create_store_product,
    create_catalog_product,
    get_shop_product,
    get_public_store,
    get_public_store_product,
    list_admin_stores,
    list_admin_store_products,
    list_admin_products,
    list_low_stock_products,
    list_product_movements,
    list_public_stores,
    list_public_store_categories,
    list_public_store_products,
    list_shop_categories,
    list_shop_products,
    record_stock_movement,
    update_catalog_product,
)
from app.database.database import get_db

router = APIRouter(prefix="/catalog", tags=["Product Catalog and Inventory"])


@router.get("/stores", response_model=list[StoreDirectoryResponse])
def get_store_directory(
    q: str | None = Query(default=None, max_length=160),
    db: Session = Depends(get_db),
):
    return list_public_stores(db, q)


@router.get("/stores/{store_slug}", response_model=StoreDirectoryResponse)
def get_store(
    store_slug: str,
    db: Session = Depends(get_db),
):
    store = get_public_store(db, store_slug)
    if store is None:
        raise HTTPException(status_code=404, detail="Store not found.")
    return store


@router.get(
    "/stores/{store_slug}/categories",
    response_model=list[str],
)
def get_store_categories(
    store_slug: str,
    db: Session = Depends(get_db),
):
    try:
        return list_public_store_categories(db, store_slug)
    except StoreNotFoundError:
        raise HTTPException(status_code=404, detail="Store not found.")


@router.get(
    "/stores/{store_slug}/products",
    response_model=list[StoreCatalogProductResponse],
)
def get_store_catalog(
    store_slug: str,
    q: str | None = Query(default=None, max_length=160),
    category: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    try:
        return list_public_store_products(db, store_slug, q, category, limit, offset)
    except StoreNotFoundError:
        raise HTTPException(status_code=404, detail="Store not found.")


@router.get(
    "/stores/{store_slug}/products/{listing_id}",
    response_model=StoreCatalogProductResponse,
)
def get_store_catalog_product(
    store_slug: str,
    listing_id: int,
    db: Session = Depends(get_db),
):
    try:
        return get_public_store_product(db, store_slug, listing_id)
    except StoreNotFoundError:
        raise HTTPException(status_code=404, detail="Store not found.")
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found in this store.")


@router.get(
    "/admin/stores",
    response_model=list[StoreAdminResponse],
)
def get_admin_stores(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return list_admin_stores(db)


@router.post(
    "/admin/stores",
    response_model=StoreAdminResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_store(
    payload: StoreCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        return create_store(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get(
    "/admin/stores/{store_id}/products",
    response_model=list[StoreProductAdminResponse],
)
def get_admin_store_products(
    store_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        return list_admin_store_products(db, store_id)
    except StoreNotFoundError:
        raise HTTPException(status_code=404, detail="Store not found.")


@router.post(
    "/admin/stores/{store_id}/products",
    response_model=StoreProductAdminResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_store_product(
    store_id: int,
    payload: StoreProductCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        return create_store_product(db, store_id, payload)
    except StoreNotFoundError:
        raise HTTPException(status_code=404, detail="Store not found.")
    except SharedProductNotFoundError:
        raise HTTPException(status_code=404, detail="Shared product not found.")
    except StoreSetupRequiredError:
        raise HTTPException(
            status_code=409,
            detail="Complete review of the legacy store before adding listings.",
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/categories", response_model=list[str], deprecated=True)
def get_categories(db: Session = Depends(get_db)):
    return list_shop_categories(db)


@router.get("/products", response_model=list[ShopProductResponse], deprecated=True)
def search_products(
    q: str | None = Query(default=None, max_length=160),
    category: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return list_shop_products(db, q, category, limit, offset)


@router.get("/products/{product_id}", response_model=ShopProductResponse, deprecated=True)
def get_product(product_id: int, db: Session = Depends(get_db)):
    try:
        return get_shop_product(db, product_id)
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found.")


@router.get(
    "/admin/products",
    response_model=list[CatalogProductAdminResponse],
    deprecated=True,
)
def get_admin_products(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return list_admin_products(db)


@router.get(
    "/admin/low-stock",
    response_model=list[CatalogProductAdminResponse],
    deprecated=True,
)
def get_low_stock_products(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return list_low_stock_products(db)


@router.post(
    "/admin/products",
    response_model=CatalogProductAdminResponse,
    status_code=status.HTTP_201_CREATED,
    deprecated=True,
)
def create_product(
    payload: CatalogProductCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    try:
        return create_catalog_product(db, payload, admin.id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.patch(
    "/admin/products/{product_id}",
    response_model=CatalogProductAdminResponse,
    deprecated=True,
)
def update_product(
    product_id: int,
    payload: CatalogProductUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    if not payload.model_fields_set:
        raise HTTPException(status_code=422, detail="At least one field is required.")
    try:
        return update_catalog_product(db, product_id, payload)
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found.")
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post(
    "/admin/products/{product_id}/stock-movements",
    response_model=StockMovementResponse,
    status_code=status.HTTP_201_CREATED,
    deprecated=True,
)
def add_stock_movement(
    product_id: int,
    payload: StockMovementCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if payload.movement_type != "adjusted" and payload.quantity == 0:
        raise HTTPException(
            status_code=422,
            detail="Received and damaged quantities must be greater than zero.",
        )
    try:
        return record_stock_movement(
            db,
            product_id,
            payload.movement_type,
            payload.quantity,
            payload.note,
            admin.id,
        )
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found.")
    except InsufficientStockError:
        raise HTTPException(
            status_code=409,
            detail="Damaged quantity cannot exceed the available stock.",
        )


@router.get(
    "/admin/products/{product_id}/stock-movements",
    response_model=list[StockMovementResponse],
    deprecated=True,
)
def get_stock_movements(
    product_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    try:
        return list_product_movements(db, product_id)
    except ProductNotFoundError:
        raise HTTPException(status_code=404, detail="Product not found.")
