from __future__ import annotations

import base64
import json
import re
from pathlib import Path
from typing import Any, Optional

from ..config import settings
from .mode_manager import mode_manager


class GeminiUnavailableError(RuntimeError):
    pass


class GeminiService:
    """
    Google Gemini API integration via the official google-genai SDK (Interactions API).
    Strictly cloud-only; never uses any local LLM.
    """

    def __init__(self) -> None:
        self._client = None

    def _get_client(self):
        if not mode_manager.has_gemini_key():
            raise GeminiUnavailableError(
                "GEMINI_API_KEY is not configured in backend/.env. Switching to offline mode."
            )
        if not mode_manager.check_internet():
            raise GeminiUnavailableError(
                "No internet connection detected. Online Gemini AI is unavailable."
            )
        if self._client is None:
            from google import genai

            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    def generate_text(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        use_google_search: bool = False,
        model: Optional[str] = None,
    ) -> dict[str, Any]:
        client = self._get_client()
        kwargs: dict[str, Any] = {
            "model": model or settings.GEMINI_TEXT_MODEL,
            "input": prompt,
        }
        if system_instruction:
            kwargs["system_instruction"] = system_instruction
        if use_google_search:
            kwargs["tools"] = [{"type": "google_search"}]

        interaction = client.interactions.create(**kwargs)
        text = getattr(interaction, "output_text", None) or ""
        return {
            "text": text,
            "model": model or settings.GEMINI_TEXT_MODEL,
            "interaction_id": getattr(interaction, "id", None),
        }

    def chat_with_context(
        self,
        query: str,
        context_chunks: list[dict[str, Any]],
        history: Optional[list[dict[str, str]]] = None,
    ) -> dict[str, Any]:
        context_block = "\n\n".join(
            f"[Source {i+1}: {c.get('doc_name', 'Document')} | Unit: {c.get('unit') or 'General'}]\n{c['content'][:1200]}"
            for i, c in enumerate(context_chunks[:8])
        )
        hist_block = ""
        if history:
            hist_block = "\n".join(
                f"{h['role'].upper()}: {h['content'][:400]}" for h in history[-6:]
            )
        prompt = (
            "You are StudyMind AI, an academic tutor for university exams (BCS515B).\n"
            "Answer clearly, accurately, and in exam-ready structure with headings and bullet points.\n"
            "Cite sources like [Source 1] when grounded in the uploaded context.\n\n"
            f"CONVERSATION HISTORY:\n{hist_block or 'None'}\n\n"
            f"UPLOADED CONTEXT:\n{context_block or 'No source documents matched.'}\n\n"
            f"STUDENT QUESTION:\n{query}"
        )
        return self.generate_text(prompt)

    def research(self, query: str) -> dict[str, Any]:
        prompt = (
            f"Conduct concise, accurate academic research on: {query}\n"
            "Provide key concepts, definitions, exam-relevant points, and source references."
        )
        res = self.generate_text(prompt, use_google_search=True)
        return res

    def generate_notes(self, context_text: str, note_type: str = "short", unit: Optional[str] = None) -> dict[str, Any]:
        style = (
            "concise bullet-point revision short notes with key formulas and definitions"
            if note_type == "short"
            else "detailed exam-ready notes with introduction, core concepts, diagrams described in text, examples, and summary"
        )
        prompt = (
            f"Create {style} for {unit or 'the provided study material'}.\n\n"
            f"MATERIAL:\n{context_text[:12000]}"
        )
        return self.generate_text(prompt)

    def generate_mindmap_json(self, context_text: str, title: str = "Study Mind Map") -> dict[str, Any]:
        prompt = (
            f"Generate a hierarchical mind map JSON for '{title}' based on the material below.\n"
            "Return ONLY valid JSON with keys: 'nodes' (list of {id, label, level}) and "
            "'edges' (list of {id, source, target}). Keep 10-18 nodes.\n\n"
            f"MATERIAL:\n{context_text[:8000]}"
        )
        res = self.generate_text(prompt)
        raw = res["text"].strip()
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            raise ValueError("Gemini did not return valid mind map JSON")
        return json.loads(match.group(0))

    def generate_image(self, prompt: str, output_dir: Path, filename_stem: str) -> dict[str, Any]:
        client = self._get_client()
        interaction = client.interactions.create(
            model=settings.GEMINI_IMAGE_MODEL,
            input=f"Create a clean, labeled educational diagram suitable for university study notes: {prompt}",
        )
        img = getattr(interaction, "output_image", None)
        if not img or not getattr(img, "data", None):
            raise RuntimeError("Gemini image API returned no image data.")
        mime = getattr(img, "mime_type", "image/png") or "image/png"
        ext = ".png" if "png" in mime else ".jpg"
        out_path = output_dir / f"{filename_stem}{ext}"
        data = base64.b64decode(img.data) if isinstance(img.data, str) else bytes(img.data)
        out_path.write_bytes(data)
        return {"file_path": str(out_path), "mime_type": mime, "model": settings.GEMINI_IMAGE_MODEL}

    def generate_dataset_items(self, context_text: str, subject: str = "General") -> list[dict[str, Any]]:
        prompt = (
            f"Generate 8 high-quality synthetic exam Q&A records for subject '{subject}' based on this material.\n"
            "Return ONLY a JSON array of objects with keys: unit, topic, question, answer, marks, difficulty (easy/medium/hard).\n\n"
            f"MATERIAL:\n{context_text[:10000]}"
        )
        res = self.generate_text(prompt)
        raw = res["text"].strip()
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return []
        return json.loads(match.group(0))

    def generate_quiz(self, context_text: str, quiz_type: str = "mcq") -> list[dict[str, Any]]:
        if quiz_type == "flashcards":
            prompt = (
                "Create 10 study flashcards from this material. "
                "Return ONLY a JSON array of {front, back, unit}.\n\n"
                f"MATERIAL:\n{context_text[:8000]}"
            )
        elif quiz_type == "descriptive":
            prompt = (
                "Create 5 descriptive university exam questions with marking rubrics and model answers. "
                "Return ONLY a JSON array of {question, marks, model_answer, keywords, unit}.\n\n"
                f"MATERIAL:\n{context_text[:8000]}"
            )
        else:
            prompt = (
                "Create 8 multiple-choice questions (MCQs) with 4 options each. "
                "Return ONLY a JSON array of {question, options, answer_index, explanation, unit}.\n\n"
                f"MATERIAL:\n{context_text[:8000]}"
            )
        res = self.generate_text(prompt)
        match = re.search(r"\[.*\]", res["text"].strip(), re.DOTALL)
        if not match:
            return []
        return json.loads(match.group(0))


gemini_service = GeminiService()
