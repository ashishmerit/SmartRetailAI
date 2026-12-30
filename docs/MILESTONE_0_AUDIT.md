# Milestone 0 Baseline Audit

This audit records the stabilization work and verification completed so far in the current checkout. The API checks cover connected contracts with external inference stubbed; they do not establish end-to-end model accuracy or complete browser workflow behavior.

## Face dataset and model artifacts

- Active face dataset: `ml/saved_models/embeddings.npy` with shape `(3029, 512)` and dtype `float64`.
- Active labels: `ml/saved_models/labels.npy` with shape `(3029,)`, containing 68 distinct labels.
- The central model loader reads the SVM and label encoder from `ml/saved_models/`.
- The copies in `backend/app/models/` are not used by that loader.
- The dataset files are dated October 12, 2026. The SVM and label encoder files are dated August 9, 2026.
- Read-only artifact inspection found 65 labels in the saved encoder/SVM versus 68 distinct labels in the current dataset; three dataset labels are absent from the saved encoder. The SVM still expects 512-dimensional input. This confirms the classifier is stale relative to the dataset.
- The initial inspection interpreter had scikit-learn 1.5.1, while the artifacts report scikit-learn 1.9.0. The project `backend/venv` currently has scikit-learn 1.9.0. No prediction or retraining was performed, so inference compatibility and accuracy remain unverified.
- No embeddings, labels, trained models, customer database, or face images were changed during Milestone 0.

## API and role boundaries

- Public endpoints: `GET /`, `GET /health`, `POST /auth/login`, and `POST /auth/token`.
- Admin-only routes include customer directory/create, customer account registration, enrollment/retraining, face prediction, visit recording/history, admin reviews, and analytics.
- Customer-only routes include own profile/activity, own reviews, and own chat history/messages.
- Product prediction requires an authenticated account because both the admin and customer dashboards use it.
- Uploaded prediction/visit images are now written to uniquely named temporary files and removed after inference. Image content types are checked by the endpoints.
- Visit routes are registered once, and visit responses include the persisted visit ID when one exists.
- The temporary `/auth/admin-test` diagnostic route was removed; `/health` remains the public service check.

## Verification status

- Frontend ESLint: passed after catalog UI changes.
- Frontend production build: passed when run outside the restricted process sandbox. The normal sandboxed invocation cannot load Tailwind's native Windows module (`spawn EPERM`). Route-level code splitting keeps the largest JavaScript chunk at 354 kB, below Vite's 500 kB warning threshold.
- Backend API checks in `backend/tests/test_api_access.py`: passed (`7 passed`) using `backend/venv` and a temporary SQLite database. They cover anonymous/customer/admin access, customer account registration/login, own profile and visit history, review creation and persisted sentiment field, database-backed chat and saved conversation context, visit response contracts, mocked vision response contracts, catalog search/categories/role boundaries, stock movement history, and duplicate-customer handling.
- Face/product inference, visit face matching, and review sentiment prediction are stubbed at their model boundary in API tests. Gemini fallback is stubbed; its prompt is checked for prior conversation context. No image inference, sentiment model inference, face enrollment/retraining, or Gemini network request was performed.
- A local Uvicorn startup check returned HTTP 200 from `/health` (`status: healthy`) and the server was shut down after the check.
- Pytest reported one Starlette deprecation warning about its `httpx` test-client integration; all checks passed.
- Backend source and test Python syntax compilation: passed with `python -m compileall -q backend/app backend/tests`.
- No network call to Gemini was made. `backend/tests/gemini_smoke.py` is a manual check and is not auto-collected by pytest.

## Local startup and checks

See the root `README.md` for backend/frontend startup commands. Run backend API tests from `backend/` with `python -m pytest`, and build/lint the frontend from `frontend/` with `npm run build` and `npm run lint`.

## Known product limitations retained

- Enrollment appends the embedding; an administrator must separately retrain the classifier.
- The saved face classifier does not include three of the dataset's 68 identities. Do not retrain/replace it until the runtime dependency version and a backup/recovery procedure are in place.
- Product predictions are not persisted and do not update stock. Catalog management and guest product lookup are implemented as separate workflows.
- Retail review sentiment quality has not been validated against retail review data.
- Face recognition remains an optional staff workflow, not a requirement for customer use.
- M0 still needs a deliberate run-through with real, known-good sample images and a browser check of the principal admin and customer paths before calling all current workflows end-to-end verified.
