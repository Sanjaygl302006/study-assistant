# StudyMind AI — Intelligent Study Assistant & Adaptive Exam Prediction System

NotebookLM-inspired educational web application for **BCS515B Artificial Intelligence**.

- **Online Generative AI**: Google Gemini API (`google-genai` Interactions API, Google Search grounding, Gemini image generation) — **strictly no local LLMs** (no Ollama, Llama, Qwen).
- **Offline Intelligence**: TF-IDF + cosine similarity retrieval, auto dataset builder, and custom trained ML/DL models (`Logistic Regression`, `Random Forest`, `XGBoost`, `sklearn MLP`, `PyTorch ANN` with NumPy ANN fallback).
- **Database**: MySQL 8+ schema (`database/schema.sql`) with automatic persistent local SQLite fallback when MySQL is unavailable.

## Quick Start (Windows / PowerShell Safe)

> **Tip:** On Windows where PowerShell blocks `.ps1` scripts (`npm.ps1`, `Activate.ps1`), use `npm.cmd` and `python -m uvicorn` — or simply double-click `start_backend.bat` and `start_frontend.bat`.

### 1. Database (MySQL 8+ — Optional)
```bash
mysql -u root -p < database/schema.sql
```
Copy `backend/.env.example` to `backend/.env` and set your MySQL credentials and `GEMINI_API_KEY`.
If MySQL is not running locally, the backend automatically uses persistent SQLite at `storage/studymind_ai.db` when `USE_SQLITE_FALLBACK=true`.

### 2. Backend (FastAPI)
```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```
- API Docs: `http://127.0.0.1:8000/docs`
- System Status: `http://127.0.0.1:8000/api/system/status`

*(If `python` is not recognized, run `C:\Users\ASUS\AppData\Local\Python\bin\python.exe -m uvicorn main:app --reload`.)*

### 3. Frontend (React + Vite + Tailwind + React Flow + Recharts)
In a **second** terminal:
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open `http://localhost:5173`.

### 4. Standalone ML Training Scripts

#### A. Hugging Face SQuAD Question Complexity Classifier (`rajpurkar/squad`)
```powershell
python ml/train_squad_model.py --train-size 4000 --val-size 1000
```
- Trains and compares `LogisticRegression`, `RandomForest`, `sklearn MLP`, and `XGBoost`.
- Best verified result (4,000 train / 1,000 val): **XGBoost — Accuracy `0.9010`, Precision `0.9786`, Recall `0.6583`, F1 `0.7871`**.
- Outputs: `ml/models/squad/best_squad_classifier.joblib`, `ml/models/squad/metrics.json`, and `data/sample/squad_study_sample.csv`.

#### B. Kaggle Students Performance Predictor (`spscientist/students-performance-in-exams`)
```powershell
python ml/train_students_model.py
```
- Trains and evaluates `LinearRegression`, `Ridge`, `RandomForest`, and `GradientBoosting` (5-fold CV + 80/20 split).
- Best verified models (`Ridge`): `math score` MAE `11.271`, `reading score` MAE `10.833`, `writing score` MAE `10.195` (R² `0.2634`), `average_score` MAE `10.493`.
- Outputs: `ml/models/*.joblib` and `ml/models/metrics.json`.

### 5. Automated Tests
```powershell
python -m pytest backend/tests/test_studymind.py -v
```
Verified: **1 passed** (full offline pipeline: auth, multi-file upload, dedup, dataset builder, CSV/JSONL export, ML + ANN/MLP training, anti-leakage prediction, evaluation vs. actual 2025 exam paper, RAG chat, studio notes/mind maps/quizzes, and HTTP 503 offline image-gen guard).

## Project Structure
- `backend/` — FastAPI app, SQLAlchemy ORM (19 tables), services (Gemini, ingestion/OCR, dataset builder, ML/DL trainer, exam predictor & evaluator), routers, tests.
- `frontend/` — Three-column NotebookLM-style React UI (`Sources | AI Chat | AI Studio`) with dark/light mode, React Flow mind maps, and Recharts training dashboards.
- `database/schema.sql` — Complete MySQL 8+ DDL.
- `ml/` — Standalone training scripts (`train_squad_model.py`, `train_students_model.py`) and saved models/metrics.
- `data/sample/` — `bcs515b_sample_questions.csv` and `squad_study_sample.csv`.
- `notebooks/StudyMind_Colab_Training.ipynb` — Google Colab GPU PyTorch training notebook.
- `docs/ARCHITECTURE.md` & `docs/API_DOCS.md` — Architecture and endpoint reference.
- `start_backend.bat` & `start_frontend.bat` — Windows double-click launchers (bypass PowerShell `.ps1` restrictions).

## Optional Dependencies & Limitations
- **PyTorch (`torch`)**: Optional in `requirements.txt` because Python 3.14 Windows wheels may not be available in all environments. Locally, `ml_service.py` uses a real NumPy 2-layer ANN/MLP with full epoch/loss/accuracy curves. Run `notebooks/StudyMind_Colab_Training.ipynb` on Colab for GPU PyTorch training.
- **Tesseract OCR**: Install the Tesseract system binary to enable OCR on scanned PDFs and images; otherwise ingestion reports OCR unavailability gracefully.
- **PowerShell Script Execution**: If you want to run `npm` or `.venv\Scripts\Activate.ps1` directly, run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once in PowerShell.
- **Exam Predictions**: Displayed strictly as study priority indices, never guaranteed future exam questions.
