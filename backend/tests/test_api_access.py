"""API smoke checks for route wiring and role boundaries.

Run from backend/ with `python -m pytest`. The app imports its local ML artifacts,
but these checks do not run inference or call Gemini.
"""

import os
import sqlite3
import tempfile
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config


TEST_DB = Path(tempfile.gettempdir()) / f"smartretail-{uuid4().hex}.sqlite"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["GEMINI_API_KEY"] = "test-key-not-used-by-these-tests"
os.environ["SECRET_KEY"] = "test-only-secret-key-for-api-contract-tests"
os.environ["YOLO_CONFIG_DIR"] = str(Path(tempfile.gettempdir()) / "smartretail-yolo-test")

alembic_config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
command.upgrade(alembic_config, "head")

from fastapi.testclient import TestClient

from app.auth.model import User
from app.auth.service import hash_password
from app.catalog.model import StoreProduct
from app.customer.model import Customer
from app.database.database import SessionLocal, engine
from app.visit.model import Visit
from app.main import app


@pytest.fixture(scope="module")
def api_client():
    db = SessionLocal()
    customer = Customer(
        name="Milestone Customer",
        email="milestone-customer@example.com",
        phone="5550102",
    )
    db.add(customer)
    db.flush()
    db.add_all(
        [
            User(
                email="milestone-admin@example.com",
                password_hash=hash_password("admin-test-password"),
                role="ADMIN",
                is_active=True,
            ),
            User(
                email="milestone-customer@example.com",
                password_hash=hash_password("customer-test-password"),
                role="CUSTOMER",
                customer_id=customer.id,
                is_active=True,
            ),
        ]
    )
    db.add(
        Visit(
            customer_id=customer.id,
            confidence=99.0,
            location="Front entrance",
        )
    )
    db.commit()
    db.close()

    with TestClient(app) as client:
        yield client

    engine.dispose()
    try:
        TEST_DB.unlink()
    except FileNotFoundError:
        pass


def access_token(client, email, password):
    response = client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_admin_routes_reject_anonymous_and_customer_users(api_client):
    assert api_client.get("/customers/").status_code == 401
    assert api_client.get("/analytics/summary").status_code == 401

    customer_token = access_token(
        api_client,
        "milestone-customer@example.com",
        "customer-test-password",
    )
    headers = {"Authorization": f"Bearer {customer_token}"}

    assert api_client.get("/customers/", headers=headers).status_code == 403
    assert api_client.get("/analytics/summary", headers=headers).status_code == 403
    assert api_client.post("/enrollment/retrain", headers=headers).status_code == 403
    assert api_client.post(
        "/enrollment/customer",
        headers=headers,
        data={"name": "Not Allowed", "email": "blocked@example.com", "phone": "5550101"},
        files={"image": ("face.jpg", b"not-an-image", "image/jpeg")},
    ).status_code == 403
    assert api_client.post(
        "/auth/register/customer",
        headers=headers,
        json={"email": "new-customer@example.com", "password": "password123"},
    ).status_code == 403
    assert api_client.post(
        "/visit/start",
        headers=headers,
        files={"image": ("face.jpg", b"not-an-image", "image/jpeg")},
    ).status_code == 403
    assert api_client.post(
        "/products/predict",
        files={"image": ("item.jpg", b"not-an-image", "image/jpeg")},
    ).status_code == 401


def test_admin_routes_and_upload_validation(api_client):
    admin_token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    headers = {"Authorization": f"Bearer {admin_token}"}

    assert api_client.get("/customers/", headers=headers).status_code == 200
    assert api_client.get("/analytics/summary", headers=headers).status_code == 200
    assert api_client.post(
        "/products/predict",
        headers=headers,
        files={"image": ("item.txt", b"not-an-image", "text/plain")},
    ).status_code == 400
    invalid_upload = api_client.post(
        "/face-recognition/predict",
        headers=headers,
        files={"file": ("notes.txt", b"not-an-image", "text/plain")},
    )
    assert invalid_upload.status_code == 400

    visit_start_contract = app.openapi()["paths"].get("/visit/start")
    assert visit_start_contract is not None
    assert "post" in visit_start_contract


def test_duplicate_customer_returns_a_readable_conflict(api_client):
    token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "name": "Milestone Test Customer",
        "email": "duplicate-check@example.com",
        "phone": "5550100",
    }

    assert api_client.post("/customers/", headers=headers, json=payload).status_code == 200
    response = api_client.post("/customers/", headers=headers, json=payload)
    assert response.status_code == 409
    assert response.json()["message"] == "Customer with this email already exists."


def test_customer_profile_reviews_sentiment_and_chat_history(api_client, monkeypatch):
    customer_token = access_token(
        api_client,
        "milestone-customer@example.com",
        "customer-test-password",
    )
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    profile = api_client.get("/customers/me", headers=customer_headers)
    assert profile.status_code == 200
    assert profile.json()["email"] == "milestone-customer@example.com"

    visits = api_client.get("/customers/me/visits", headers=customer_headers)
    assert visits.status_code == 200
    assert len(visits.json()) == 1
    assert visits.json()[0]["location"] == "Front entrance"

    assert api_client.get("/customers/me/reviews", headers=customer_headers).json() == []
    monkeypatch.setattr(
        "app.review.service.sentiment_service.predict",
        lambda _text: "Positive",
    )
    review = api_client.post(
        "/reviews/",
        headers=customer_headers,
        json={"review": "The store was easy to navigate.", "rating": 5},
    )
    assert review.status_code == 200
    assert review.json()["sentiment"] == "Positive"

    history = api_client.get("/customers/me/reviews", headers=customer_headers)
    assert history.status_code == 200
    assert history.json()[0]["review"] == "The store was easy to navigate."

    chat = api_client.post(
        "/chat/me",
        headers=customer_headers,
        json={"user_message": "What is my name?"},
    )
    assert chat.status_code == 200
    assert chat.json()["bot_response"] == "Your name is Milestone Customer."

    captured_prompts = []
    monkeypatch.setattr(
        "app.chat.service.ask_gemini",
        lambda prompt: captured_prompts.append(prompt) or "Assistant test response.",
    )
    fallback_chat = api_client.post(
        "/chat/me",
        headers=customer_headers,
        json={"user_message": "Can you help me find an item?"},
    )
    assert fallback_chat.status_code == 200
    assert fallback_chat.json()["bot_response"] == "Assistant test response."
    assert "What is my name?" in captured_prompts[0]
    assert "Can you help me find an item?" in captured_prompts[0]

    chat_history = api_client.get("/chat/me", headers=customer_headers)
    assert chat_history.status_code == 200
    assert len(chat_history.json()) == 2
    assert chat_history.json()[0]["id"] == chat.json()["id"]
    assert chat_history.json()[1]["id"] == fallback_chat.json()["id"]

    admin_token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    admin_reviews = api_client.get(
        "/reviews/admin",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_reviews.status_code == 200
    assert admin_reviews.json()[0]["id"] == review.json()["id"]


def test_admin_can_register_customer_account(api_client):
    admin_token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    email = f"account-{uuid4().hex}@example.com"

    customer = api_client.post(
        "/customers/",
        headers=admin_headers,
        json={"name": "Account Test", "email": email, "phone": "5550103"},
    )
    assert customer.status_code == 200

    registered = api_client.post(
        "/auth/register/customer",
        headers=admin_headers,
        json={"email": email, "password": "customer-test-password"},
    )
    assert registered.status_code == 201
    assert registered.json()["role"] == "CUSTOMER"

    login = api_client.post(
        "/auth/login",
        json={"email": email, "password": "customer-test-password"},
    )
    assert login.status_code == 200
    assert login.json()["customer_id"] == customer.json()["id"]


def test_visit_face_and_product_route_contracts(api_client, monkeypatch):
    admin_token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    headers = {"Authorization": f"Bearer {admin_token}"}

    from app.visit.schema import VisitResponse

    monkeypatch.setattr(
        "app.visit.router.start_visit_service",
        lambda _image, _db: VisitResponse(
            id=987,
            customer_id=1,
            confidence=97.5,
            location="Front entrance",
        ),
    )
    visit = api_client.post(
        "/visit/start",
        headers=headers,
        files={"image": ("visit.jpg", b"test image bytes", "image/jpeg")},
    )
    assert visit.status_code == 200
    assert visit.json()["id"] == 987

    from pathlib import Path

    face_paths = []

    def fake_face_predict(path):
        assert Path(path).is_file()
        face_paths.append(path)
        return {"customer": "Milestone Customer", "confidence": 91.0}

    monkeypatch.setattr("app.face_recognition.router.face_service.predict", fake_face_predict)
    face = api_client.post(
        "/face-recognition/predict",
        headers=headers,
        files={"file": ("face.jpg", b"test image bytes", "image/jpeg")},
    )
    assert face.status_code == 200
    assert face.json() == {"customer": "Milestone Customer", "confidence": 91.0}
    assert not Path(face_paths[0]).exists()

    product_paths = []
    def fake_product_predict(path):
        assert Path(path).is_file()
        product_paths.append(path)
        return [{
            "product": "bottle",
            "confidence": 88.5,
            "bbox": {"x1": 1, "y1": 2, "x2": 30, "y2": 40},
        }]

    monkeypatch.setattr("app.product_recognition.router.product_service.predict", fake_product_predict)
    product = api_client.post(
        "/products/predict",
        headers=headers,
        files={"image": ("product.jpg", b"test image bytes", "image/jpeg")},
    )
    assert product.status_code == 200
    assert product.json()[0]["product"] == "bottle"
    assert not Path(product_paths[0]).exists()


def test_catalog_inventory_lifecycle_and_public_search(api_client):
    admin_token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    customer_token = access_token(
        api_client,
        "milestone-customer@example.com",
        "customer-test-password",
    )
    customer_headers = {"Authorization": f"Bearer {customer_token}"}
    sku = f"SKU-{uuid4().hex[:10]}"
    payload = {
        "sku": sku,
        "name": "Wholegrain Cereal",
        "category": "Breakfast",
        "description": "A sample catalog item.",
        "price": "4.50",
        "image_url": None,
        "location": "Aisle 3, Shelf 2",
        "quantity": 5,
        "low_stock_threshold": 3,
    }

    assert api_client.get("/catalog/admin/products").status_code == 401
    assert api_client.get(
        "/catalog/admin/products", headers=customer_headers
    ).status_code == 403

    created = api_client.post(
        "/catalog/admin/products",
        headers=admin_headers,
        json=payload,
    )
    assert created.status_code == 201
    product = created.json()
    product_id = product["id"]
    assert product["quantity"] == 5

    duplicate = api_client.post(
        "/catalog/admin/products",
        headers=admin_headers,
        json={**payload, "sku": sku.lower()},
    )
    assert duplicate.status_code == 409

    public_result = api_client.get("/catalog/products", params={"q": sku})
    assert public_result.status_code == 200
    assert len(public_result.json()) == 1
    assert public_result.json()[0]["location"] == "Aisle 3, Shelf 2"
    assert public_result.json()[0]["in_stock"] is True
    assert "quantity" not in public_result.json()[0]
    assert "Breakfast" in api_client.get("/catalog/categories").json()

    update = api_client.patch(
        f"/catalog/admin/products/{product_id}",
        headers=admin_headers,
        json={"location": "Aisle 4, Shelf 1", "low_stock_threshold": 4},
    )
    assert update.status_code == 200
    assert update.json()["location"] == "Aisle 4, Shelf 1"
    assert api_client.patch(
        f"/catalog/admin/products/{product_id}",
        headers=admin_headers,
        json={"name": None},
    ).status_code == 422

    received = api_client.post(
        f"/catalog/admin/products/{product_id}/stock-movements",
        headers=admin_headers,
        json={"movement_type": "received", "quantity": 4, "note": "Delivery"},
    )
    assert received.status_code == 201
    assert received.json()["quantity_before"] == 5
    assert received.json()["quantity_after"] == 9

    damaged = api_client.post(
        f"/catalog/admin/products/{product_id}/stock-movements",
        headers=admin_headers,
        json={"movement_type": "damaged", "quantity": 2},
    )
    assert damaged.status_code == 201
    assert damaged.json()["quantity_change"] == -2
    assert damaged.json()["quantity_after"] == 7

    adjusted = api_client.post(
        f"/catalog/admin/products/{product_id}/stock-movements",
        headers=admin_headers,
        json={"movement_type": "adjusted", "quantity": 3},
    )
    assert adjusted.status_code == 201
    assert adjusted.json()["quantity_change"] == -4
    assert adjusted.json()["quantity_after"] == 3

    insufficient_damage = api_client.post(
        f"/catalog/admin/products/{product_id}/stock-movements",
        headers=admin_headers,
        json={"movement_type": "damaged", "quantity": 4},
    )
    assert insufficient_damage.status_code == 409
    zero_receipt = api_client.post(
        f"/catalog/admin/products/{product_id}/stock-movements",
        headers=admin_headers,
        json={"movement_type": "received", "quantity": 0},
    )
    assert zero_receipt.status_code == 422

    movements = api_client.get(
        f"/catalog/admin/products/{product_id}/stock-movements",
        headers=admin_headers,
    )
    assert movements.status_code == 200
    assert len(movements.json()) == 4
    assert all(movement["actor_user_id"] == 1 for movement in movements.json())

    low_stock = api_client.get("/catalog/admin/low-stock", headers=admin_headers)
    assert low_stock.status_code == 200
    assert any(item["id"] == product_id for item in low_stock.json())

    deactivated = api_client.patch(
        f"/catalog/admin/products/{product_id}",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert deactivated.status_code == 200
    assert api_client.get(
        "/catalog/products", params={"q": sku}
    ).json() == []


def test_store_scoped_catalog_keeps_shared_product_details_independent(api_client):
    admin_token = access_token(
        api_client,
        "milestone-admin@example.com",
        "admin-test-password",
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    customer_token = access_token(
        api_client,
        "milestone-customer@example.com",
        "customer-test-password",
    )
    customer_headers = {"Authorization": f"Bearer {customer_token}"}

    suffix = uuid4().hex[:8]
    store_a_response = api_client.post(
        "/catalog/admin/stores",
        headers=admin_headers,
        json={
            "slug": f"north-market-{suffix}",
            "name": f"North Market {suffix}",
            "area": "North District",
            "address": "10 Market Road",
        },
    )
    store_b_response = api_client.post(
        "/catalog/admin/stores",
        headers=admin_headers,
        json={
            "slug": f"south-market-{suffix}",
            "name": f"South Market {suffix}",
            "area": "South District",
            "address": "20 Market Road",
        },
    )
    assert store_a_response.status_code == 201
    assert store_b_response.status_code == 201
    store_a = store_a_response.json()
    store_b = store_b_response.json()

    first_listing = api_client.post(
        f"/catalog/admin/stores/{store_a['id']}/products",
        headers=admin_headers,
        json={
            "sku": f"NORTH-{suffix}",
            "price": "4.50",
            "location": "Aisle 2, Shelf 1",
            "low_stock_threshold": 2,
            "product": {
                "name": "Shared Oat Cereal",
                "category": "Breakfast",
                "brand": "Demo Foods",
                "description": "A shared product identity.",
            },
        },
    )
    assert first_listing.status_code == 201
    listing_a = first_listing.json()

    second_listing = api_client.post(
        f"/catalog/admin/stores/{store_b['id']}/products",
        headers=admin_headers,
        json={
            "product_id": listing_a["product_id"],
            "sku": f"SOUTH-{suffix}",
            "price": "5.25",
            "location": "Aisle 7, Shelf 3",
            "low_stock_threshold": 4,
        },
    )
    assert second_listing.status_code == 201
    listing_b = second_listing.json()
    assert listing_b["product_id"] == listing_a["product_id"]

    db = SessionLocal()
    try:
        stored_a = db.query(StoreProduct).filter_by(id=listing_a["id"]).one()
        stored_b = db.query(StoreProduct).filter_by(id=listing_b["id"]).one()
        stored_a.quantity = 6
        stored_b.quantity = 0
        db.commit()
    finally:
        db.close()

    public_stores = api_client.get("/catalog/stores", params={"q": suffix})
    assert public_stores.status_code == 200
    assert {item["id"] for item in public_stores.json()} == {
        store_a["id"],
        store_b["id"],
    }

    catalog_a = api_client.get(
        f"/catalog/stores/{store_a['slug']}/products",
    )
    catalog_b = api_client.get(
        f"/catalog/stores/{store_b['slug']}/products",
    )
    assert catalog_a.status_code == 200
    assert catalog_b.status_code == 200
    item_a = catalog_a.json()[0]
    item_b = catalog_b.json()[0]
    assert item_a["product_id"] == item_b["product_id"]
    assert item_a["price"] == "4.50"
    assert item_b["price"] == "5.25"
    assert item_a["location"] == "Aisle 2, Shelf 1"
    assert item_b["location"] == "Aisle 7, Shelf 3"
    assert item_a["in_stock"] is True
    assert item_b["in_stock"] is False
    assert "quantity" not in item_a
    assert "quantity" not in item_b

    wrong_store_lookup = api_client.get(
        f"/catalog/stores/{store_b['slug']}/products/{listing_a['id']}",
    )
    assert wrong_store_lookup.status_code == 404

    assert api_client.get(
        f"/catalog/admin/stores/{store_a['id']}/products",
        headers=customer_headers,
    ).status_code == 403


def test_multistore_migration_preserves_legacy_records(tmp_path):
    migration_db = tmp_path / "legacy-upgrade.sqlite"
    migration_url = f"sqlite:///{migration_db.as_posix()}"
    previous_url = os.environ.get("ALEMBIC_DATABASE_URL")
    os.environ["ALEMBIC_DATABASE_URL"] = migration_url
    migration_config = Config(
        str(Path(__file__).resolve().parents[1] / "alembic.ini")
    )

    try:
        command.upgrade(migration_config, "38c1d68dc0b7")
        with sqlite3.connect(migration_db) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(
                "INSERT INTO customers (id,name,email,phone,loyalty_points) "
                "VALUES (1,'Legacy Customer','legacy@example.com','5550001',7)"
            )
            db.execute(
                "INSERT INTO users "
                "(id,email,password_hash,role,customer_id,is_active,created_at) "
                "VALUES (1,'legacy@example.com','hash','CUSTOMER',1,1,'2026-01-01 10:00:00')"
            )
            db.execute(
                "INSERT INTO catalog_products "
                "(id,sku,name,category,description,price,image_url,location,quantity,"
                "low_stock_threshold,is_active,created_at,updated_at) "
                "VALUES (1,'LEGACY-1','Legacy Tea','Tea','Historic description',3.75,NULL,"
                "'Aisle 4',12,3,1,'2026-01-01 10:00:00','2026-01-02 11:00:00')"
            )
            db.execute(
                "INSERT INTO visits (id,customer_id,visit_time,confidence,location) "
                "VALUES (1,1,'2026-01-02 10:00:00',92.5,'Entrance')"
            )
            db.execute(
                "INSERT INTO reviews (id,customer_id,review,rating,sentiment) "
                "VALUES (1,1,'Historic review',5,'Positive')"
            )
            db.execute(
                "INSERT INTO chat_logs "
                "(id,customer_id,user_message,bot_response,timestamp) "
                "VALUES (1,1,'Historic question','Historic answer','2026-01-02 10:30:00')"
            )
            db.execute(
                "INSERT INTO stock_movements "
                "(id,product_id,movement_type,quantity_change,quantity_before,"
                "quantity_after,note,actor_user_id,created_at) "
                "VALUES (1,1,'received',12,0,12,'Historic delivery',1,'2026-01-01 10:00:00')"
            )

        command.upgrade(migration_config, "head")
        with sqlite3.connect(migration_db) as db:
            db.execute("PRAGMA foreign_keys=ON")
            assert db.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchone()[0] == "a17f3c92b640"
            assert db.execute(
                "SELECT name,email,loyalty_points FROM customers WHERE id=1"
            ).fetchone() == ("Legacy Customer", "legacy@example.com", 7)
            assert db.execute(
                "SELECT review FROM reviews WHERE id=1"
            ).fetchone()[0] == "Historic review"
            assert db.execute(
                "SELECT user_message,bot_response FROM chat_logs WHERE id=1"
            ).fetchone() == ("Historic question", "Historic answer")
            assert db.execute(
                "SELECT location,store_id FROM visits WHERE id=1"
            ).fetchone() == ("Entrance", None)
            assert db.execute(
                "SELECT store_id FROM reviews WHERE id=1"
            ).fetchone()[0] is None
            assert db.execute(
                "SELECT store_id FROM chat_logs WHERE id=1"
            ).fetchone()[0] is None

            store_row = db.execute(
                "SELECT id,is_active,is_public,setup_required FROM stores"
            ).fetchone()
            assert store_row is not None
            assert store_row[1:] == (0, 0, 1)
            listing = db.execute(
                "SELECT sp.id,p.name,sp.sku,sp.price,sp.location,sp.quantity,sp.low_stock_threshold "
                "FROM store_products sp JOIN products p ON p.id=sp.product_id"
            ).fetchone()
            assert listing == (
                1,
                "Legacy Tea",
                "LEGACY-1",
                3.75,
                "Aisle 4",
                12,
                3,
            )
            assert db.execute(
                "SELECT product_id,store_product_id,quantity_before,quantity_after,note "
                "FROM stock_movements WHERE id=1"
            ).fetchone() == (1, listing[0], 0, 12, "Historic delivery")
            assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    finally:
        if previous_url is None:
            os.environ.pop("ALEMBIC_DATABASE_URL", None)
        else:
            os.environ["ALEMBIC_DATABASE_URL"] = previous_url
