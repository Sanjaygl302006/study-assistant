from __future__ import annotations

import re
from collections import Counter
from typing import Any, Optional

from ..models import DatasetRecord, Document


def offline_notes(docs: list[Document], note_type: str = "short", unit: Optional[str] = None) -> str:
    filtered = [d for d in docs if not unit or (d.unit or "").lower() == unit.lower()]
    if not filtered:
        filtered = docs
    if not filtered:
        return "No uploaded documents found yet. Upload notes, PDFs, or question papers to generate study notes."

    lines = [f"# {'Short Revision Notes' if note_type == 'short' else 'Detailed Study Notes'} ({unit or 'All Units'})", ""]
    lines.append("*Generated offline using extractive rule-based summarization (no local LLM).*")
    lines.append("")
    limit = 6 if note_type == "short" else 14
    for doc in filtered[:6]:
        lines.append(f"## {doc.display_name} ({doc.unit or 'General'})")
        sents = [
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+|\n+", doc.extracted_text or "")
            if len(s.strip()) >= 35
        ]
        for s in sents[:limit]:
            lines.append(f"- {s[:300]}")
        lines.append("")
    return "\n".join(lines)


def offline_study_plan(docs: list[Document], records: list[DatasetRecord]) -> str:
    unit_counts = Counter((r.unit or "Unit 1") for r in records) or Counter((d.unit or "Unit 1") for d in docs)
    if not unit_counts:
        unit_counts = Counter({"Unit 1": 3, "Unit 2": 3, "Unit 3": 3, "Unit 4": 2, "Unit 5": 2})

    lines = [
        "# Personalized Exam Study Plan (Rule-Based)",
        "",
        "Prioritized by historical question volume and syllabus unit coverage:",
        "",
    ]
    total = sum(unit_counts.values()) or 1
    for day, (unit, count) in enumerate(unit_counts.most_common(), start=1):
        pct = round((count / total) * 100)
        lines.append(f"### Day {day}: {unit} (Priority Weight: {pct}%)")
        lines.append(f"- Review uploaded notes and key definitions for **{unit}**.")
        lines.append(f"- Practice {min(max(count, 3), 10)} historical/extracted questions from {unit}.")
        lines.append("- Attempt one timed quiz & review missed concepts.")
        lines.append("")
    lines.append("### Final Revision Day")
    lines.append("- Solve a full Model Question Paper under exam timing.")
    lines.append("- Revisit flashcards for low-scoring units.")
    return "\n".join(lines)


def offline_mindmap(docs: list[Document], title: str = "Subject Mind Map", map_type: str = "mindmap") -> dict[str, Any]:
    units: dict[str, list[str]] = {}
    for d in docs[:25]:
        u = d.unit or "Unit 1"
        units.setdefault(u, [])
        label = (d.topic or d.display_name)[:32]
        if label not in units[u] and len(units[u]) < 3:
            units[u].append(label)

    if not units:
        units = {
            "Unit 1": ["Intelligent Agents", "Environments"],
            "Unit 2": ["Uninformed Search", "A* Heuristic"],
            "Unit 3": ["Propositional Logic", "CSP"],
        }

    nodes: list[dict[str, Any]] = [{"id": "root", "label": title, "level": 0}]
    edges: list[dict[str, Any]] = []
    edge_i = 1
    prev_uid = "root"
    for idx, (unit, topics) in enumerate(sorted(units.items()), start=1):
        uid = f"u{idx}"
        nodes.append({"id": uid, "label": unit, "level": 1})
        if map_type == "flowchart":
            edges.append({"id": f"e{edge_i}", "source": prev_uid, "target": uid})
            prev_uid = uid
        else:
            edges.append({"id": f"e{edge_i}", "source": "root", "target": uid})
        edge_i += 1
        for tidx, topic in enumerate(topics, start=1):
            tid = f"u{idx}t{tidx}"
            nodes.append({"id": tid, "label": topic, "level": 2})
            edges.append({"id": f"e{edge_i}", "source": uid, "target": tid})
            edge_i += 1
    return {"nodes": nodes, "edges": edges}


def offline_quiz_from_records(records: list[DatasetRecord], quiz_type: str = "mcq") -> list[dict[str, Any]]:
    if not records:
        return []
    if quiz_type == "flashcards":
        return [
            {
                "front": r.question,
                "back": r.answer or f"Key concept from {r.unit} - {r.topic} ({r.marks} marks).",
                "unit": r.unit or "Unit 1",
            }
            for r in records[:12]
        ]
    if quiz_type == "descriptive":
        return [
            {
                "question": r.question,
                "marks": int(r.marks or 5),
                "model_answer": r.answer or f"Define and explain {r.topic} with examples relevant to {r.unit}.",
                "keywords": [w.lower() for w in re.findall(r"[A-Za-z]{4,}", f"{r.topic} {r.question}")[:5]],
                "unit": r.unit or "Unit 1",
            }
            for r in records[:6]
        ]
    # MCQ from stored records
    topics = list({r.topic or "Core Concept" for r in records})
    if len(topics) < 4:
        topics += ["Heuristic Search", "First-Order Logic", "Bayesian Networks", "Intelligent Agents"]
    mcqs = []
    for idx, r in enumerate(records[:8]):
        correct = r.topic or "Core Concept"
        distractors = [t for t in topics if t != correct][:3]
        options = [correct] + distractors
        # Rotate deterministically so answer isn't always index 0
        rot = idx % len(options)
        options = options[rot:] + options[:rot]
        ans_idx = options.index(correct)
        mcqs.append(
            {
                "question": f"Which topic best matches: \"{r.question[:120]}\"?",
                "options": options,
                "answer_index": ans_idx,
                "explanation": f"Categorized under {r.unit} -> {correct}.",
                "unit": r.unit or "Unit 1",
            }
        )
    return mcqs
