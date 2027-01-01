# SmartRetailAI

SmartRetailAI is a retail customer-intelligence application with an admin workspace and a customer workspace. It combines customer records, camera-based recognition, visit history, product detection, review sentiment, analytics, and a retail chatbot.

The product direction is a useful store companion: shoppers can find products and staff can maintain accurate availability. The app now includes a public shopper catalog and staff catalog/inventory workspace with auditable manual stock operations. See [the development plan](DEVELOPMENT_PLAN.md) for the staged roadmap.

## Current capabilities

### Store staff

- Customer directory and customer enrollment.
- Face identification using DeepFace FaceNet512 embeddings and an SVM classifier.
- Separate visit recording and visit history.
- YOLO product detection from an uploaded or captured image.
- Review and sentiment overview.
- Customer, visit, review, and sentiment analytics.
- Catalog and inventory workspace for product details, availability, stock movements, and low-stock items.

Enrollment appends a new embedding and label to the face dataset. Model retraining and runtime reload are a separate admin operation at `POST /enrollment/retrain`; enrollment alone does not make the new identity available to the current classifier.

### Customers

- Sign in to view their own profile, visits, and reviews.
- Submit a review after a recorded visit.
- Use product detection and the retail chatbot.
- Chat messages are stored and recent conversation history is supplied to the assistant.

## AI components

| Capability | Implementation |
| --- | --- |
| Face identification | DeepFace FaceNet512 embeddings + scikit-learn SVM |
| Product detection | Ultralytics YOLO model |
| Review sentiment | TF-IDF + Logistic Regression |
| Shopping assistant | Rule-based customer queries + Google Gemini 2.5 Flash fallback |

The sentiment model was trained on IMDb reviews; its suitability for retail feedback should be evaluated before treating sentiment results as reliable business evidence.

## Project layout

```text
backend/app/       FastAPI routes, services, models, and ML inference
frontend/src/      React application, role-based pages, and camera UI
ml/notebooks/      Model experiments and training notebooks
ml/saved_models/   Face, product, and sentiment model artifacts
docs/              Architecture, API reference, and audit notes
DEVELOPMENT_PLAN.md
```

The backend loads active model artifacts from `ml/saved_models/`. The similarly named legacy copies under `backend/app/models/` are not the paths used by the central model loader.

## Run locally

### Backend

From a PowerShell terminal:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Set `DATABASE_URL`, `GEMINI_API_KEY`, and `SECRET_KEY` in `backend/.env`, then start the API from the `backend` directory:

```powershell
python -m uvicorn app.main:app --reload
```

Database schema changes are managed with Alembic from the `backend` directory. A new empty database is initialized with `python -m alembic upgrade head`. For an existing database created by the older application startup, compare its schema with the baseline revision; after confirming a match, record the baseline with `python -m alembic stamp 38c1d68dc0b7` and apply later revisions with `python -m alembic upgrade head`. The current multi-store schema is revision `a17f3c92b640`. Create future revisions with `python -m alembic revision --autogenerate -m "describe the schema change"`, review the generated migration, then apply it with `python -m alembic upgrade head`. The application no longer creates tables automatically at startup.

The API is available at `http://127.0.0.1:8000`; interactive API documentation is at `http://127.0.0.1:8000/docs`.

### Frontend

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`. The frontend API client targets `http://127.0.0.1:8000`; the backend CORS configuration allows the Vite localhost origin.

The public shopper catalog is available at `/shop` and at the site root. It does not require an account. Admins manage the catalog at `/admin/catalog` after signing in.

Create an admin account with `python create_admin.py` from the `backend` directory. Customer records and customer login accounts are currently created through the admin enrollment flow.

## Verification

Install the backend development dependencies and run the API access/route checks from `backend`:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

The checks use an isolated temporary SQLite database. Catalog inventory checks use the API/database; expensive vision and sentiment calls are stubbed, and Gemini is not contacted. Model artifacts are loaded when the application starts, so the complete backend dependencies and saved model files must be available.

Build the frontend with:

```powershell
npm run build
```

## Current limitations

- Catalog and inventory workflows use manual updates. There is no point-of-sale integration or inventory analytics dashboard yet.
- Product availability depends on staff keeping stock counts current.
- Product detection results are returned to the caller but are not stored.
- Face enrollment does not automatically retrain the classifier. The dataset has 3,029 512-dimensional embeddings across 68 labels, while the saved encoder/classifier contains 65 labels. Three dataset identities are missing from the saved classifier; do not retrain/replace it until dependency compatibility and a backup/recovery procedure are in place.
- Face recognition is a staff-facing demonstration and should not be required for ordinary customer use.
- The active chatbot experience is customer-scoped. The former admin chat screen is not part of the current application.
- Product detection, face recognition, and analytics have not been validated as one complete in-store workflow in this checkout.

Do not reset the database or overwrite the face dataset/model artifacts as a routine setup step.
