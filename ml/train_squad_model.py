from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from datasets import load_dataset
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.neural_network import MLPClassifier

try:
    from xgboost import XGBClassifier
    HAS_XGB = True
except Exception:
    HAS_XGB = False

OUTPUT_DIR = Path(__file__).resolve().parent / "models" / "squad"
SAMPLE_CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "sample" / "squad_study_sample.csv"

ANALYTICAL_WORDS = ("why", "how", "explain", "describe", "compare", "difference", "what causes", "purpose")


def build_dataframe(split_ds, max_rows: int) -> pd.DataFrame:
    rows = []
    limit = min(len(split_ds), max_rows)
    for i in range(limit):
        item = split_ds[i]
        question = str(item["question"]).strip()
        context = str(item["context"]).strip()
        title = str(item.get("title", "General")).replace("_", " ")
        answers = item.get("answers", {})
        ans_texts = answers.get("text", []) if isinstance(answers, dict) else []
        answer = str(ans_texts[0]).strip() if ans_texts else ""

        q_lower = question.lower()
        ans_words = len(answer.split())
        is_analytical = int(any(q_lower.startswith(w) or f" {w} " in q_lower for w in ANALYTICAL_WORDS) or ans_words >= 4)
        difficulty = "hard" if ans_words >= 7 else ("medium" if is_analytical else "easy")
        marks = 10 if difficulty == "hard" else (5 if difficulty == "medium" else 2)

        rows.append(
            {
                "subject": "General Knowledge (SQuAD)",
                "unit": title[:60],
                "topic": title[:80],
                "question": question,
                "context": context[:600],
                "answer": answer,
                "marks": marks,
                "exam_year": 2024,
                "difficulty": difficulty,
                "label_analytical": is_analytical,
            }
        )
    return pd.DataFrame(rows)


def numeric_features(df: pd.DataFrame) -> np.ndarray:
    feats = []
    for q in df["question"].astype(str):
        ql = q.lower()
        feats.append(
            [
                len(q) / 100.0,
                len(q.split()) / 20.0,
                1.0 if ql.startswith("what") else 0.0,
                1.0 if ql.startswith("who") else 0.0,
                1.0 if ql.startswith("when") else 0.0,
                1.0 if ql.startswith("where") else 0.0,
                1.0 if ql.startswith("why") else 0.0,
                1.0 if ql.startswith("how") else 0.0,
                1.0 if re.search(r"\d", q) else 0.0,
            ]
        )
    return np.asarray(feats, dtype=np.float32)


def eval_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--train-size", type=int, default=4000)
    parser.add_argument("--val-size", type=int, default=1000)
    args = parser.parse_args()

    print("Loading dataset: rajpurkar/squad ...")
    ds = load_dataset("rajpurkar/squad")
    print(f"Loaded SQuAD -> train: {len(ds['train'])}, validation: {len(ds['validation'])}")

    train_df = build_dataframe(ds["train"], args.train_size)
    val_df = build_dataframe(ds["validation"], args.val_size)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    SAMPLE_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Save a compact StudyMind-compatible CSV sample
    sample_cols = ["subject", "unit", "topic", "question", "answer", "marks", "exam_year", "difficulty"]
    val_df[sample_cols].head(100).to_csv(SAMPLE_CSV_PATH, index=False)
    print(f"Exported StudyMind-compatible sample CSV (100 rows) to: {SAMPLE_CSV_PATH}")

    print("\n=== Target Distribution (label_analytical) ===")
    print("Train:", train_df["label_analytical"].value_counts().to_dict())
    print("Val:  ", val_df["label_analytical"].value_counts().to_dict())

    vec = TfidfVectorizer(max_features=1500, stop_words="english", ngram_range=(1, 2))
    X_tr_txt = vec.fit_transform(train_df["question"]).toarray().astype(np.float32)
    X_va_txt = vec.transform(val_df["question"]).toarray().astype(np.float32)

    X_train = np.hstack([X_tr_txt, numeric_features(train_df)])
    X_val = np.hstack([X_va_txt, numeric_features(val_df)])
    y_train = train_df["label_analytical"].values.astype(np.int32)
    y_val = val_df["label_analytical"].values.astype(np.int32)

    candidates = {
        "logistic_regression": LogisticRegression(max_iter=500, random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=150, max_depth=12, random_state=42, n_jobs=-1),
        "sklearn_mlp": MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=25, early_stopping=True, random_state=42),
    }
    if HAS_XGB:
        candidates["xgboost"] = XGBClassifier(
            n_estimators=120, max_depth=5, learning_rate=0.1, eval_metric="logloss", random_state=42
        )

    best_name = None
    best_f1 = -1.0
    best_model = None
    report: dict[str, dict] = {}

    print("\n=== Training & Evaluating Models (No Local LLMs) ===")
    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        preds = clf.predict(X_val)
        m = eval_metrics(y_val, preds)
        report[name] = m
        print(
            f"  {name:20s} | Val Acc: {m['accuracy']:.4f} | "
            f"Precision: {m['precision']:.4f} | Recall: {m['recall']:.4f} | F1: {m['f1']:.4f}"
        )
        if m["f1"] > best_f1:
            best_f1 = m["f1"]
            best_name = name
            best_model = clf

    model_path = OUTPUT_DIR / "best_squad_classifier.joblib"
    joblib.dump(
        {"model_name": best_name, "model": best_model, "vectorizer": vec, "metrics": report[best_name]},
        model_path,
    )
    metrics_path = OUTPUT_DIR / "metrics.json"
    metrics_path.write_text(json.dumps({"best_model": best_name, "train_size": len(train_df), "val_size": len(val_df), "models": report}, indent=2), encoding="utf-8")

    print(f"\nSaved best model ({best_name}, F1={best_f1:.4f}) to: {model_path}")
    print(f"Saved metrics report to: {metrics_path}")


if __name__ == "__main__":
    main()
