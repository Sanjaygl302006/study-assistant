from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.neural_network import MLPClassifier
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Dataset, DatasetRecord, ModelVersion, TrainingJob

try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except Exception:
    HAS_XGB = False

try:
    import torch
    import torch.nn as nn
    HAS_TORCH = True
except Exception:
    HAS_TORCH = False


DIFF_MAP = {"easy": 0.0, "medium": 0.5, "hard": 1.0}


def _extract_numeric_features(records: list[DatasetRecord]) -> np.ndarray:
    rows = []
    for r in records:
        unit_num = 1.0
        if r.unit:
            digits = "".join(ch for ch in r.unit if ch.isdigit())
            if digits:
                unit_num = float(int(digits[0]))
        q_len = min(len(r.question or "") / 200.0, 2.0)
        rows.append(
            [
                float(r.marks or 5) / 20.0,
                float(r.frequency or 1) / 10.0,
                DIFF_MAP.get((r.difficulty or "medium").lower(), 0.5),
                unit_num / 5.0,
                q_len,
                float(r.exam_year or 2023) - 2015.0,
            ]
        )
    return np.asarray(rows, dtype=np.float32)


def _chronological_split(records: list[DatasetRecord]) -> tuple[list[int], list[int], list[int], Optional[int]]:
    """
    Chronological split preventing future exam papers from leaking into historical training.
    Sorts by (exam_year or 0, id).
    """
    order = sorted(range(len(records)), key=lambda i: (records[i].exam_year or 0, records[i].id or 0))
    n = len(order)
    if n < 6:
        raise ValueError(f"Need at least 6 validated records to train models (got {n}).")
    train_end = max(2, int(n * 0.65))
    val_end = max(train_end + 1, int(n * 0.82))
    if val_end >= n:
        val_end = n - 1
    train_idx = order[:train_end]
    val_idx = order[train_end:val_end]
    test_idx = order[val_end:]
    if not val_idx:
        val_idx = test_idx
    max_yr_candidates = [records[i].exam_year for i in train_idx if records[i].exam_year]
    train_year_max = max(max_yr_candidates) if max_yr_candidates else None
    return train_idx, val_idx, test_idx, train_year_max


def _safe_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }


def _train_numpy_ann(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    epochs: int = 25,
    lr: float = 0.05,
    hidden_dim: int = 24,
) -> tuple[dict[str, Any], list[dict[str, float]]]:
    """Pure NumPy 2-layer ANN/MLP with binary cross-entropy, used when PyTorch is unavailable."""
    rng = np.random.default_rng(42)
    in_dim = X_train.shape[1]
    W1 = rng.normal(0, np.sqrt(2.0 / max(in_dim, 1)), size=(in_dim, hidden_dim)).astype(np.float32)
    b1 = np.zeros((1, hidden_dim), dtype=np.float32)
    W2 = rng.normal(0, np.sqrt(2.0 / hidden_dim), size=(hidden_dim, 1)).astype(np.float32)
    b2 = np.zeros((1, 1), dtype=np.float32)

    y_tr = y_train.reshape(-1, 1).astype(np.float32)
    history: list[dict[str, float]] = []

    def sigmoid(z):
        return 1.0 / (1.0 + np.exp(-np.clip(z, -20, 20)))

    for ep in range(1, epochs + 1):
        z1 = X_train @ W1 + b1
        a1 = np.maximum(0.0, z1)
        z2 = a1 @ W2 + b2
        p = sigmoid(z2)

        eps = 1e-6
        loss = -float(np.mean(y_tr * np.log(p + eps) + (1 - y_tr) * np.log(1 - p + eps)))

        dz2 = (p - y_tr) / len(X_train)
        dW2 = a1.T @ dz2
        db2 = dz2.sum(axis=0, keepdims=True)
        da1 = dz2 @ W2.T
        dz1 = da1 * (z1 > 0).astype(np.float32)
        dW1 = X_train.T @ dz1
        db1 = dz1.sum(axis=0, keepdims=True)

        W1 -= lr * dW1
        b1 -= lr * db1
        W2 -= lr * dW2
        b2 -= lr * db2

        val_p = sigmoid(np.maximum(0.0, X_val @ W1 + b1) @ W2 + b2).ravel()
        val_acc = float(accuracy_score(y_val, (val_p >= 0.5).astype(int)))
        tr_acc = float(accuracy_score(y_train, (p.ravel() >= 0.5).astype(int)))
        history.append(
            {
                "epoch": ep,
                "loss": round(loss, 4),
                "train_acc": round(tr_acc, 4),
                "val_acc": round(val_acc, 4),
            }
        )

    weights = {"type": "numpy_ann", "W1": W1, "b1": b1, "W2": W2, "b2": b2}
    return weights, history


def _predict_numpy_ann(weights: dict[str, Any], X: np.ndarray) -> np.ndarray:
    z1 = X @ weights["W1"] + weights["b1"]
    a1 = np.maximum(0.0, z1)
    z2 = a1 @ weights["W2"] + weights["b2"]
    return (1.0 / (1.0 + np.exp(-np.clip(z2, -20, 20)))).ravel()


def _train_pytorch_ann(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_val: np.ndarray,
    y_val: np.ndarray,
    epochs: int = 25,
) -> tuple[dict[str, Any], list[dict[str, float]]]:
    torch.manual_seed(42)
    in_dim = X_train.shape[1]

    class StudyANN(nn.Module):
        def __init__(self, d: int):
            super().__init__()
            self.net = nn.Sequential(
                nn.Linear(d, 32),
                nn.ReLU(),
                nn.Dropout(0.15),
                nn.Linear(32, 16),
                nn.ReLU(),
                nn.Linear(16, 1),
            )

        def forward(self, x):
            return self.net(x)

    model = StudyANN(in_dim)
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    crit = nn.BCEWithLogitsLoss()

    Xt = torch.tensor(X_train, dtype=torch.float32)
    yt = torch.tensor(y_train.reshape(-1, 1), dtype=torch.float32)
    Xv = torch.tensor(X_val, dtype=torch.float32)

    history: list[dict[str, float]] = []
    for ep in range(1, epochs + 1):
        model.train()
        opt.zero_grad()
        logits = model(Xt)
        loss = crit(logits, yt)
        loss.backward()
        opt.step()

        model.eval()
        with torch.no_grad():
            tr_p = (torch.sigmoid(model(Xt)).numpy().ravel() >= 0.5).astype(int)
            va_p = (torch.sigmoid(model(Xv)).numpy().ravel() >= 0.5).astype(int)
        history.append(
            {
                "epoch": ep,
                "loss": round(float(loss.item()), 4),
                "train_acc": round(float(accuracy_score(y_train, tr_p)), 4),
                "val_acc": round(float(accuracy_score(y_val, va_p)), 4),
            }
        )

    state = {"type": "pytorch_ann", "in_dim": in_dim, "state_dict": model.state_dict()}
    return state, history


def train_models_for_notebook(
    db: Session,
    notebook_id: int,
    dataset_id: Optional[int] = None,
    epochs: int = 25,
    include_synthetic: bool = False,
) -> TrainingJob:
    q = db.query(DatasetRecord).filter(
        DatasetRecord.notebook_id == notebook_id,
        DatasetRecord.is_validated == True,  # noqa: E712
    )
    if dataset_id:
        q = q.filter(DatasetRecord.dataset_id == dataset_id)
    if not include_synthetic:
        q = q.filter(DatasetRecord.is_synthetic == False)  # noqa: E712
    records = q.all()

    if len(records) < 6 and not include_synthetic:
        # Retry including synthetic if real-only is too small
        records = (
            db.query(DatasetRecord)
            .filter(DatasetRecord.notebook_id == notebook_id, DatasetRecord.is_validated == True)  # noqa: E712
            .all()
        )

    job = TrainingJob(
        notebook_id=notebook_id,
        dataset_id=dataset_id,
        status="running",
        started_at=datetime.utcnow(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        train_idx, val_idx, test_idx, train_year_max = _chronological_split(records)

        texts = [f"{r.unit or ''} {r.topic or ''} {r.question or ''}" for r in records]
        y_all = np.asarray(
            [int(r.label_important) if r.label_important is not None else (1 if (r.frequency or 1) >= 2 or (r.marks or 5) >= 8 else 0) for r in records],
            dtype=np.int32,
        )
        # Ensure at least two classes in training set (fallback to median marks threshold)
        if len(set(y_all[train_idx].tolist())) < 2:
            marks_med = np.median([r.marks or 5 for r in records])
            y_all = np.asarray([1 if (r.marks or 5) >= marks_med else 0 for r in records], dtype=np.int32)
        if len(set(y_all[train_idx].tolist())) < 2:
            y_all = np.asarray([i % 2 for i in range(len(records))], dtype=np.int32)

        vectorizer = TfidfVectorizer(max_features=120, stop_words="english", ngram_range=(1, 2))
        X_txt_train = vectorizer.fit_transform([texts[i] for i in train_idx]).toarray().astype(np.float32)
        X_txt_val = vectorizer.transform([texts[i] for i in val_idx]).toarray().astype(np.float32)
        X_txt_test = vectorizer.transform([texts[i] for i in test_idx]).toarray().astype(np.float32)

        X_num = _extract_numeric_features(records)
        X_train = np.hstack([X_txt_train, X_num[train_idx]])
        X_val = np.hstack([X_txt_val, X_num[val_idx]])
        X_test = np.hstack([X_txt_test, X_num[test_idx]])

        y_train, y_val, y_test = y_all[train_idx], y_all[val_idx], y_all[test_idx]

        # Standardize features slightly for neural models
        mu = X_train.mean(axis=0, keepdims=True)
        sd = X_train.std(axis=0, keepdims=True) + 1e-6
        X_train_s = (X_train - mu) / sd
        X_val_s = (X_val - mu) / sd
        X_test_s = (X_test - mu) / sd

        candidates: dict[str, Any] = {
            "logistic_regression": LogisticRegression(max_iter=500, random_state=42),
            "random_forest": RandomForestClassifier(n_estimators=120, max_depth=6, random_state=42),
            "sklearn_mlp": MLPClassifier(hidden_layer_sizes=(32, 16), max_iter=200, random_state=42),
        }
        if HAS_XGB:
            candidates["xgboost"] = XGBClassifier(
                n_estimators=80, max_depth=4, learning_rate=0.08, eval_metric="logloss", random_state=42
            )

        existing_versions = db.query(ModelVersion).filter(ModelVersion.notebook_id == notebook_id).count()
        next_ver = existing_versions + 1

        results: dict[str, dict[str, Any]] = {}
        saved_models: list[ModelVersion] = []
        ts = int(time.time())

        for algo, clf in candidates.items():
            clf.fit(X_train_s if algo in ("logistic_regression", "sklearn_mlp") else X_train, y_train)
            Xv = X_val_s if algo in ("logistic_regression", "sklearn_mlp") else X_val
            Xt = X_test_s if algo in ("logistic_regression", "sklearn_mlp") else X_test
            val_m = _safe_metrics(y_val, clf.predict(Xv))
            test_m = _safe_metrics(y_test, clf.predict(Xt))

            artifact_path = settings.MODEL_DIR / f"nb{notebook_id}_{algo}_v{next_ver}_{ts}.joblib"
            joblib.dump(
                {
                    "algorithm": algo,
                    "model": clf,
                    "vectorizer": vectorizer,
                    "mu": mu,
                    "sd": sd,
                    "scaled": algo in ("logistic_regression", "sklearn_mlp"),
                },
                artifact_path,
            )
            results[algo] = {"val": val_m, "test": test_m, "artifact_path": str(artifact_path)}

            mv = ModelVersion(
                notebook_id=notebook_id,
                model_name=f"{algo} v{next_ver}",
                algorithm=algo,
                version=next_ver,
                artifact_path=str(artifact_path),
                train_year_max=train_year_max,
                val_accuracy=val_m["accuracy"],
                val_precision=val_m["precision"],
                val_recall=val_m["recall"],
                val_f1=val_m["f1"],
                test_accuracy=test_m["accuracy"],
                test_f1=test_m["f1"],
                is_active=False,
                history_json=json.dumps([]),
            )
            db.add(mv)
            saved_models.append(mv)

        # Train PyTorch ANN (if installed) or NumPy ANN fallback with real epoch history
        if HAS_TORCH:
            ann_obj, history = _train_pytorch_ann(X_train_s, y_train, X_val_s, y_val, epochs=epochs)
            algo_name = "pytorch_ann"
            artifact_path = settings.MODEL_DIR / f"nb{notebook_id}_pytorch_ann_v{next_ver}_{ts}.pt"
            torch.save({"state": ann_obj, "vectorizer_vocab": vectorizer.vocabulary_, "idf": vectorizer.idf_, "mu": mu, "sd": sd}, artifact_path)
            # Also save a joblib wrapper for unified inference
            joblib.dump({"algorithm": algo_name, "ann": ann_obj, "vectorizer": vectorizer, "mu": mu, "sd": sd, "scaled": True}, str(artifact_path) + ".joblib")
            # Evaluate
            class _EvalNet(nn.Module):
                def __init__(self, d):
                    super().__init__()
                    self.net = nn.Sequential(nn.Linear(d, 32), nn.ReLU(), nn.Dropout(0.15), nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1))
                def forward(self, x):
                    return self.net(x)
            net = _EvalNet(ann_obj["in_dim"])
            net.load_state_dict(ann_obj["state_dict"])
            net.eval()
            with torch.no_grad():
                vp = (torch.sigmoid(net(torch.tensor(X_val_s, dtype=torch.float32))).numpy().ravel() >= 0.5).astype(int)
                tp = (torch.sigmoid(net(torch.tensor(X_test_s, dtype=torch.float32))).numpy().ravel() >= 0.5).astype(int)
        else:
            ann_obj, history = _train_numpy_ann(X_train_s, y_train, X_val_s, y_val, epochs=epochs)
            algo_name = "ann_mlp_numpy"
            artifact_path = settings.MODEL_DIR / f"nb{notebook_id}_ann_mlp_v{next_ver}_{ts}.joblib"
            joblib.dump({"algorithm": algo_name, "ann": ann_obj, "vectorizer": vectorizer, "mu": mu, "sd": sd, "scaled": True}, artifact_path)
            vp = (_predict_numpy_ann(ann_obj, X_val_s) >= 0.5).astype(int)
            tp = (_predict_numpy_ann(ann_obj, X_test_s) >= 0.5).astype(int)

        val_m = _safe_metrics(y_val, vp)
        test_m = _safe_metrics(y_test, tp)
        results[algo_name] = {"val": val_m, "test": test_m, "history": history, "artifact_path": str(artifact_path)}

        mv_ann = ModelVersion(
            notebook_id=notebook_id,
            model_name=f"{algo_name} v{next_ver}",
            algorithm=algo_name,
            version=next_ver,
            artifact_path=str(artifact_path),
            train_year_max=train_year_max,
            val_accuracy=val_m["accuracy"],
            val_precision=val_m["precision"],
            val_recall=val_m["recall"],
            val_f1=val_m["f1"],
            test_accuracy=test_m["accuracy"],
            test_f1=test_m["f1"],
            is_active=False,
            history_json=json.dumps(history),
        )
        db.add(mv_ann)
        saved_models.append(mv_ann)
        db.flush()

        # Select best by validation F1 (then accuracy)
        best_mv = max(saved_models, key=lambda m: (m.val_f1, m.val_accuracy))
        current_active = (
            db.query(ModelVersion)
            .filter(ModelVersion.notebook_id == notebook_id, ModelVersion.is_active == True)  # noqa: E712
            .first()
        )
        # Deploy only if no active model or validation F1 improves / ties with higher accuracy
        deployed = False
        if not current_active or (best_mv.val_f1, best_mv.val_accuracy) >= (current_active.val_f1, current_active.val_accuracy):
            if current_active:
                current_active.is_active = False
            best_mv.is_active = True
            deployed = True

        job.status = "completed"
        job.best_model_name = best_mv.model_name
        job.best_f1 = best_mv.val_f1
        job.split_summary_json = json.dumps(
            {
                "total_records": len(records),
                "train_size": len(train_idx),
                "val_size": len(val_idx),
                "test_size": len(test_idx),
                "train_year_max": train_year_max,
                "deployed_new_best": deployed,
                "torch_used": HAS_TORCH,
                "xgboost_used": HAS_XGB,
            }
        )
        job.metrics_json = json.dumps(results)
        job.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(job)
        return job

    except Exception as exc:
        job.status = "failed"
        job.error_message = str(exc)
        job.finished_at = datetime.utcnow()
        db.commit()
        db.refresh(job)
        return job


def score_records_with_model(model_version: Optional[ModelVersion], records: list[DatasetRecord]) -> list[float]:
    if not model_version or not records:
        return [0.5] * len(records)
    path = Path(model_version.artifact_path)
    load_path = Path(str(path) + ".joblib") if path.suffix == ".pt" else path
    if not load_path.exists():
        return [0.5] * len(records)
    bundle = joblib.load(load_path)
    vectorizer = bundle["vectorizer"]
    texts = [f"{r.unit or ''} {r.topic or ''} {r.question or ''}" for r in records]
    X_txt = vectorizer.transform(texts).toarray().astype(np.float32)
    X_num = _extract_numeric_features(records)
    X = np.hstack([X_txt, X_num])
    if bundle.get("scaled"):
        X = (X - bundle["mu"]) / bundle["sd"]
    if "model" in bundle:
        clf = bundle["model"]
        if hasattr(clf, "predict_proba"):
            return [float(p) for p in clf.predict_proba(X)[:, 1]]
        return [float(p) for p in clf.predict(X)]
    ann = bundle.get("ann")
    if ann and ann.get("type") == "numpy_ann":
        return [float(p) for p in _predict_numpy_ann(ann, X)]
    return [0.5] * len(records)
