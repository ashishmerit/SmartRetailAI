# SmartRetailAI API Reference

Base URL: `http://127.0.0.1:8000`

OpenAPI documentation: `http://127.0.0.1:8000/docs`

All protected endpoints require `Authorization: Bearer <access_token>`. The route groups below reflect the active FastAPI routers.

## Public and authentication

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/` | Public | API welcome message |
| `GET` | `/health` | Public | Health/version response |
| `POST` | `/auth/login` | Public | JSON email/password login; returns JWT and role |
| `POST` | `/auth/token` | Public | OAuth2 form login for OpenAPI authorization |
| `POST` | `/auth/register/customer` | Admin | Create an account for an already-enrolled customer |
| `GET` | `/auth/me` | Authenticated | Current account |

Customer accounts are linked to an existing customer record. In the current UI, admins create the customer and account through enrollment.

## Customers

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/customers/` | Admin | Create a customer record |
| `GET` | `/customers/` | Admin | List customer records |
| `GET` | `/customers/me` | Customer | Own profile |
| `GET` | `/customers/me/visits` | Customer | Own visit history |
| `GET` | `/customers/me/reviews` | Customer | Own reviews |

Duplicate customer email returns HTTP 409.

## Enrollment and face recognition

| Method | Route | Access | Input |
| --- | --- | --- | --- |
| `POST` | `/enrollment/customer` | Admin | Multipart `name`, `email`, `phone`, `image` |
| `POST` | `/enrollment/retrain` | Admin | No body; trains the current embedding dataset and reloads the face model |
| `POST` | `/face-recognition/predict` | Admin | Multipart image field `file` |

Enrollment appends an embedding and label. It does not call retraining automatically. The current face model returns a predicted identity and a confidence percentage.

## Visits

| Method | Route | Access | Input |
| --- | --- | --- | --- |
| `POST` | `/visit/start` | Admin | Multipart image field `image`; identifies and records a known customer visit |
| `GET` | `/visit/` | Admin | Visit history, newest first |

Visit responses include `id`, `customer_id`, `confidence`, `visit_time`, and `location`. For an identity with no matching customer record, the start endpoint returns `customer_id: 0` and does not persist a visit.

## Product detection

| Method | Route | Access | Input |
| --- | --- | --- | --- |
| `POST` | `/products/predict` | Authenticated customer or admin | Multipart image field `image` |

Returns a list of detected product labels, confidence percentages, and bounding boxes. Predictions are not persisted and do not represent inventory counts.

## Product catalog and inventory

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/catalog/stores` | Public | List active public stores; optional `q` searches store name and area |
| `GET` | `/catalog/stores/{store_slug}` | Public | Read one active public store |
| `GET` | `/catalog/stores/{store_slug}/categories` | Public | Categories listed by this store |
| `GET` | `/catalog/stores/{store_slug}/products` | Public | Search this store's active listings with optional `q`, `category`, `limit`, and `offset` |
| `GET` | `/catalog/stores/{store_slug}/products/{listing_id}` | Public | Read one listing only when it belongs to the selected store |
| `GET` | `/catalog/admin/stores` | Admin | List all stores, including inactive or setup-required stores |
| `POST` | `/catalog/admin/stores` | Admin | Create a store directory entry |
| `GET` | `/catalog/admin/stores/{store_id}/products` | Admin | List the selected store's listings, including exact stock counts |
| `POST` | `/catalog/admin/stores/{store_id}/products` | Admin | Add a shared product or attach an existing shared product to this store |
| `GET` | `/catalog/categories` | Public, deprecated | Legacy single-store category list |
| `GET` | `/catalog/products` | Public, deprecated | Legacy single-store product search |
| `GET` | `/catalog/products/{product_id}` | Public, deprecated | Legacy single-store product details |
| `GET` | `/catalog/admin/products` | Admin, deprecated | List legacy single-store products |
| `GET` | `/catalog/admin/low-stock` | Admin, deprecated | List legacy single-store low-stock products |
| `POST` | `/catalog/admin/products` | Admin, deprecated | Create a legacy single-store product and opening stock |
| `PATCH` | `/catalog/admin/products/{product_id}` | Admin, deprecated | Update a legacy single-store product |
| `POST` | `/catalog/admin/products/{product_id}/stock-movements` | Admin, deprecated | Change stock on a legacy single-store product |
| `GET` | `/catalog/admin/products/{product_id}/stock-movements` | Admin, deprecated | Read legacy single-store stock history |

Store-scoped public catalog responses return an `in_stock` flag and listing update time, but not the exact on-hand count. Store product creation requires either an existing `product_id` or shared product details, plus store-specific SKU, price, location, and threshold. SKUs are normalized to uppercase and unique within a store. New listings start at zero on hand; scoped stock adjustment and movement history are part of the next inventory implementation. The prior unscoped endpoints remain temporarily available for the existing UI and are marked deprecated.

## Reviews and sentiment

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `POST` | `/reviews/` | Customer | Submit `review` and `rating`; requires at least one recorded visit |
| `GET` | `/reviews/admin` | Admin | List reviews newest first |

Sentiment is classified server-side and stored with each review. The current classifier was trained on IMDb reviews; retail-domain accuracy has not been established.

## Chat

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/chat/me` | Customer | Own saved chat history |
| `POST` | `/chat/me` | Customer | Submit `user_message`; customer ID comes from the account |

Known customer-data questions use deterministic database-backed rules. Other messages use the Gemini fallback with retail context and recent saved conversation history.

## Analytics

| Method | Route | Access | Purpose |
| --- | --- | --- | --- |
| `GET` | `/analytics/summary` | Admin | Customer, visit, review, and sentiment totals |
| `GET` | `/analytics/details` | Admin | Seven-day visit counts, rating distribution, sentiment distribution |

Inventory is maintained through the catalog API but is not yet summarized on the analytics endpoints. Product detection history and sales metrics are unavailable because those events are not stored.

## Common status codes

| Code | Meaning |
| --- | --- |
| `200` | Success |
| `201` | Created |
| `400` | Invalid request or business rule |
| `401` | Missing/invalid credentials |
| `403` | Authenticated user lacks the required role |
| `404` | Record not found |
| `409` | Duplicate customer email |
