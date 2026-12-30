from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import DatasetRecord, ModelVersion, TrainingJob, User
from ..schemas import TrainRequest
from ..security import assert_notebook_owner, get_current_user
from ..services.ml_service import train_models_for_notebook

router = APIRouter(prefix="/api/training", tags=["ML & DL Training"])


@router.post("/start")
def start_training(
    payload: TrainRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, payload.notebook_id, user)
    job = train_models_for_notebook(
        db=db,
        notebook_id=payload.notebook_id,
        dataset_id=payload.dataset_id,
        epochs=payload.epochs,
        include_synthetic=payload.include_synthetic,
    )
    return {
        "id": job.id,
        "status": job.status,
        "best_model_name": job.best_model_name,
        "best_f1": job.best_f1,
        "split_summary": json.loads(job.split_summary_json or "{}"),
        "metrics": json.loads(job.metrics_json or "{}"),
        "error_message": job.error_message,
    }


@router.get("/jobs")
def list_jobs(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    jobs = (
        db.query(TrainingJob)
        .filter(TrainingJob.notebook_id == notebook_id)
        .order_by(TrainingJob.started_at.desc())
        .all()
    )
    return [
        {
            "id": j.id,
            "status": j.status,
            "best_model_name": j.best_model_name,
            "best_f1": j.best_f1,
            "split_summary": json.loads(j.split_summary_json or "{}"),
            "metrics": json.loads(j.metrics_json or "{}"),
            "error_message": j.error_message,
            "started_at": j.started_at.isoformat() if j.started_at else None,
            "finished_at": j.finished_at.isoformat() if j.finished_at else None,
        }
        for j in jobs
    ]


@router.get("/models")
def list_models(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    mvs = (
        db.query(ModelVersion)
        .filter(ModelVersion.notebook_id == notebook_id)
        .order_by(ModelVersion.is_active.desc(), ModelVersion.created_at.desc())
        .all()
    )
    return [
        {
            "id": m.id,
            "model_name": m.model_name,
            "algorithm": m.algorithm,
            "version": m.version,
            "train_year_max": m.train_year_max,
            "val_accuracy": m.val_accuracy,
            "val_precision": m.val_precision,
            "val_recall": m.val_recall,
            "val_f1": m.val_f1,
            "test_accuracy": m.test_accuracy,
            "test_f1": m.test_f1,
            "is_active": m.is_active,
            "history": json.loads(m.history_json or "[]"),
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in mvs
    ]


@router.post("/models/{model_id}/activate")
def activate_model(model_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mv = db.query(ModelVersion).filter(ModelVersion.id == model_id).first()
    if not mv:
        raise HTTPException(status_code=404, detail="Model version not found")
    assert_notebook_owner(db, mv.notebook_id, user)
    db.query(ModelVersion).filter(ModelVersion.notebook_id == mv.notebook_id).update({"is_active": False})
    mv.is_active = True
    db.commit()
    return {"activated": mv.model_name, "id": mv.id}


@router.get("/retrain-check")
def check_auto_retrain(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    validated_count = (
        db.query(DatasetRecord)
        .filter(DatasetRecord.notebook_id == notebook_id, DatasetRecord.is_validated == True)  # noqa: E712
        .count()
    )
    last_job = (
        db.query(TrainingJob)
        .filter(TrainingJob.notebook_id == notebook_id, TrainingJob.status == "completed")
        .order_by(TrainingJob.finished_at.desc())
        .first()
    )
    prev_total = 0
    if last_job and last_job.split_summary_json:
        prev_total = json.loads(last_job.split_summary_json).get("total_records", 0)
    new_records = max(0, validated_count - prev_total)
    return {
        "validated_records": validated_count,
        "previous_trained_records": prev_total,
        "new_records_since_last_train": new_records,
        "threshold": settings.AUTO_RETRAIN_THRESHOLD,
        "should_retrain": new_records >= settings.AUTO_RETRAIN_THRESHOLD,
    }
