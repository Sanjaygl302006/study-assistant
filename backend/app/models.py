from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False, default="student")
    allow_external_ai = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    notebooks = relationship("Notebook", back_populates="owner", cascade="all, delete-orphan")


class Notebook(Base):
    __tablename__ = "notebooks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    subject = Column(String(150), nullable=False, default="General")
    description = Column(Text, default="")
    source_capacity = Column(Integer, nullable=False, default=1250)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = relationship("User", back_populates="notebooks")
    documents = relationship("Document", back_populates="notebook", cascade="all, delete-orphan")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    display_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)
    file_path = Column(String(500))
    source_url = Column(String(1000))
    file_size = Column(Integer, nullable=False, default=0)
    content_hash = Column(String(64), nullable=False, index=True)
    subject = Column(String(150))
    unit = Column(String(100))
    chapter = Column(String(150))
    topic = Column(String(200))
    doc_category = Column(String(50), nullable=False, default="notes")
    exam_year = Column(Integer, nullable=True)
    ocr_used = Column(Boolean, nullable=False, default=False)
    is_duplicate = Column(Boolean, nullable=False, default=False)
    status = Column(String(50), nullable=False, default="ready")
    error_message = Column(Text)
    extracted_text = Column(Text)
    chunk_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    notebook = relationship("Notebook", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False)
    content = Column(Text, nullable=False)
    subject = Column(String(150))
    unit = Column(String(100))
    topic = Column(String(200))
    token_estimate = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    document = relationship("Document", back_populates="chunks")


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    origin_type = Column(String(50), nullable=False, default="real")  # real | synthetic | mixed
    record_count = Column(Integer, nullable=False, default=0)
    validated_count = Column(Integer, nullable=False, default=0)
    version = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    records = relationship("DatasetRecord", back_populates="dataset", cascade="all, delete-orphan")


class DatasetRecord(Base):
    __tablename__ = "dataset_records"

    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(150))
    unit = Column(String(100))
    topic = Column(String(200))
    question = Column(Text, nullable=False)
    answer = Column(Text)
    marks = Column(Integer, nullable=False, default=5)
    exam_year = Column(Integer, nullable=True)
    frequency = Column(Integer, nullable=False, default=1)
    difficulty = Column(String(30), nullable=False, default="medium")
    source_ref = Column(String(300))
    is_synthetic = Column(Boolean, nullable=False, default=False)
    is_validated = Column(Boolean, nullable=False, default=True)
    record_hash = Column(String(64), index=True)
    label_important = Column(Integer, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="records")


class QuestionPaper(Base):
    __tablename__ = "question_papers"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    subject = Column(String(150))
    exam_year = Column(Integer, nullable=False)
    total_marks = Column(Integer, nullable=False, default=100)
    is_actual_target = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    questions = relationship("ExtractedQuestion", back_populates="paper", cascade="all, delete-orphan")


class ExtractedQuestion(Base):
    __tablename__ = "extracted_questions"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("question_papers.id", ondelete="CASCADE"), nullable=False, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    marks = Column(Integer, nullable=False, default=5)
    unit = Column(String(100))
    topic = Column(String(200))
    difficulty = Column(String(30), nullable=False, default="medium")
    exam_year = Column(Integer, nullable=True)
    question_hash = Column(String(64), index=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    paper = relationship("QuestionPaper", back_populates="questions")


class GeneratedAnswer(Base):
    __tablename__ = "generated_answers"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False, default="assistant")
    query_text = Column(Text)
    answer_text = Column(Text, nullable=False)
    citations_json = Column(Text, default="[]")
    mode_used = Column(String(30), nullable=False, default="offline")
    model_used = Column(String(100))
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    unit = Column(String(100))
    note_type = Column(String(50), nullable=False, default="short")
    content = Column(Text, nullable=False)
    mode_used = Column(String(30), nullable=False, default="offline")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class ImageAsset(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    prompt = Column(Text)
    file_path = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=False, default="image/png")
    mode_used = Column(String(30), nullable=False, default="online")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class MindMap(Base):
    __tablename__ = "mind_maps"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    map_type = Column(String(50), nullable=False, default="mindmap")
    graph_json = Column(Text, nullable=False)
    mode_used = Column(String(30), nullable=False, default="offline")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    quiz_type = Column(String(50), nullable=False, default="mcq")
    questions_json = Column(Text, nullable=False)
    mode_used = Column(String(30), nullable=False, default="offline")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, nullable=False, default=0)
    max_score = Column(Float, nullable=False, default=0)
    percentage = Column(Float, nullable=False, default=0)
    answers_json = Column(Text)
    feedback_json = Column(Text)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    model_name = Column(String(100), nullable=False)
    algorithm = Column(String(100), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    artifact_path = Column(String(500), nullable=False)
    train_year_max = Column(Integer, nullable=True)
    val_accuracy = Column(Float, nullable=False, default=0)
    val_precision = Column(Float, nullable=False, default=0)
    val_recall = Column(Float, nullable=False, default=0)
    val_f1 = Column(Float, nullable=False, default=0)
    test_accuracy = Column(Float, nullable=False, default=0)
    test_f1 = Column(Float, nullable=False, default=0)
    is_active = Column(Boolean, nullable=False, default=False)
    history_json = Column(Text)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class TrainingJob(Base):
    __tablename__ = "training_jobs"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), nullable=False, default="completed")
    best_model_name = Column(String(100))
    best_f1 = Column(Float, nullable=False, default=0)
    split_summary_json = Column(Text)
    metrics_json = Column(Text)
    error_message = Column(Text)
    started_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version_id = Column(Integer, ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True)
    target_year = Column(Integer, nullable=True)
    top_k = Column(Integer, nullable=False, default=20)
    title = Column(String(255), nullable=False)
    predicted_items_json = Column(Text, nullable=False)
    model_paper_json = Column(Text)
    analytics_json = Column(Text)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class PredictionEvaluation(Base):
    __tablename__ = "prediction_evaluations"

    id = Column(Integer, primary_key=True, index=True)
    prediction_id = Column(Integer, ForeignKey("predictions.id", ondelete="CASCADE"), nullable=False, index=True)
    actual_paper_id = Column(Integer, ForeignKey("question_papers.id", ondelete="CASCADE"), nullable=False)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    precision_at_k = Column(Float, nullable=False, default=0)
    recall_at_k = Column(Float, nullable=False, default=0)
    f1_score = Column(Float, nullable=False, default=0)
    marks_weighted_coverage = Column(Float, nullable=False, default=0)
    correct_matches_json = Column(Text)
    missed_questions_json = Column(Text)
    incorrect_predictions_json = Column(Text)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)


class ResearchHistory(Base):
    __tablename__ = "research_history"

    id = Column(Integer, primary_key=True, index=True)
    notebook_id = Column(Integer, ForeignKey("notebooks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    query_text = Column(Text, nullable=False)
    summary_text = Column(Text, nullable=False)
    sources_json = Column(Text, default="[]")
    mode_used = Column(String(30), nullable=False, default="online")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
