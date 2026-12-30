from __future__ import annotations

import json
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import (
    DatasetRecord,
    Document,
    ImageAsset,
    MindMap,
    Note,
    Quiz,
    ResearchHistory,
    TestResult,
    User,
)
from ..schemas import (
    ImageGenerateRequest,
    NoteUpdateRequest,
    QuizSubmitRequest,
    SaveNoteRequest,
    StudioGenerateRequest,
)
from ..security import assert_notebook_owner, get_current_user
from ..services.gemini_service import gemini_service
from ..services.mode_manager import mode_manager
from ..services.studio_service import (
    offline_mindmap,
    offline_notes,
    offline_quiz_from_records,
    offline_study_plan,
)

router = APIRouter(prefix="/api/studio", tags=["AI Studio"])


def _notebook_context_text(db: Session, notebook_id: int, unit: str | None = None) -> tuple[list[Document], str]:
    q = db.query(Document).filter(Document.notebook_id == notebook_id, Document.is_duplicate == False)  # noqa: E712
    docs = q.all()
    if unit:
        unit_docs = [d for d in docs if (d.unit or "").lower() == unit.lower()]
        if unit_docs:
            docs = unit_docs
    combined = "\n\n".join(f"[{d.display_name} - {d.unit}]\n{(d.extracted_text or '')[:3000]}" for d in docs[:10])
    return docs, combined


@router.get("/notes")
def list_notes(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = db.query(Note).filter(Note.notebook_id == notebook_id).order_by(Note.updated_at.desc()).all()
    return [
        {
            "id": n.id,
            "title": n.title,
            "unit": n.unit,
            "note_type": n.note_type,
            "content": n.content,
            "mode_used": n.mode_used,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.post("/notes")
def save_note(payload: SaveNoteRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, payload.notebook_id, user)
    n = Note(
        notebook_id=payload.notebook_id,
        user_id=user.id,
        title=payload.title.strip(),
        unit=payload.unit,
        note_type=payload.note_type,
        content=payload.content,
        mode_used="saved",
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return {"id": n.id, "title": n.title, "unit": n.unit, "note_type": n.note_type, "content": n.content}


@router.patch("/notes/{note_id}")
def update_note(
    note_id: int,
    payload: NoteUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(Note).filter(Note.id == note_id, Note.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Note not found")
    if payload.title is not None:
        n.title = payload.title
    if payload.content is not None:
        n.content = payload.content
    if payload.unit is not None:
        n.unit = payload.unit
    db.commit()
    return {"id": n.id, "title": n.title, "content": n.content, "unit": n.unit}


@router.delete("/notes/{note_id}")
def delete_note(note_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Note).filter(Note.id == note_id, Note.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Note not found")
    db.delete(n)
    db.commit()
    return {"deleted": True}


@router.post("/notes/generate")
def generate_note(
    payload: StudioGenerateRequest,
    note_type: str = "short",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, payload.notebook_id, user)
    docs, context = _notebook_context_text(db, payload.notebook_id, payload.unit)
    consent = payload.allow_external_ai or user.allow_external_ai
    mode_used = "offline"
    content = ""

    if mode_manager.is_online_ai_available() and consent and context.strip():
        try:
            res = gemini_service.generate_notes(context, note_type=note_type, unit=payload.unit)
            content = res["text"]
            mode_used = "online"
        except Exception:
            pass

    if not content:
        if note_type == "study_plan":
            recs = db.query(DatasetRecord).filter(DatasetRecord.notebook_id == payload.notebook_id).all()
            content = offline_study_plan(docs, recs)
        else:
            content = offline_notes(docs, note_type=note_type, unit=payload.unit)

    title_map = {
        "short": f"Short Notes - {payload.unit or 'All Units'}",
        "detailed": f"Detailed Notes - {payload.unit or 'All Units'}",
        "study_plan": "Personalized Study Plan",
    }
    n = Note(
        notebook_id=payload.notebook_id,
        user_id=user.id,
        title=title_map.get(note_type, "Study Notes"),
        unit=payload.unit,
        note_type=note_type,
        content=content,
        mode_used=mode_used,
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return {"id": n.id, "title": n.title, "note_type": n.note_type, "content": n.content, "mode_used": mode_used}


@router.get("/mindmaps")
def list_mindmaps(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = db.query(MindMap).filter(MindMap.notebook_id == notebook_id).order_by(MindMap.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "title": m.title,
            "map_type": m.map_type,
            "graph": json.loads(m.graph_json),
            "mode_used": m.mode_used,
            "created_at": m.created_at.isoformat() if m.created_at else None,
        }
        for m in rows
    ]


@router.post("/mindmaps/generate")
def generate_mindmap(
    payload: StudioGenerateRequest,
    map_type: str = "mindmap",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, payload.notebook_id, user)
    docs, context = _notebook_context_text(db, nb.id, payload.unit)
    consent = payload.allow_external_ai or user.allow_external_ai
    mode_used = "offline"
    graph = None
    title = f"{nb.title} {'Flowchart' if map_type == 'flowchart' else 'Mind Map'}"

    if mode_manager.is_online_ai_available() and consent and context.strip():
        try:
            graph = gemini_service.generate_mindmap_json(context, title=title)
            mode_used = "online"
        except Exception:
            graph = None

    if not graph:
        graph = offline_mindmap(docs, title=title, map_type=map_type)

    mm = MindMap(
        notebook_id=nb.id,
        user_id=user.id,
        title=title,
        map_type=map_type,
        graph_json=json.dumps(graph),
        mode_used=mode_used,
    )
    db.add(mm)
    db.commit()
    db.refresh(mm)
    return {"id": mm.id, "title": mm.title, "map_type": mm.map_type, "graph": graph, "mode_used": mode_used}


@router.get("/images")
def list_images(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = db.query(ImageAsset).filter(ImageAsset.notebook_id == notebook_id).order_by(ImageAsset.created_at.desc()).all()
    return [
        {
            "id": img.id,
            "title": img.title,
            "prompt": img.prompt,
            "url": f"/storage/images/{img.file_path.split('images')[-1].lstrip('/\\\\')}",
            "mime_type": img.mime_type,
            "mode_used": img.mode_used,
            "created_at": img.created_at.isoformat() if img.created_at else None,
        }
        for img in rows
    ]


@router.post("/images/generate")
def generate_image(
    payload: ImageGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, payload.notebook_id, user)
    consent = payload.allow_external_ai or user.allow_external_ai
    if not mode_manager.is_online_ai_available():
        raise HTTPException(
            status_code=503,
            detail="Image generation requires Online Mode with GEMINI_API_KEY configured. No local generative image model is used.",
        )
    if not consent:
        raise HTTPException(status_code=403, detail="User permission required to call external Gemini Image API.")

    stem = f"nb{payload.notebook_id}_{uuid.uuid4().hex[:10]}"
    res = gemini_service.generate_image(payload.prompt, settings.IMAGE_DIR, stem)
    img = ImageAsset(
        notebook_id=payload.notebook_id,
        user_id=user.id,
        title=payload.title,
        prompt=payload.prompt,
        file_path=res["file_path"],
        mime_type=res["mime_type"],
        mode_used="online",
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    fname = img.file_path.replace("\\", "/").split("/")[-1]
    return {"id": img.id, "title": img.title, "url": f"/storage/images/{fname}", "mode_used": "online"}


@router.get("/quizzes")
def list_quizzes(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = db.query(Quiz).filter(Quiz.notebook_id == notebook_id).order_by(Quiz.created_at.desc()).all()
    return [
        {
            "id": q.id,
            "title": q.title,
            "quiz_type": q.quiz_type,
            "questions": json.loads(q.questions_json),
            "mode_used": q.mode_used,
            "created_at": q.created_at.isoformat() if q.created_at else None,
        }
        for q in rows
    ]


@router.post("/quizzes/generate")
def generate_quiz(
    payload: StudioGenerateRequest,
    quiz_type: str = "mcq",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, payload.notebook_id, user)
    _, context = _notebook_context_text(db, payload.notebook_id, payload.unit)
    consent = payload.allow_external_ai or user.allow_external_ai
    mode_used = "offline"
    items = []

    if mode_manager.is_online_ai_available() and consent and context.strip():
        try:
            items = gemini_service.generate_quiz(context, quiz_type=quiz_type)
            if items:
                mode_used = "online"
        except Exception:
            items = []

    if not items:
        recs = db.query(DatasetRecord).filter(DatasetRecord.notebook_id == payload.notebook_id).all()
        items = offline_quiz_from_records(recs, quiz_type=quiz_type)

    if not items:
        raise HTTPException(
            status_code=400,
            detail="No dataset records available yet. Upload documents and generate a dataset first.",
        )

    title_map = {"mcq": "MCQ Practice Test", "descriptive": "Descriptive Practice Test", "flashcards": "Study Flashcards"}
    q = Quiz(
        notebook_id=payload.notebook_id,
        user_id=user.id,
        title=f"{title_map.get(quiz_type, 'Quiz')} ({payload.unit or 'All Units'})",
        quiz_type=quiz_type,
        questions_json=json.dumps(items),
        mode_used=mode_used,
    )
    db.add(q)
    db.commit()
    db.refresh(q)
    return {"id": q.id, "title": q.title, "quiz_type": q.quiz_type, "questions": items, "mode_used": mode_used}


@router.post("/quizzes/{quiz_id}/submit")
def submit_quiz(
    quiz_id: int,
    payload: QuizSubmitRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Quiz).filter(Quiz.id == quiz_id, Quiz.user_id == user.id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Quiz not found")
    questions = json.loads(q.questions_json)
    score = 0.0
    max_score = 0.0
    feedback = []

    for idx, item in enumerate(questions):
        ans = payload.answers.get(str(idx))
        if q.quiz_type == "mcq":
            max_score += 1.0
            correct_idx = int(item.get("answer_index", 0))
            is_ok = ans is not None and int(ans) == correct_idx
            if is_ok:
                score += 1.0
            feedback.append({"index": idx, "correct": is_ok, "expected": correct_idx, "explanation": item.get("explanation", "")})
        elif q.quiz_type == "descriptive":
            marks = float(item.get("marks", 5))
            max_score += marks
            kws = [k.lower() for k in item.get("keywords", [])]
            txt = str(ans or "").lower()
            hits = sum(1 for k in kws if k in txt)
            awarded = round(marks * (hits / max(len(kws), 1)), 1) if kws else (marks * 0.5 if len(txt) > 30 else 0.0)
            score += awarded
            feedback.append({"index": idx, "awarded": awarded, "max_marks": marks, "matched_keywords": hits, "total_keywords": len(kws)})

    pct = round((score / max_score) * 100.0, 1) if max_score > 0 else 0.0
    res = TestResult(
        quiz_id=q.id,
        notebook_id=q.notebook_id,
        user_id=user.id,
        score=score,
        max_score=max_score,
        percentage=pct,
        answers_json=json.dumps(payload.answers),
        feedback_json=json.dumps(feedback),
    )
    db.add(res)
    db.commit()
    return {"score": score, "max_score": max_score, "percentage": pct, "feedback": feedback}


@router.get("/research")
def list_research(notebook_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, notebook_id, user)
    rows = db.query(ResearchHistory).filter(ResearchHistory.notebook_id == notebook_id).order_by(ResearchHistory.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "query_text": r.query_text,
            "summary_text": r.summary_text,
            "sources": json.loads(r.sources_json or "[]"),
            "mode_used": r.mode_used,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/research")
def run_research(payload: StudioGenerateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    assert_notebook_owner(db, payload.notebook_id, user)
    query = (payload.topic or payload.unit or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Provide a research topic.")
    if not mode_manager.is_online_ai_available():
        raise HTTPException(status_code=503, detail="Online Google Search research requires Online Mode and GEMINI_API_KEY.")
    if not (payload.allow_external_ai or user.allow_external_ai):
        raise HTTPException(status_code=403, detail="Permission required for external Gemini Search grounding.")
    res = gemini_service.research(query)
    rh = ResearchHistory(
        notebook_id=payload.notebook_id,
        user_id=user.id,
        query_text=query,
        summary_text=res["text"],
        sources_json="[]",
        mode_used="online",
    )
    db.add(rh)
    db.commit()
    db.refresh(rh)
    return {"id": rh.id, "query_text": rh.query_text, "summary_text": rh.summary_text, "mode_used": "online"}
