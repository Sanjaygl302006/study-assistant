from __future__ import annotations

import json
from pathlib import Path

import joblib
import kagglehub
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

DATASET_ID = "spscientist/students-performance-in-exams"
FEATURE_COLS = [
    "gender",
    "race/ethnicity",
    "parental level of education",
    "lunch",
    "test preparation course",
]
TARGET_COLS = ["math score", "reading score", "writing score", "average_score"]

OUTPUT_DIR = Path(__file__).resolve().parent / "models"


def find_csv(dataset_path: str) -> Path:
    root = Path(dataset_path)
    csv_files = list(root.rglob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {root}")
    for path in csv_files:
        if "studentsperformance" in path.name.lower():
            return path
    return csv_files[0]


def build_candidates() -> dict[str, object]:
    return {
        "LinearRegression": LinearRegression(),
        "Ridge": Ridge(alpha=1.0),
        "RandomForest": RandomForestRegressor(
            n_estimators=200, max_depth=8, random_state=42
        ),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=150, learning_rate=0.05, max_depth=3, random_state=42
        ),
    }


def make_pipeline(model: object) -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                FEATURE_COLS,
            )
        ]
    )
    return Pipeline(steps=[("preprocessor", preprocessor), ("model", model)])


def main() -> None:
    print(f"Downloading dataset: {DATASET_ID}")
    dataset_path = kagglehub.dataset_download(DATASET_ID)
    print("Path to dataset files:", dataset_path)

    csv_path = find_csv(dataset_path)
    print(f"Loading CSV: {csv_path}")
    df = pd.read_csv(csv_path)

    df["average_score"] = df[["math score", "reading score", "writing score"]].mean(
        axis=1
    )

    print("\n=== Dataset Summary ===")
    print(f"Rows: {len(df)}, Columns: {len(df.columns)}")
    print("Missing values:", df.isna().sum().to_dict())
    print("\nTarget statistics:")
    print(df[TARGET_COLS].describe().round(2).to_string())

    X = df[FEATURE_COLS]
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    cv = KFold(n_splits=5, shuffle=True, random_state=42)
    results: dict[str, dict] = {}

    for target in TARGET_COLS:
        y = df[target]
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )

        best_name = None
        best_cv_mae = float("inf")
        best_pipeline = None
        model_scores: dict[str, dict] = {}

        print(f"\n=== Training target: {target} ===")
        for name, estimator in build_candidates().items():
            pipe = make_pipeline(estimator)
            cv_mae = -cross_val_score(
                pipe, X_train, y_train, cv=cv, scoring="neg_mean_absolute_error"
            ).mean()

            pipe.fit(X_train, y_train)
            preds = pipe.predict(X_test)
            mae = float(mean_absolute_error(y_test, preds))
            rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
            r2 = float(r2_score(y_test, preds))

            model_scores[name] = {
                "cv_mae": round(float(cv_mae), 3),
                "test_mae": round(mae, 3),
                "test_rmse": round(rmse, 3),
                "test_r2": round(r2, 4),
            }
            print(
                f"  {name:18s} | CV MAE: {cv_mae:.3f} | "
                f"Test MAE: {mae:.3f} | Test RMSE: {rmse:.3f} | Test R2: {r2:.4f}"
            )

            if cv_mae < best_cv_mae:
                best_cv_mae = cv_mae
                best_name = name
                best_pipeline = pipe

        assert best_pipeline is not None and best_name is not None
        slug = target.replace(" ", "_")
        model_path = OUTPUT_DIR / f"{slug}_model.joblib"
        joblib.dump(best_pipeline, model_path)

        results[target] = {
            "best_model": best_name,
            "model_path": str(model_path),
            "metrics": model_scores[best_name],
            "all_models": model_scores,
        }
        print(f"  -> Saved best model ({best_name}) to {model_path}")

    metrics_path = OUTPUT_DIR / "metrics.json"
    metrics_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nSaved metrics report to {metrics_path}")

    # Quick sanity prediction using the saved average_score model
    sample = pd.DataFrame(
        [
            {
                "gender": "female",
                "race/ethnicity": "group C",
                "parental level of education": "bachelor's degree",
                "lunch": "standard",
                "test preparation course": "completed",
            }
        ]
    )
    avg_model = joblib.load(OUTPUT_DIR / "average_score_model.joblib")
    pred_avg = float(avg_model.predict(sample)[0])
    print(f"\nSample prediction (average_score): {pred_avg:.2f}")


if __name__ == "__main__":
    main()
