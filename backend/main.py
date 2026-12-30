from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import DB_BACKEND, init_db
from app.routers import auth, chat, datasets, documents, notebooks, predictions, studio, system, training

# Initialize database tables on startup
init_db()

app = FastAPI(
    title="StudyMind AI API",
    description=(
        "NotebookLM-inspired Intelligent Study Assistant and Adaptive Exam Prediction System (BCS515B). "
        "Uses Google Gemini API for online generative AI and custom ML/DL models for offline prediction. "
        "Strictly no local LLMs."
    ),
    version=settings.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve stored generated educational images
app.mount("/storage", StaticFiles(directory=str(settings.STORAGE_DIR)), name="storage")

# Register API routers
app.include_router(system.router)
app.include_router(auth.router)
app.include_router(notebooks.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(studio.router)
app.include_router(datasets.router)
app.include_router(training.router)
app.include_router(predictions.router)


@app.get("/")
def home():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database_backend": DB_BACKEND,
        "local_llm_enabled": False,
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "ok", "database_backend": DB_BACKEND}
