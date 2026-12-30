from __future__ import annotations

import json
from collections import Counter, defaultdict
from typing import Any, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from ..models import DatasetRecord, ExtractedQuestion, ModelVersion, Prediction, PredictionEvaluation, QuestionPaper
from .ml_service import score_records_with_model


def generate_predictions(
    db: Session,
    notebook_id: int,
    top_k: int = 20,
    target_year: Optional[int] = None,
    generate_model_paper: bool = True,
) -> Prediction:
    q = db.query(DatasetRecord).filter(
        DatasetRecord.notebook_id == notebook_id,
        DatasetRecord.is_validated == True,  # noqa: E712
    )
    if target_year:
        # Strict anti-leakage: only use historical records strictly before target_year
        q = q.filter((DatasetRecord.exam_year == None) | (DatasetRecord.exam_year < target_year))  # noqa: E711
    records = q.all()

    if not records:
        raise ValueError("No validated dataset records found. Upload documents and generate a dataset first.")

    active_model = (
        db.query(ModelVersion)
        .filter(ModelVersion.notebook_id == notebook_id, ModelVersion.is_active == True)  # noqa: E712
        .first()
    )
    ml_scores = score_records_with_model(active_model, records)

    # NLP similarity clustering via TF-IDF + cosine similarity
    texts = [r.question for r in records]
    vec = TfidfVectorizer(stop_words="english", max_features=300)
    tfidf = vec.fit_transform(texts)
    sim_matrix = cosine_similarity(tfidf)

    sim_counts = []
    for i in range(len(records)):
        neighbors = int(np.sum(sim_matrix[i] >= 0.35)) - 1
        sim_counts.append(max(0, neighbors))

    unit_freq = Counter(r.unit or "Unit 1" for r in records)
    unit_marks = defaultdict(int)
    for r in records:
        unit_marks[r.unit or "Unit 1"] += int(r.marks or 5)

    scored_items: list[dict[str, Any]] = []
    seen_q: set[str] = set()
    for i, r in enumerate(records):
        norm = " ".join(r.question.lower().split())
        if norm in seen_q:
            continue
        seen_q.add(norm)
        freq = max(int(r.frequency or 1), 1)
        sim_c = sim_counts[i]
        ml_p = ml_scores[i]
        marks_w = min(int(r.marks or 5) / 10.0, 1.0)
        # Priority score (NOT a guaranteed probability)
        priority = round(
            min(100.0, (0.40 * ml_p + 0.30 * min(freq / 4.0, 1.0) + 0.15 * min(sim_c / 3.0, 1.0) + 0.15 * marks_w) * 100.0),
            1,
        )
        reasons = []
        if freq >= 2:
            reasons.append(f"Repeated {freq} times in historical records")
        if sim_c >= 1:
            reasons.append(f"Semantically similar to {sim_c} other question(s)")
        if (r.marks or 5) >= 8:
            reasons.append(f"High-weightage ({r.marks} marks)")
        if active_model:
            reasons.append(f"Scored by {active_model.model_name} (priority index)")
        if not reasons:
            reasons.append("Core syllabus coverage item")

        scored_items.append(
            {
                "record_id": r.id,
                "question": r.question,
                "answer": r.answer or "",
                "unit": r.unit or "Unit 1",
                "topic": r.topic or "Core Concept",
                "expected_marks": int(r.marks or 5),
                "historical_occurrences": freq,
                "similar_questions_count": sim_c,
                "difficulty": r.difficulty or "medium",
                "study_priority_score": priority,
                "ml_score": round(ml_p, 4),
                "reasons": reasons,
                "disclaimer": "Study priority score (not a guarantee of future exam questions).",
            }
        )

    scored_items.sort(key=lambda x: x["study_priority_score"], reverse=True)
    top_items = scored_items[:top_k]

    unit_wise: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in scored_items:
        if len(unit_wise[item["unit"]]) < 5:
            unit_wise[item["unit"]].append(item)

    model_paper = None
    if generate_model_paper:
        part_a = [x for x in top_items if x["expected_marks"] <= 5][:10]
        part_b = [x for x in top_items if x["expected_marks"] > 5][:6]
        if len(part_b) < 4:
            part_b = top_items[:5]
        model_paper = {
            "title": f"Model Question Paper ({target_year or 'Upcoming Exam'})",
            "total_marks": sum(x["expected_marks"] for x in part_a[:6]) + sum(x["expected_marks"] for x in part_b[:5]),
            "instructions": "Based on historical patterns and ML/DL study priority scoring. For practice only.",
            "sections": [
                {"name": "Section A - Short Answer", "questions": part_a[:6]},
                {"name": "Section B - Long / Analytical Answer", "questions": part_b[:5]},
            ],
        }

    analytics = {
        "total_records_analyzed": len(records),
        "unit_distribution": dict(unit_freq),
        "unit_marks_distribution": dict(unit_marks),
        "unit_wise_top": dict(unit_wise),
        "model_used": active_model.model_name if active_model else "heuristic_nlp_baseline",
        "anti_leakage_year_cutoff": target_year,
    }

    pred = Prediction(
        notebook_id=notebook_id,
        model_version_id=active_model.id if active_model else None,
        target_year=target_year,
        top_k=top_k,
        title=f"Top {top_k} Exam Study Priorities" + (f" (Target {target_year})" if target_year else ""),
        predicted_items_json=json.dumps(top_items),
        model_paper_json=json.dumps(model_paper) if model_paper else None,
        analytics_json=json.dumps(analytics),
    )
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return pred


def evaluate_prediction_against_paper(
    db: Session,
    prediction: Prediction,
    actual_paper: QuestionPaper,
    top_k: int = 20,
    similarity_threshold: float = 0.35,
) -> PredictionEvaluation:
    pred_items = json.loads(prediction.predicted_items_json)[:top_k]
    actual_qs = db.query(ExtractedQuestion).filter(ExtractedQuestion.paper_id == actual_paper.id).all()
    if not actual_qs:
        raise ValueError("Actual question paper has no extracted questions.")

    pred_texts = [p["question"] for p in pred_items]
    actual_texts = [a.question_text for a in actual_qs]

    vec = TfidfVectorizer(stop_words="english")
    matrix = vec.fit_transform(pred_texts + actual_texts)
    sim = cosine_similarity(matrix[: len(pred_texts)], matrix[len(pred_texts) :])

    matched_actual: set[int] = set()
    correct_matches: list[dict[str, Any]] = []
    incorrect_preds: list[dict[str, Any]] = []
    covered_marks = 0
    total_actual_marks = sum(int(a.marks or 5) for a in actual_qs) or 1

    for i, p in enumerate(pred_items):
        best_j = int(np.argmax(sim[i]))
        best_score = float(sim[i, best_j])
        if best_score >= similarity_threshold:
            matched_actual.add(best_j)
            covered_marks += int(actual_qs[best_j].marks or 5) if best_j not in [m["actual_idx"] for m in correct_matches] else 0
            correct_matches.append(
                {
                    "predicted": p["question"],
                    "actual": actual_qs[best_j].question_text,
                    "actual_idx": best_j,
                    "similarity": round(best_score, 3),
                    "marks": int(actual_qs[best_j].marks or 5),
                }
            )
        else:
            incorrect_preds.append(
                {
                    "predicted": p["question"],
                    "best_similarity": round(best_score, 3),
                }
            )

    missed = [
        {"question": actual_qs[j].question_text, "marks": int(actual_qs[j].marks or 5), "unit": actual_qs[j].unit}
        for j in range(len(actual_qs))
        if j not in matched_actual
    ]

    precision_k = len(correct_matches) / max(len(pred_items), 1)
    recall_k = len(matched_actual) / max(len(actual_qs), 1)
    f1 = (2 * precision_k * recall_k / (precision_k + recall_k)) if (precision_k + recall_k) > 0 else 0.0
    marks_cov = min(1.0, covered_marks / total_actual_marks)

    ev = PredictionEvaluation(
        prediction_id=prediction.id,
        actual_paper_id=actual_paper.id,
        notebook_id=prediction.notebook_id,
        precision_at_k=round(precision_k, 4),
        recall_at_k=round(recall_k, 4),
        f1_score=round(f1, 4),
        marks_weighted_coverage=round(marks_cov, 4),
        correct_matches_json=json.dumps(correct_matches),
        missed_questions_json=json.dumps(missed),
        incorrect_predictions_json=json.dumps(incorrect_preds),
    )
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return ev
