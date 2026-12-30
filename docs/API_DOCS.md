# StudyMind AI — API Documentation

Start the backend from `backend/` using `python -m uvicorn main:app --reload` (or run `start_backend.bat`).
Interactive OpenAPI/Swagger docs are served live at `http://127.0.0.1:8000/docs`.

## System & Mode
- `GET /api/system/health` — Basic health check (`local_llm_enabled: false`).
- `GET /api/system/status` — Mode, internet, Gemini key, DB backend, PyTorch & OCR availability.
- `POST /api/system/mode` — Switch between `auto`, `online`, `offline`.

## Authentication (JWT + bcrypt)
- `POST /api/auth/register` — Register user & receive Bearer token.
- `POST /api/auth/login` — Login & receive Bearer token.
- `GET /api/auth/me` — Current user profile.
- `PATCH /api/auth/consent` — Toggle `allow_external_ai` permission.

## Notebooks
- `GET /api/notebooks` — List user notebooks with document counts.
- `POST /api/notebooks` — Create notebook (default capacity: `1250` sources).
- `PATCH /api/notebooks/{notebook_id}` — Update notebook metadata.
- `DELETE /api/notebooks/{notebook_id}` — Delete notebook & cascaded resources.
- `GET /api/notebooks/{notebook_id}/dashboard` — Student performance & model summary.

## Documents & Sources
- `GET /api/documents?notebook_id=...` — List uploaded sources.
- `GET /api/documents/papers?notebook_id=...` — List extracted question papers.
- `POST /api/documents/upload` — Batch upload up to 50 files (PDF, DOCX, PPTX, TXT, CSV, XLSX, JSON, HTML, images).
- `POST /api/documents/ingest-url` — Scrape & ingest educational webpage URL.
- `GET /api/documents/{doc_id}` — Preview metadata + extracted text.
- `PATCH /api/documents/{doc_id}` — Rename/reclassify source.
- `DELETE /api/documents/{doc_id}` — Remove source and file.

## AI Chat
- `GET /api/chat/history?notebook_id=...` — Conversation history.
- `POST /api/chat/ask` — Grounded Q&A with source citations (Gemini online with consent, TF-IDF offline).

## AI Studio
- `GET /api/studio/notes`, `POST /api/studio/notes`, `PATCH /api/studio/notes/{id}`, `DELETE /api/studio/notes/{id}`
- `POST /api/studio/notes/generate?note_type=short|detailed|study_plan`
- `GET /api/studio/mindmaps`, `POST /api/studio/mindmaps/generate?map_type=mindmap|flowchart`
- `GET /api/studio/images`, `POST /api/studio/images/generate` (Gemini online only; HTTP 503 offline)
- `GET /api/studio/quizzes`, `POST /api/studio/quizzes/generate?quiz_type=mcq|descriptive|flashcards`
- `POST /api/studio/quizzes/{quiz_id}/submit` — Auto-evaluate MCQ or keyword-rubric descriptive test.
- `GET /api/studio/research`, `POST /api/studio/research` (Gemini Google Search grounding online only).

## Datasets
- `GET /api/datasets?notebook_id=...` — List datasets.
- `POST /api/datasets/generate` — Auto-generate cleaned, deduplicated dataset from sources.
- `GET /api/datasets/{dataset_id}/records?origin=all|real|synthetic` — Preview records.
- `PATCH /api/datasets/records/{record_id}` — Edit / validate record.
- `GET /api/datasets/{dataset_id}/export?fmt=csv|json|jsonl&origin=all|real|synthetic` — Download export.

## ML & DL Training
- `POST /api/training/start` — Train LR, RF, XGBoost, sklearn MLP, and PyTorch/NumPy ANN with chronological split.
- `GET /api/training/jobs?notebook_id=...` — Training job history.
- `GET /api/training/models?notebook_id=...` — Model versions, metrics, epoch history.
- `POST /api/training/models/{model_id}/activate` — Deploy/rollback active model version.
- `GET /api/training/retrain-check?notebook_id=...` — Check if new validated records exceed threshold.

## Exam Predictions & Evaluation
- `POST /api/predictions/generate` — Top 10/20/50 study priority questions, unit-wise view, model paper (supports `target_year` anti-leakage cutoff).
- `GET /api/predictions?notebook_id=...` — Permanent prediction history.
- `POST /api/predictions/evaluate` — Evaluate prediction vs uploaded actual exam paper (`Precision@K`, `Recall@K`, `F1`, `marks_weighted_coverage`).
- `GET /api/predictions/evaluations?notebook_id=...` — Evaluation history.
