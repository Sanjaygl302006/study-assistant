from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    allow_external_ai: bool = False


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ConsentUpdate(BaseModel):
    allow_external_ai: bool


class ModeUpdate(BaseModel):
    mode: str = Field(..., pattern="^(auto|online|offline)$")


class NotebookCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    subject: str = Field(default="General", max_length=150)
    description: str = ""
    source_capacity: int = Field(default=1250, ge=10, le=5000)


class NotebookUpdate(BaseModel):
    title: Optional[str] = None
    subject: Optional[str] = None
    description: Optional[str] = None


class DocumentRename(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=255)
    subject: Optional[str] = None
    unit: Optional[str] = None
    chapter: Optional[str] = None
    topic: Optional[str] = None
    doc_category: Optional[str] = None
    exam_year: Optional[int] = None


class UrlIngestRequest(BaseModel):
    notebook_id: int
    url: str = Field(..., min_length=8, max_length=1000)
    subject: Optional[str] = None
    unit: Optional[str] = None
    doc_category: str = "webpage"


class ChatRequest(BaseModel):
    notebook_id: int
    message: str = Field(..., min_length=1, max_length=4000)
    document_ids: Optional[list[int]] = None
    allow_external_ai: bool = False


class SaveNoteRequest(BaseModel):
    notebook_id: int
    title: str = Field(..., min_length=1, max_length=255)
    content: str
    unit: Optional[str] = None
    note_type: str = "saved_answer"


class NoteUpdateRequest(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    unit: Optional[str] = None


class StudioGenerateRequest(BaseModel):
    notebook_id: int
    unit: Optional[str] = None
    topic: Optional[str] = None
    allow_external_ai: bool = False


class ImageGenerateRequest(BaseModel):
    notebook_id: int
    title: str = "Educational Diagram"
    prompt: str = Field(..., min_length=3, max_length=1000)
    allow_external_ai: bool = False


class QuizSubmitRequest(BaseModel):
    answers: dict[str, Any]


class DatasetGenerateRequest(BaseModel):
    notebook_id: int
    name: Optional[str] = None
    include_synthetic: bool = False
    allow_external_ai: bool = False


class DatasetRecordUpdate(BaseModel):
    subject: Optional[str] = None
    unit: Optional[str] = None
    topic: Optional[str] = None
    question: Optional[str] = None
    answer: Optional[str] = None
    marks: Optional[int] = None
    exam_year: Optional[int] = None
    frequency: Optional[int] = None
    difficulty: Optional[str] = None
    is_validated: Optional[bool] = None
    label_important: Optional[int] = None


class TrainRequest(BaseModel):
    notebook_id: int
    dataset_id: Optional[int] = None
    epochs: int = Field(default=25, ge=5, le=200)
    include_synthetic: bool = False


class PredictRequest(BaseModel):
    notebook_id: int
    top_k: int = Field(default=20, ge=5, le=100)
    target_year: Optional[int] = None
    generate_model_paper: bool = True
    allow_external_ai: bool = False


class EvaluatePredictionRequest(BaseModel):
    prediction_id: int
    actual_paper_id: int
    top_k: int = Field(default=20, ge=5, le=100)
    similarity_threshold: float = Field(default=0.35, ge=0.1, le=0.95)
