from __future__ import annotations

import csv
import hashlib
import io
import json
import re
from pathlib import Path
from typing import Any, Optional

from bs4 import BeautifulSoup
import pandas as pd
import requests

UNIT_KEYWORDS = {
    "Unit 1": ["introduction", "intelligent agent", "agent", "environment", "unit 1", "unit-1", "module 1"],
    "Unit 2": ["search", "bfs", "dfs", "a*", "heuristic", "uninformed", "informed", "unit 2", "unit-2", "module 2"],
    "Unit 3": ["knowledge", "logic", "propositional", "first-order", "predicate", "resolution", "csp", "unit 3", "unit-3", "module 3"],
    "Unit 4": ["uncertain", "probability", "bayes", "bayesian", "mdp", "markov", "planning", "unit 4", "unit-4", "module 4"],
    "Unit 5": ["machine learning", "neural", "learning", "deep learning", "nlp", "reinforcement", "unit 5", "unit-5", "module 5"],
}


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_exam_year(filename: str, text: str) -> Optional[int]:
    m = re.search(r"\b(20[0-2]\d)\b", filename)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(20[0-2]\d)\b", text[:600])
    if m:
        return int(m.group(1))
    return None


def classify_document(filename: str, text: str, default_subject: str = "General") -> dict[str, Any]:
    combined = f"{filename} {text[:2500]}".lower()

    # Category detection
    if any(k in combined for k in ["question paper", "qp", "semester exam", "max marks", "answer any", "previous year"]):
        category = "question_paper"
    elif any(k in combined for k in ["syllabus", "course objectives", "course outcomes", "credits"]):
        category = "syllabus"
    elif any(k in combined for k in ["abstract", "references", "et al.", "doi:", "journal"]):
        category = "research_paper"
    elif any(k in combined for k in ["chapter", "textbook", "edition"]):
        category = "textbook"
    else:
        category = "notes"

    # Unit detection
    unit = "Unit 1"
    best_hits = 0
    for u, kws in UNIT_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in combined)
        if hits > best_hits:
            best_hits = hits
            unit = u

    # Topic / chapter extraction
    chapter_match = re.search(r"(chapter\s+\d+[^\n]{0,60}|unit\s*[-:]?\s*\d+[^\n]{0,60})", text[:1500], re.IGNORECASE)
    chapter = chapter_match.group(1).strip() if chapter_match else unit
    topic = Path(filename).stem.replace("_", " ").replace("-", " ").title()[:120]

    # Subject detection
    subject = default_subject
    if "artificial intelligence" in combined or "bcs515b" in combined:
        subject = "Artificial Intelligence (BCS515B)"
    elif "machine learning" in combined:
        subject = "Machine Learning"
    elif "database" in combined or "sql" in combined or "dbms" in combined:
        subject = "DBMS"

    exam_year = extract_exam_year(filename, text)

    return {
        "subject": subject,
        "unit": unit,
        "chapter": chapter,
        "topic": topic,
        "doc_category": category,
        "exam_year": exam_year,
    }


def _ocr_image_bytes(data: bytes) -> tuple[str, bool]:
    try:
        from PIL import Image
        import pytesseract

        img = Image.open(io.BytesIO(data))
        text = pytesseract.image_to_string(img)
        return text, True
    except Exception as exc:
        return f"[OCR unavailable: Tesseract binary not installed or failed ({exc}). Install Tesseract OCR to extract text from images.]", False


def extract_text_from_file(filename: str, data: bytes) -> tuple[str, bool]:
    ext = Path(filename).suffix.lower()
    ocr_used = False

    if ext in (".txt", ".md"):
        return normalize_text(data.decode("utf-8", errors="ignore")), False

    if ext == ".pdf":
        import fitz  # PyMuPDF

        parts = []
        with fitz.open(stream=data, filetype="pdf") as doc:
            for page in doc:
                txt = page.get_text("text") or ""
                if not txt.strip():
                    # Attempt OCR on scanned page
                    pix = page.get_pixmap(dpi=150)
                    ocr_txt, ok = _ocr_image_bytes(pix.tobytes("png"))
                    if ok:
                        ocr_used = True
                        txt = ocr_txt
                parts.append(txt)
        return normalize_text("\n\n".join(parts)), ocr_used

    if ext in (".docx", ".doc"):
        from docx import Document as DocxDocument

        doc = DocxDocument(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells))
        return normalize_text("\n".join(parts)), False

    if ext == ".pptx":
        from pptx import Presentation

        prs = Presentation(io.BytesIO(data))
        parts = []
        for idx, slide in enumerate(prs.slides, start=1):
            slide_texts = [f"--- Slide {idx} ---"]
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    slide_texts.append(shape.text.strip())
            parts.append("\n".join(slide_texts))
        return normalize_text("\n\n".join(parts)), False

    if ext == ".csv":
        decoded = data.decode("utf-8", errors="ignore")
        reader = csv.reader(io.StringIO(decoded))
        lines = [" | ".join(row) for row in reader]
        return normalize_text("\n".join(lines)), False

    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(io.BytesIO(data))
        return normalize_text(df.to_csv(index=False)), False

    if ext == ".json":
        obj = json.loads(data.decode("utf-8", errors="ignore"))
        return normalize_text(json.dumps(obj, indent=2)), False

    if ext in (".html", ".htm"):
        soup = BeautifulSoup(data.decode("utf-8", errors="ignore"), "html.parser")
        for s in soup(["script", "style", "noscript"]):
            s.decompose()
        return normalize_text(soup.get_text("\n")), False

    if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"):
        txt, ok = _ocr_image_bytes(data)
        return normalize_text(txt), ok

    return normalize_text(data.decode("utf-8", errors="ignore")), False


def fetch_url_content(url: str) -> tuple[str, str]:
    resp = requests.get(url, timeout=15, headers={"User-Agent": "StudyMindAI/2.0"})
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else url
    for s in soup(["script", "style", "noscript", "nav", "footer"]):
        s.decompose()
    text = normalize_text(soup.get_text("\n"))
    return title[:200], text


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> list[str]:
    if not text.strip():
        return []
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def extract_questions_from_text(text: str, default_unit: str = "Unit 1", exam_year: Optional[int] = None) -> list[dict[str, Any]]:
    """Heuristic parser for university question papers and notes with Q&A / numbered questions."""
    questions: list[dict[str, Any]] = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

    # Handle structured CSV lines (e.g. subject | unit | topic | question | answer | marks | year)
    if lines and ("question" in lines[0].lower() and "|" in lines[0]):
        headers = [h.strip().lower() for h in lines[0].split("|")]
        for line in lines[1:]:
            cols = [c.strip() for c in line.split("|")]
            if len(cols) < len(headers):
                continue
            row = dict(zip(headers, cols))
            q_text = row.get("question") or row.get("question_text") or ""
            if len(q_text) < 8:
                continue
            try:
                marks = int(re.sub(r"[^\d]", "", str(row.get("marks", "5"))) or "5")
            except ValueError:
                marks = 5
            try:
                yr = int(re.sub(r"[^\d]", "", str(row.get("exam_year") or row.get("year") or "")) or "0") or exam_year
            except ValueError:
                yr = exam_year
            questions.append(
                {
                    "question": q_text,
                    "answer": row.get("answer", ""),
                    "marks": marks,
                    "unit": row.get("unit") or default_unit,
                    "topic": row.get("topic") or "Core Concept",
                    "difficulty": (row.get("difficulty") or "medium").lower(),
                    "exam_year": yr,
                }
            )
        if questions:
            return questions

    current_unit = default_unit
    q_pattern = re.compile(r"^(?:Q\.?\s*\d+[\.\):]?|\d+[\.\)])\s*(.+)", re.IGNORECASE)
    marks_pattern = re.compile(r"[\(\[]\s*(\d{1,2})\s*(?:marks?|m)\s*[\)\]]", re.IGNORECASE)
    unit_pattern = re.compile(r"(unit\s*[-:]?\s*\d|module\s*[-:]?\s*\d)", re.IGNORECASE)

    for line in lines:
        um = unit_pattern.search(line)
        if um and len(line) < 60:
            current_unit = re.sub(r"module", "Unit", um.group(1), flags=re.IGNORECASE).title()
            continue

        qm = q_pattern.match(line)
        is_qmark = line.endswith("?") and len(line) >= 18
        if qm or is_qmark:
            raw_q = qm.group(1).strip() if qm else line
            mm = marks_pattern.search(raw_q)
            marks = int(mm.group(1)) if mm else (10 if len(raw_q) > 90 else 5)
            clean_q = marks_pattern.sub("", raw_q).strip()
            if len(clean_q) < 12:
                continue
            difficulty = "hard" if marks >= 10 else ("easy" if marks <= 3 else "medium")
            topic_words = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9\-\*]+", clean_q) if len(w) > 3]
            topic = " ".join(topic_words[:3]).title() if topic_words else "General"
            questions.append(
                {
                    "question": clean_q,
                    "answer": "",
                    "marks": marks,
                    "unit": current_unit,
                    "topic": topic,
                    "difficulty": difficulty,
                    "exam_year": exam_year,
                }
            )
    return questions
