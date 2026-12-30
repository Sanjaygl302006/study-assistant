from __future__ import annotations

import hashlib
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Document, DocumentChunk, ExtractedQuestion, QuestionPaper, User
from ..schemas import DocumentRename, UrlIngestRequest
from ..security import assert_notebook_owner, get_current_user, validate_upload_file
from ..services.document_processor import (
    chunk_text,
    classify_document,
    compute_sha256,
    extract_questions_from_text,
    extract_text_from_file,
    fetch_url_content,
)

router = APIRouter(prefix="/api/documents", tags=["Documents & Sources"])


def _doc_to_dict(d: Document, include_text: bool = False) -> dict:
    out = {
        "id": d.id,
        "notebook_id": d.notebook_id,
        "filename": d.filename,
        "display_name": d.display_name,
        "file_type": d.file_type,
        "source_url": d.source_url,
        "file_size": d.file_size,
        "subject": d.subject,
        "unit": d.unit,
        "chapter": d.chapter,
        "topic": d.topic,
        "doc_category": d.doc_category,
        "exam_year": d.exam_year,
        "ocr_used": d.ocr_used,
        "is_duplicate": d.is_duplicate,
        "status": d.status,
        "error_message": d.error_message,
        "chunk_count": d.chunk_count,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }
    if include_text:
        out["extracted_text"] = (d.extracted_text or "")[:30000]
    return out


def _save_question_paper_if_applicable(
    db: Session,
    doc: Document,
    text: str,
    is_actual_target: bool = False,
) -> Optional[QuestionPaper]:
    if doc.doc_category != "question_paper" and not is_actual_target:
        return None
    qs = extract_questions_from_text(text, default_unit=doc.unit or "Unit 1", exam_year=doc.exam_year)
    if not qs:
        return None
    paper = QuestionPaper(
        notebook_id=doc.notebook_id,
        document_id=doc.id,
        title=doc.display_name,
        subject=doc.subject,
        exam_year=doc.exam_year or 2025,
        total_marks=sum(int(q.get("marks") or 5) for q in qs),
        is_actual_target=is_actual_target,
    )
    db.add(paper)
    db.flush()
    for q in qs:
        qh = hashlib.sha256(q["question"].lower().encode("utf-8")).hexdigest()
        db.add(
            ExtractedQuestion(
                paper_id=paper.id,
                notebook_id=doc.notebook_id,
                question_text=q["question"],
                marks=int(q.get("marks") or 5),
                unit=q.get("unit") or doc.unit or "Unit 1",
                topic=q.get("topic") or "Core Concept",
                difficulty=q.get("difficulty") or "medium",
                exam_year=q.get("exam_year") or paper.exam_year,
                question_hash=qh,
            )
        )
    return paper


@router.get("")
def list_documents(
    notebook_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, notebook_id, user)
    docs = (
        db.query(Document)
        .filter(Document.notebook_id == notebook_id)
        .order_by(Document.created_at.desc())
        .all()
    )
    return [_doc_to_dict(d) for d in docs]


@router.get("/papers")
def list_question_papers(
    notebook_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, notebook_id, user)
    papers = (
        db.query(QuestionPaper)
        .filter(QuestionPaper.notebook_id == notebook_id)
        .order_by(QuestionPaper.exam_year.desc(), QuestionPaper.id.desc())
        .all()
    )
    out = []
    for p in papers:
        qc = db.query(ExtractedQuestion).filter(ExtractedQuestion.paper_id == p.id).count()
        out.append(
            {
                "id": p.id,
                "title": p.title,
                "subject": p.subject,
                "exam_year": p.exam_year,
                "total_marks": p.total_marks,
                "is_actual_target": p.is_actual_target,
                "question_count": qc,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
        )
    return out


@router.post("/upload")
async def upload_documents(
    notebook_id: int = Form(...),
    doc_category: Optional[str] = Form(default=None),
    unit: Optional[str] = Form(default=None),
    exam_year: Optional[int] = Form(default=None),
    is_actual_exam_paper: bool = Form(default=False),
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, notebook_id, user)
    if len(files) > settings.MAX_BATCH_FILES:
        raise HTTPException(
            status_code=400,
            detail=f"Batch exceeds max {settings.MAX_BATCH_FILES} files per upload.",
        )

    current_count = db.query(Document).filter(Document.notebook_id == nb.id).count()
    if current_count + len(files) > nb.source_capacity:
        raise HTTPException(
            status_code=400,
            detail=f"Notebook capacity ({nb.source_capacity} sources) would be exceeded.",
        )

    results = []
    for f in files:
        safe_name = Path(f.filename or "upload.txt").name
        data = await f.read()
        ext = validate_upload_file(safe_name, len(data))
        content_hash = compute_sha256(data)

        dup = (
            db.query(Document)
            .filter(Document.notebook_id == nb.id, Document.content_hash == content_hash)
            .first()
        )
        if dup:
            results.append(
                {
                    "filename": safe_name,
                    "status": "duplicate",
                    "duplicate_of_id": dup.id,
                    "message": f"Duplicate of '{dup.display_name}'",
                }
            )
            continue

        stored_name = f"{uuid.uuid4().hex}_{safe_name}"
        file_path = settings.UPLOAD_DIR / stored_name
        file_path.write_bytes(data)

        try:
            text, ocr_used = extract_text_from_file(safe_name, data)
            meta = classify_document(safe_name, text, default_subject=nb.subject)
            final_cat = "question_paper" if is_actual_exam_paper else (doc_category or meta["doc_category"])
            final_unit = unit or meta["unit"]
            final_year = exam_year or meta["exam_year"]

            chunks = chunk_text(text)
            doc = Document(
                notebook_id=nb.id,
                user_id=user.id,
                filename=safe_name,
                display_name=safe_name,
                file_type=ext.lstrip("."),
                file_path=str(file_path),
                file_size=len(data),
                content_hash=content_hash,
                subject=meta["subject"],
                unit=final_unit,
                chapter=meta["chapter"],
                topic=meta["topic"],
                doc_category=final_cat,
                exam_year=final_year,
                ocr_used=ocr_used,
                is_duplicate=False,
                status="ready",
                extracted_text=text,
                chunk_count=len(chunks),
            )
            db.add(doc)
            db.flush()

            for idx, ch in enumerate(chunks):
                db.add(
                    DocumentChunk(
                        document_id=doc.id,
                        notebook_id=nb.id,
                        chunk_index=idx,
                        content=ch,
                        subject=doc.subject,
                        unit=doc.unit,
                        topic=doc.topic,
                        token_estimate=max(1, len(ch.split())),
                    )
                )

            paper = _save_question_paper_if_applicable(db, doc, text, is_actual_target=is_actual_exam_paper)
            db.commit()
            db.refresh(doc)
            entry = _doc_to_dict(doc)
            if paper:
                entry["question_paper_id"] = paper.id
            results.append(entry)
        except Exception as exc:
            db.rollback()
            results.append({"filename": safe_name, "status": "error", "error": str(exc)})

    return {"uploaded": len(results), "results": results}


@router.post("/ingest-url")
def ingest_url(
    payload: UrlIngestRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, payload.notebook_id, user)
    try:
        title, text = fetch_url_content(payload.url)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {exc}")

    raw_bytes = text.encode("utf-8")
    chash = compute_sha256(raw_bytes)
    meta = classify_document(title, text, default_subject=nb.subject)
    chunks = chunk_text(text)

    doc = Document(
        notebook_id=nb.id,
        user_id=user.id,
        filename=title,
        display_name=title,
        file_type="url",
        source_url=payload.url,
        file_size=len(raw_bytes),
        content_hash=chash,
        subject=payload.subject or meta["subject"],
        unit=payload.unit or meta["unit"],
        chapter=meta["chapter"],
        topic=meta["topic"],
        doc_category=payload.doc_category,
        exam_year=meta["exam_year"],
        status="ready",
        extracted_text=text,
        chunk_count=len(chunks),
    )
    db.add(doc)
    db.flush()
    for idx, ch in enumerate(chunks):
        db.add(
            DocumentChunk(
                document_id=doc.id,
                notebook_id=nb.id,
                chunk_index=idx,
                content=ch,
                subject=doc.subject,
                unit=doc.unit,
                topic=doc.topic,
                token_estimate=max(1, len(ch.split())),
            )
        )
    db.commit()
    db.refresh(doc)
    return _doc_to_dict(doc)


@router.get("/{doc_id}")
def get_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return _doc_to_dict(doc, include_text=True)


@router.patch("/{doc_id}")
def rename_document(
    doc_id: int,
    payload: DocumentRename,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.display_name = payload.display_name.strip()
    if payload.subject is not None:
        doc.subject = payload.subject
    if payload.unit is not None:
        doc.unit = payload.unit
    if payload.chapter is not None:
        doc.chapter = payload.chapter
    if payload.topic is not None:
        doc.topic = payload.topic
    if payload.doc_category is not None:
        doc.doc_category = payload.doc_category
    if payload.exam_year is not None:
        doc.exam_year = payload.exam_year
    db.commit()
    db.refresh(doc)
    return _doc_to_dict(doc)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.file_path:
        p = Path(doc.file_path)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass
    db.delete(doc)
    db.commit()
    return {"deleted": True, "id": doc_id}
