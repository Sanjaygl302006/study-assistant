from __future__ import annotations

import io
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend package is importable and use an isolated test SQLite DB
BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

os.environ["DATABASE_URL"] = f"sqlite:///{(REPO_ROOT / 'storage' / 'test_studymind.db').as_posix()}"
os.environ["GEMINI_API_KEY"] = ""  # Test strictly offline mode

from main import app  # noqa: E402
from app.database import Base, engine  # noqa: E402


@pytest.fixture(scope="module")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c


def test_full_offline_pipeline(client: TestClient):
    # 1. System status (no local LLM, offline mode)
    st = client.get("/api/system/status")
    assert st.status_code == 200
    data = st.json()
    assert data["local_llm_enabled"] is False
    assert data["effective_mode"] == "offline"

    # 2. Register & login
    reg = client.post(
        "/api/auth/register",
        json={"email": "student@bcs515b.edu", "full_name": "Test Student", "password": "password123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Create notebook
    nb_res = client.post(
        "/api/notebooks",
        json={"title": "BCS515B AI", "subject": "Artificial Intelligence (BCS515B)"},
        headers=headers,
    )
    assert nb_res.status_code == 200
    nb_id = nb_res.json()["id"]

    # 4. Upload sample CSV historical dataset
    csv_path = REPO_ROOT / "data" / "sample" / "bcs515b_sample_questions.csv"
    with open(csv_path, "rb") as f:
        up = client.post(
            "/api/documents/upload",
            data={"notebook_id": str(nb_id), "doc_category": "question_paper"},
            files=[("files", ("bcs515b_sample_questions.csv", f.read(), "text/csv"))],
            headers=headers,
        )
    assert up.status_code == 200
    assert up.json()["uploaded"] == 1

    # 5. Upload an actual 2025 exam paper for feedback evaluation
    actual_2025_paper = (
        "Unit 2\n"
        "Q1. Explain the A* search algorithm and prove its optimality with admissible heuristics. (10 marks)\n"
        "Q2. Compare BFS and DFS search algorithms with time and space complexity. (8 marks)\n"
        "Unit 4\n"
        "Q3. Explain Bayesian Networks and conditional independence properties. (10 marks)\n"
        "Unit 5\n"
        "Q4. Explain backpropagation in Artificial Neural Networks with weight update rules. (10 marks)\n"
    ).encode("utf-8")
    up_2025 = client.post(
        "/api/documents/upload",
        data={
            "notebook_id": str(nb_id),
            "doc_category": "question_paper",
            "exam_year": "2025",
            "is_actual_exam_paper": "true",
        },
        files=[("files", ("bcs515b_actual_2025.txt", actual_2025_paper, "text/plain"))],
        headers=headers,
    )
    assert up_2025.status_code == 200
    actual_paper_id = up_2025.json()["results"][0]["question_paper_id"]

    # 6. Duplicate detection
    dup = client.post(
        "/api/documents/upload",
        data={"notebook_id": str(nb_id)},
        files=[("files", ("bcs515b_actual_2025_copy.txt", actual_2025_paper, "text/plain"))],
        headers=headers,
    )
    assert dup.status_code == 200
    assert dup.json()["results"][0]["status"] == "duplicate"

    # 7. Auto dataset generation & export
    ds_res = client.post("/api/datasets/generate", json={"notebook_id": nb_id}, headers=headers)
    assert ds_res.status_code == 200
    ds_id = ds_res.json()["id"]
    assert ds_res.json()["record_count"] >= 20

    exp_csv = client.get(f"/api/datasets/{ds_id}/export?fmt=csv", headers=headers)
    assert exp_csv.status_code == 200
    assert "question" in exp_csv.text

    exp_jsonl = client.get(f"/api/datasets/{ds_id}/export?fmt=jsonl", headers=headers)
    assert exp_jsonl.status_code == 200

    # 8. Offline ML & ANN/MLP training pipeline
    tr_res = client.post(
        "/api/training/start",
        json={"notebook_id": nb_id, "dataset_id": ds_id, "epochs": 15},
        headers=headers,
    )
    assert tr_res.status_code == 200
    tr_data = tr_res.json()
    assert tr_data["status"] == "completed"
    assert "logistic_regression" in tr_data["metrics"]
    assert "random_forest" in tr_data["metrics"]
    assert "sklearn_mlp" in tr_data["metrics"]
    assert tr_data["best_model_name"] is not None

    # 9. Exam prediction (with strict anti-leakage cutoff target_year=2025)
    pred_res = client.post(
        "/api/predictions/generate",
        json={"notebook_id": nb_id, "top_k": 15, "target_year": 2025, "generate_model_paper": True},
        headers=headers,
    )
    assert pred_res.status_code == 200
    pred = pred_res.json()
    assert len(pred["predicted_items"]) > 0
    assert pred["model_paper"] is not None

    # 10. Evaluate prediction against actual 2025 paper
    ev_res = client.post(
        "/api/predictions/evaluate",
        json={"prediction_id": pred["id"], "actual_paper_id": actual_paper_id, "top_k": 15},
        headers=headers,
    )
    assert ev_res.status_code == 200
    ev = ev_res.json()
    assert ev["recall_at_k"] > 0.0
    assert ev["marks_weighted_coverage"] > 0.0

    # 11. Offline Chat (retrieval + citations)
    chat_res = client.post(
        "/api/chat/ask",
        json={"notebook_id": nb_id, "message": "What is A* search algorithm?"},
        headers=headers,
    )
    assert chat_res.status_code == 200
    assert chat_res.json()["mode_used"] == "offline"
    assert len(chat_res.json()["citations"]) > 0

    # 12. Offline Studio: notes, mind map, quiz, submit quiz, study plan
    note_res = client.post(
        "/api/studio/notes/generate?note_type=short",
        json={"notebook_id": nb_id},
        headers=headers,
    )
    assert note_res.status_code == 200

    mm_res = client.post(
        "/api/studio/mindmaps/generate?map_type=mindmap",
        json={"notebook_id": nb_id},
        headers=headers,
    )
    assert mm_res.status_code == 200
    assert len(mm_res.json()["graph"]["nodes"]) > 1

    quiz_res = client.post(
        "/api/studio/quizzes/generate?quiz_type=mcq",
        json={"notebook_id": nb_id},
        headers=headers,
    )
    assert quiz_res.status_code == 200
    quiz_id = quiz_res.json()["id"]
    submit = client.post(
        f"/api/studio/quizzes/{quiz_id}/submit",
        json={"answers": {"0": 0, "1": 1}},
        headers=headers,
    )
    assert submit.status_code == 200
    assert "percentage" in submit.json()

    # 13. Offline image generation must clearly refuse (no local generative AI)
    img_res = client.post(
        "/api/studio/images/generate",
        json={"notebook_id": nb_id, "prompt": "Bayesian network diagram"},
        headers=headers,
    )
    assert img_res.status_code == 503
