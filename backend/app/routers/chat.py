from __future__ import annotations

import json
import numpy as np
from fastapi import APIRouter, Depends, HTTPException
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Document, DocumentChunk, GeneratedAnswer, User
from ..schemas import ChatRequest
from ..security import assert_notebook_owner, get_current_user
from ..services.gemini_service import gemini_service
from ..services.mode_manager import mode_manager

router = APIRouter(prefix="/api/chat", tags=["AI Chat"])


def _retrieve_chunks(db: Session, notebook_id: int, query: str, document_ids: list[int] | None, top_k: int = 6):
    q = db.query(DocumentChunk).filter(DocumentChunk.notebook_id == notebook_id)
    if document_ids:
        q = q.filter(DocumentChunk.document_id.in_(document_ids))
    chunks = q.all()
    if not chunks:
        return []
    docs_map = {
        d.id: d.display_name
        for d in db.query(Document).filter(Document.notebook_id == notebook_id).all()
    }
    texts = [c.content for c in chunks]
    vec = TfidfVectorizer(stop_words="english")
    mat = vec.fit_transform(texts + [query])
    sims = cosine_similarity(mat[-1:], mat[:-1]).ravel()
    top_idx = np.argsort(sims)[::-1][:top_k]
    out = []
    for i in top_idx:
        if sims[i] <= 0.01 and len(out) >= 2:
            continue
        c = chunks[int(i)]
        out.append(
            {
                "chunk_id": c.id,
                "document_id": c.document_id,
                "doc_name": docs_map.get(c.document_id, "Document"),
                "unit": c.unit or "General",
                "topic": c.topic or "",
                "content": c.content,
                "score": round(float(sims[i]), 3),
            }
        )
    return out


@router.get("/history")
def chat_history(
    notebook_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    assert_notebook_owner(db, notebook_id, user)
    rows = (
        db.query(GeneratedAnswer)
        .filter(GeneratedAnswer.notebook_id == notebook_id, GeneratedAnswer.user_id == user.id)
        .order_by(GeneratedAnswer.created_at.asc())
        .all()
    )
    return [
        {
            "id": r.id,
            "role": r.role,
            "query_text": r.query_text,
            "answer_text": r.answer_text,
            "citations": json.loads(r.citations_json or "[]"),
            "mode_used": r.mode_used,
            "model_used": r.model_used,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.post("/ask")
def ask_chat(
    payload: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nb = assert_notebook_owner(db, payload.notebook_id, user)
    chunks = _retrieve_chunks(db, nb.id, payload.message, payload.document_ids)
    citations = [
        {
            "source_num": i + 1,
            "doc_name": c["doc_name"],
            "unit": c["unit"],
            "snippet": c["content"][:220],
            "relevance": c["score"],
        }
        for i, c in enumerate(chunks[:5])
    ]

    # Save user message
    db.add(
        GeneratedAnswer(
            notebook_id=nb.id,
            user_id=user.id,
            role="user",
            query_text=payload.message,
            answer_text=payload.message,
            citations_json="[]",
            mode_used="user",
        )
    )

    consent_ok = payload.allow_external_ai or user.allow_external_ai
    mode_used = "offline"
    model_used = "tfidf_extractive_retrieval"
    answer_text = ""

    if mode_manager.is_online_ai_available() and consent_ok:
        try:
            recent = (
                db.query(GeneratedAnswer)
                .filter(GeneratedAnswer.notebook_id == nb.id, GeneratedAnswer.user_id == user.id)
                .order_by(GeneratedAnswer.id.desc())
                .limit(6)
                .all()
            )
            history = [{"role": r.role, "content": r.answer_text} for r in reversed(recent)]
            res = gemini_service.chat_with_context(payload.message, chunks, history=history)
            answer_text = res["text"]
            mode_used = "online"
            model_used = res["model"]
        except Exception as exc:
            answer_text = f"*Gemini API unavailable ({exc}). Showing offline source-retrieval results below.*\n\n"
    elif mode_manager.is_online_ai_available() and not consent_ok:
        answer_text = (
            "*Permission required before sending private uploaded documents to Gemini API. "
            "Enable 'Allow External AI' in the top bar or chat toggle. Showing offline retrieval results below:*\n\n"
        )

    if mode_used == "offline":
        if chunks:
            answer_text += "### Relevant Excerpts from Your Uploaded Sources (Offline Mode)\n\n"
            for i, c in enumerate(chunks[:4], start=1):
                answer_text += f"**[Source {i}: {c['doc_name']} | {c['unit']}]** (relevance: {c['score']})\n"
                answer_text += f"{c['content'][:500]}\n\n"
        else:
            answer_text += (
                "No matching uploaded sources found in this notebook yet. "
                "Upload notes, PDFs, or question papers to search offline, or switch to Online Mode with a Gemini API key."
            )

    saved = GeneratedAnswer(
        notebook_id=nb.id,
        user_id=user.id,
        role="assistant",
        query_text=payload.message,
        answer_text=answer_text,
        citations_json=json.dumps(citations),
        mode_used=mode_used,
        model_used=model_used,
    )
    db.add(saved)
    db.commit()
    db.refresh(saved)

    return {
        "id": saved.id,
        "role": "assistant",
        "answer_text": saved.answer_text,
        "citations": citations,
        "mode_used": mode_used,
        "model_used": model_used,
    }
