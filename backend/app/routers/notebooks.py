from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Dataset, Document, ModelVersion, Notebook, Note, Prediction, Quiz, TestResult, User
from ..schemas import NotebookCreate, NotebookUpdate
from ..security import assert_notebook_owner, get_current_user

router = APIRouter(prefix="/api/notebooks", tags=["Notebooks"])


@router.get("")
def list_notebooks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    nbs = (
        db.query(Notebook)
        .filter(Notebook.user_id == user.id)
        .order_by(Notebook.updated_at.desc())
        .all()
    )
    out = []
    for nb in nbs:
        doc_count = db.query(Document).filter(Document.notebook_id == nb.id).count()
        out.append(
            {
                "id": nb.id,
                "title": nb.title,
                "subject": nb.subject,
                "description": nb.description,
                "source_capacity": nb.source_capacity,
                "document_count": doc_count,
                "created_at": nb.created_at.isoformat() if nb.created_at else None,
                "updated_at": nb.updated_at.isoformat() if nb.updated_at else None,
            }
        )
    return out


@router.post("")
def create_notebook(
    payload: NotebookCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = Notebook(
        user_id=user.id,
        title=payload.title.strip(),
        subject=payload.subject.strip(),
        description=payload.description,
        source_capacity=payload.source_capacity,
    )
    db.add(nb)
    db.commit()
    db.refresh(nb)
    return {
        "id": nb.id,
        "title": nb.title,
        "subject": nb.subject,
        "description": nb.description,
        "source_capacity": nb.source_capacity,
        "document_count": 0,
    }


@router.patch("/{notebook_id}")
def update_notebook(
    notebook_id: int,
    payload: NotebookUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, notebook_id, user)
    if payload.title is not None:
        nb.title = payload.title.strip()
    if payload.subject is not None:
        nb.subject = payload.subject.strip()
    if payload.description is not None:
        nb.description = payload.description
    db.commit()
    db.refresh(nb)
    return {"id": nb.id, "title": nb.title, "subject": nb.subject, "description": nb.description}


@router.delete("/{notebook_id}")
def delete_notebook(
    notebook_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, notebook_id, user)
    db.delete(nb)
    db.commit()
    return {"deleted": True, "id": notebook_id}


@router.get("/{notebook_id}/dashboard")
def notebook_dashboard(
    notebook_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, notebook_id, user)
    results = db.query(TestResult).filter(TestResult.notebook_id == nb.id, TestResult.user_id == user.id).all()
    avg_quiz = round(sum(r.percentage for r in results) / len(results), 1) if results else 0.0
    active_model = (
        db.query(ModelVersion)
        .filter(ModelVersion.notebook_id == nb.id, ModelVersion.is_active == True)  # noqa: E712
        .first()
    )
    return {
        "notebook_id": nb.id,
        "title": nb.title,
        "subject": nb.subject,
        "source_capacity": nb.source_capacity,
        "documents": db.query(Document).filter(Document.notebook_id == nb.id).count(),
        "datasets": db.query(Dataset).filter(Dataset.notebook_id == nb.id).count(),
        "notes": db.query(Note).filter(Note.notebook_id == nb.id).count(),
        "quizzes": db.query(Quiz).filter(Quiz.notebook_id == nb.id).count(),
        "test_attempts": len(results),
        "average_quiz_score": avg_quiz,
        "predictions": db.query(Prediction).filter(Prediction.notebook_id == nb.id).count(),
        "active_model": active_model.model_name if active_model else None,
    }
