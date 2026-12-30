from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Dataset, DatasetRecord, User
from ..schemas import DatasetGenerateRequest, DatasetRecordUpdate
from ..security import assert_notebook_owner, get_current_user
from ..services.dataset_service import build_dataset_from_notebook, export_dataset

router = APIRouter(prefix="/api/datasets", tags=["Datasets"])


@router.get("")
def list_datasets(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = db.query(Dataset).filter(Dataset.notebook_id == notebook_id).order_by(Dataset.created_at.desc()).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "description": d.description,
            "origin_type": d.origin_type,
            "record_count": d.record_count,
            "validated_count": d.validated_count,
            "version": d.version,
            "created_at": d.created_at.isoformat() if d.created_at else None,
        }
        for d in rows
    ]


@router.post("/generate")
def generate_dataset(
    payload: DatasetGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, payload.notebook_id, user)
    ds = build_dataset_from_notebook(
        db=db,
        notebook=nb,
        user_id=user.id,
        name=payload.name,
        include_synthetic=payload.include_synthetic,
        allow_external_ai=payload.allow_external_ai or user.allow_external_ai,
    )
    return {
        "id": ds.id,
        "name": ds.name,
        "origin_type": ds.origin_type,
        "record_count": ds.record_count,
        "validated_count": ds.validated_count,
    }


@router.get("/{dataset_id}/records")
def get_dataset_records(
    dataset_id: int,
    origin: str = "all",  # all | real | synthetic
    limit: int = 200,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.user_id == user.id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    q = db.query(DatasetRecord).filter(DatasetRecord.dataset_id == dataset_id)
    if origin == "real":
        q = q.filter(DatasetRecord.is_synthetic == False)  # noqa: E712
    elif origin == "synthetic":
        q = q.filter(DatasetRecord.is_synthetic == True)  # noqa: E712
    rows = q.order_by(DatasetRecord.id.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "subject": r.subject,
            "unit": r.unit,
            "topic": r.topic,
            "question": r.question,
            "answer": r.answer,
            "marks": r.marks,
            "exam_year": r.exam_year,
            "frequency": r.frequency,
            "difficulty": r.difficulty,
            "source_ref": r.source_ref,
            "is_synthetic": r.is_synthetic,
            "is_validated": r.is_validated,
            "label_important": r.label_important,
        }
        for r in rows
    ]


@router.patch("/records/{record_id}")
def update_record(
    record_id: int,
    payload: DatasetRecordUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(DatasetRecord).filter(DatasetRecord.id == record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="Record not found")
    assert_notebook_owner(db, rec.notebook_id, user)
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(rec, field, val)
    db.commit()
    ds = db.query(Dataset).filter(Dataset.id == rec.dataset_id).first()
    if ds:
        ds.validated_count = (
            db.query(DatasetRecord)
            .filter(DatasetRecord.dataset_id == ds.id, DatasetRecord.is_validated == True)  # noqa: E712
            .count()
        )
        db.commit()
    return {"updated": True, "id": rec.id}


@router.get("/{dataset_id}/export")
def export_dataset_file(
    dataset_id: int,
    fmt: str = "csv",
    origin: str = "all",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ds = db.query(Dataset).filter(Dataset.id == dataset_id, Dataset.user_id == user.id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset not found")
    q = db.query(DatasetRecord).filter(DatasetRecord.dataset_id == dataset_id)
    if origin == "real":
        q = q.filter(DatasetRecord.is_synthetic == False)  # noqa: E712
    elif origin == "synthetic":
        q = q.filter(DatasetRecord.is_synthetic == True)  # noqa: E712
    content, media_type = export_dataset(q.all(), fmt=fmt)
    ext = fmt.lower() if fmt.lower() in ("csv", "json", "jsonl") else "csv"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="dataset_{dataset_id}.{ext}"'},
    )
