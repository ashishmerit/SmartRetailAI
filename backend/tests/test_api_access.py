"""API smoke checks for route wiring and role boundaries.

Run from backend/ with `python -m pytest`. The app imports its local ML artifacts,
but these checks do not run inference or call Gemini.
"""

import os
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
