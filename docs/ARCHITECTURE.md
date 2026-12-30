# StudyMind AI — System Architecture

## Overview
StudyMind AI is a NotebookLM-inspired Intelligent Study Assistant and Adaptive Exam Prediction System (BCS515B) with strict separation between **cloud generative AI (Google Gemini API)** and **custom offline ML/DL models**. No local LLMs (Ollama, Llama, Qwen, etc.) are used anywhere.

```mermaid
flowchart LR
    UI["React + Vite + Tailwind\n(Sources | Chat | AI Studio)"] --> API["FastAPI Backend\n(JWT + Consent Gate)"]
    API --> MODE["Mode Manager\n(Auto / Online / Offline)"]
    MODE -->|Online + Consent| GEM["Google Gemini API\n(Interactions API + Search + Image)"]
    MODE -->|Offline| NLP["TF-IDF + Cosine Retrieval\n& Rule-Based Studio"]
    API --> ING["Document Processor\n(PyMuPDF, DOCX, PPTX, CSV, OCR)"]
    ING --> DB["MySQL 8+ (Primary)\nSQLite Fallback"]
    DB --> DS["Dataset Builder\n(Real vs Synthetic Separation)"]
    DS --> TR["Offline ML/DL Pipeline\n(LR, RF, XGBoost, MLP, PyTorch/NumPy ANN)"]
    TR --> PRED["Exam Predictor & Evaluator\n(Anti-Leakage, Precision@K, Recall@K, F1)"]
    PRED --> DB
```

## Key Design Decisions
1. **Security & Privacy**: `GEMINI_API_KEY` stays strictly in `backend/.env`. Users must explicitly grant consent (`allow_external_ai`) before uploaded document excerpts are sent to Gemini.
2. **Real vs. Synthetic Separation**: `dataset_records.is_synthetic` isolates Gemini-generated Q&A from real historical exam paper records.
3. **Anti-Leakage Chronological Splits**: `ml_service.py` sorts by `(exam_year, id)` before train/val/test splitting. `prediction_service.py` supports `target_year` cutoff filtering so future exam papers never leak into training or prediction.
4. **Adaptive Feedback Loop**: Uploading an actual exam paper computes `Precision@K`, `Recall@K`, `F1-score`, and `marks_weighted_coverage`, and new models are only deployed if validation metrics improve or tie.
5. **Dual DB Support**: Ships full MySQL 8+ DDL (`database/schema.sql`) and connects to MySQL via PyMySQL first, with automatic persistent SQLite fallback (`USE_SQLITE_FALLBACK=true`) for zero-friction local runs and testing.
6. **Standalone Benchmark Training (`ml/`)**: Includes reproducible CLI trainers for Hugging Face `rajpurkar/squad` (`ml/train_squad_model.py`) and Kaggle `spscientist/students-performance-in-exams` (`ml/train_students_model.py`), saving trained Joblib artifacts and JSON metrics under `ml/models/`.
7. **Windows PowerShell Compatibility**: Root `.bat` launchers (`start_backend.bat`, `start_frontend.bat`) invoke `python -m uvicorn` and `npm.cmd` to avoid Windows PowerShell `.ps1` execution-policy errors.
