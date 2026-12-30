from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from collections import Counter
from typing import Any, Optional

from sqlalchemy.orm import Session

from ..models import Dataset, DatasetRecord, Document, ExtractedQuestion, Notebook, ResearchHistory
from .document_processor import extract_questions_from_text
from .gemini_service import gemini_service
from .mode_manager import mode_manager


def _norm_key(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _record_hash(question: str, unit: str, year: Optional[int]) -> str:
    payload = f"{_norm_key(question)}|{unit.lower()}|{year or ''}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_dataset_from_notebook(
    db: Session,
    notebook: Notebook,
    user_id: int,
    name: Optional[str] = None,
    include_synthetic: bool = False,
    allow_external_ai: bool = False,
) -> Dataset:
    docs = (
        db.query(Document)
        .filter(Document.notebook_id == notebook.id, Document.is_duplicate == False)  # noqa: E712
        .all()
    )
    ext_qs = (
        db.query(ExtractedQuestion)
        .filter(ExtractedQuestion.notebook_id == notebook.id)
        .all()
    )
    research_rows = (
        db.query(ResearchHistory)
        .filter(ResearchHistory.notebook_id == notebook.id)
        .all()
    )

    raw_records: list[dict[str, Any]] = []

    # 1. Real extracted questions from uploaded question papers
    for eq in ext_qs:
        raw_records.append(
            {
                "subject": notebook.subject,
                "unit": eq.unit or "Unit 1",
                "topic": eq.topic or "Core Concept",
                "question": eq.question_text.strip(),
                "answer": "",
                "marks": eq.marks or 5,
                "exam_year": eq.exam_year,
                "difficulty": eq.difficulty or "medium",
                "source_ref": f"question_paper:{eq.paper_id}",
                "is_synthetic": False,
            }
        )

    # 2. Extract from uploaded documents (notes, syllabus, textbooks, research papers)
    for doc in docs:
        if not doc.extracted_text:
            continue
        parsed = extract_questions_from_text(
            doc.extracted_text,
            default_unit=doc.unit or "Unit 1",
            exam_year=doc.exam_year,
        )
        for p in parsed:
            raw_records.append(
                {
                    "subject": doc.subject or notebook.subject,
                    "unit": p.get("unit") or doc.unit or "Unit 1",
                    "topic": p.get("topic") or doc.topic or "Core Concept",
                    "question": p["question"].strip(),
                    "answer": p.get("answer", ""),
                    "marks": int(p.get("marks") or 5),
                    "exam_year": p.get("exam_year") or doc.exam_year,
                    "difficulty": p.get("difficulty") or "medium",
                    "source_ref": f"document:{doc.id}:{doc.display_name}",
                    "is_synthetic": False,
                }
            )

        # If a note doc had no explicit question lines, convert key sentences into study records
        if not parsed and doc.doc_category in ("notes", "syllabus", "textbook", "research_paper"):
            sentences = [
                s.strip()
                for s in re.split(r"(?<=[.!?])\s+|\n+", doc.extracted_text)
                if 45 <= len(s.strip()) <= 260
            ]
            for s in sentences[:5]:
                head = " ".join(s.split()[:5]).rstrip(",.;:")
                raw_records.append(
                    {
                        "subject": doc.subject or notebook.subject,
                        "unit": doc.unit or "Unit 1",
                        "topic": doc.topic or head.title(),
                        "question": f"Explain the concept of {head} in the context of {doc.unit or notebook.subject}.",
                        "answer": s,
                        "marks": 5,
                        "exam_year": doc.exam_year,
                        "difficulty": "medium",
                        "source_ref": f"document:{doc.id}:{doc.display_name}",
                        "is_synthetic": False,
                    }
                )

    # 3. Saved online research history
    for r in research_rows:
        raw_records.append(
            {
                "subject": notebook.subject,
                "unit": "Research",
                "topic": r.query_text[:100],
                "question": r.query_text.strip(),
                "answer": r.summary_text[:1500],
                "marks": 5,
                "exam_year": None,
                "difficulty": "medium",
                "source_ref": f"research:{r.id}",
                "is_synthetic": True,
            }
        )

    # 4. Optional synthetic generation via Gemini (only online + user consent)
    if include_synthetic and allow_external_ai and mode_manager.is_online_ai_available():
        combined_text = "\n\n".join(d.extracted_text[:2000] for d in docs if d.extracted_text)[:10000]
        if combined_text:
            try:
                synth_items = gemini_service.generate_dataset_items(combined_text, subject=notebook.subject)
                for s in synth_items:
                    q_txt = str(s.get("question", "")).strip()
                    if len(q_txt) < 10:
                        continue
                    raw_records.append(
                        {
                            "subject": notebook.subject,
                            "unit": str(s.get("unit") or "Unit 1"),
                            "topic": str(s.get("topic") or "Generated Topic"),
                            "question": q_txt,
                            "answer": str(s.get("answer") or ""),
                            "marks": int(s.get("marks") or 5),
                            "exam_year": None,
                            "difficulty": str(s.get("difficulty") or "medium").lower(),
                            "source_ref": "gemini_synthetic",
                            "is_synthetic": True,
                        }
                    )
            except Exception:
                pass

    # Clean, compute frequencies across normalized question text, and deduplicate
    freq_counter = Counter(_norm_key(r["question"]) for r in raw_records if len(r["question"]) >= 8)

    seen_hashes: set[str] = set()
    cleaned: list[dict[str, Any]] = []
    for r in raw_records:
        q = r["question"].strip()
        if len(q) < 8:
            continue
        rhash = _record_hash(q, r["unit"], r.get("exam_year"))
        if rhash in seen_hashes:
            continue
        seen_hashes.add(rhash)
        freq = freq_counter[_norm_key(q)]
        # Label important=1 if repeated (freq>=2) or high marks (>=8)
        label_imp = 1 if (freq >= 2 or int(r["marks"]) >= 8) else 0
        r["frequency"] = freq
        r["record_hash"] = rhash
        r["label_important"] = label_imp
        cleaned.append(r)

    has_real = any(not r["is_synthetic"] for r in cleaned)
    has_synth = any(r["is_synthetic"] for r in cleaned)
    origin = "mixed" if (has_real and has_synth) else ("synthetic" if has_synth else "real")

    ds = Dataset(
        notebook_id=notebook.id,
        user_id=user_id,
        name=name or f"{notebook.title} Dataset",
        description=f"Auto-generated from {len(docs)} documents, {len(ext_qs)} paper questions, {len(research_rows)} research items.",
        origin_type=origin,
        record_count=len(cleaned),
        validated_count=len(cleaned),
        version=1,
    )
    db.add(ds)
    db.flush()

    for r in cleaned:
        db.add(
            DatasetRecord(
                dataset_id=ds.id,
                notebook_id=notebook.id,
                subject=r["subject"],
                unit=r["unit"],
                topic=r["topic"],
                question=r["question"],
                answer=r["answer"],
                marks=r["marks"],
                exam_year=r["exam_year"],
                frequency=r["frequency"],
                difficulty=r["difficulty"],
                source_ref=r["source_ref"],
                is_synthetic=r["is_synthetic"],
                is_validated=True,
                record_hash=r["record_hash"],
                label_important=r["label_important"],
            )
        )

    db.commit()
    db.refresh(ds)
    return ds


def export_dataset(records: list[DatasetRecord], fmt: str = "csv") -> tuple[str, str]:
    rows = [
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
        for r in records
    ]
    fmt = fmt.lower()
    if fmt == "json":
        return json.dumps(rows, indent=2), "application/json"
    if fmt == "jsonl":
        return "\n".join(json.dumps(row) for row in rows), "application/x-ndjson"

    output = io.StringIO()
    fieldnames = list(rows[0].keys()) if rows else [
        "id", "subject", "unit", "topic", "question", "answer", "marks",
        "exam_year", "frequency", "difficulty", "source_ref", "is_synthetic",
        "is_validated", "label_important",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue(), "text/csv"
