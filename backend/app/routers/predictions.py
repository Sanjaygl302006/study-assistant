from __future__ import annotations

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Prediction, PredictionEvaluation, QuestionPaper, User
from ..schemas import EvaluatePredictionRequest, PredictRequest
from ..security import assert_notebook_owner, get_current_user
from ..services.prediction_service import evaluate_prediction_against_paper, generate_predictions

router = APIRouter(prefix="/api/predictions", tags=["Exam Predictions"])


@router.post("/generate")
def create_prediction(
    payload: PredictRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, payload.notebook_id, user)
    try:
        pred = generate_predictions(
            db=db,
            notebook_id=payload.notebook_id,
            top_k=payload.top_k,
            target_year=payload.target_year,
            generate_model_paper=payload.generate_model_paper,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "id": pred.id,
        "title": pred.title,
        "target_year": pred.target_year,
        "top_k": pred.top_k,
        "predicted_items": json.loads(pred.predicted_items_json),
        "model_paper": json.loads(pred.model_paper_json) if pred.model_paper_json else None,
        "analytics": json.loads(pred.analytics_json or "{}"),
        "created_at": pred.created_at.isoformat() if pred.created_at else None,
    }


@router.get("")
def list_predictions(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = (
        db.query(Prediction)
        .filter(Prediction.notebook_id == notebook_id)
        .order_by(Prediction.created_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "title": p.title,
            "target_year": p.target_year,
            "top_k": p.top_k,
            "predicted_items": json.loads(p.predicted_items_json),
            "model_paper": json.loads(p.model_paper_json) if p.model_paper_json else None,
            "analytics": json.loads(p.analytics_json or "{}"),
            "created_at": p.created_at.isoformat() if p.created_at else None,
        }
        for p in rows
    ]


@router.post("/evaluate")
def evaluate_prediction(
    payload: EvaluatePredictionRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pred = db.query(Prediction).filter(Prediction.id == payload.prediction_id).first()
    if not pred:
        raise HTTPException(status_code=404, detail="Prediction not found")
    assert_notebook_owner(db, pred.notebook_id, user)
    paper = db.query(QuestionPaper).filter(QuestionPaper.id == payload.actual_paper_id, QuestionPaper.notebook_id == pred.notebook_id).first()
    if not paper:
        raise HTTPException(status_code=404, detail="Actual question paper not found")
    try:
        ev = evaluate_prediction_against_paper(
            db=db,
            prediction=pred,
            actual_paper=paper,
            top_k=payload.top_k,
            similarity_threshold=payload.similarity_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return {
        "id": ev.id,
        "prediction_id": ev.prediction_id,
        "actual_paper_id": ev.actual_paper_id,
        "precision_at_k": ev.precision_at_k,
        "recall_at_k": ev.recall_at_k,
        "f1_score": ev.f1_score,
        "marks_weighted_coverage": ev.marks_weighted_coverage,
        "correct_matches": json.loads(ev.correct_matches_json or "[]"),
        "missed_questions": json.loads(ev.missed_questions_json or "[]"),
        "incorrect_predictions": json.loads(ev.incorrect_predictions_json or "[]"),
    }


@router.get("/evaluations")
def list_evaluations(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = (
        db.query(PredictionEvaluation)
        .filter(PredictionEvaluation.notebook_id == notebook_id)
        .order_by(PredictionEvaluation.created_at.desc())
        .all()
    )
    return [
        {
            "id": ev.id,
            "prediction_id": ev.prediction_id,
            "actual_paper_id": ev.actual_paper_id,
            "precision_at_k": ev.precision_at_k,
            "recall_at_k": ev.recall_at_k,
            "f1_score": ev.f1_score,
            "marks_weighted_coverage": ev.marks_weighted_coverage,
            "correct_matches": json.loads(ev.correct_matches_json or "[]"),
            "missed_questions": json.loads(ev.missed_questions_json or "[]"),
            "incorrect_predictions": json.loads(ev.incorrect_predictions_json or "[]"),
            "created_at": ev.created_at.isoformat() if ev.created_at else None,
        }
        for ev in rows
    ]
