from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

from ml.schemas import CLASS_LABELS
from ml.train import generate_synthetic_safety_dataset


def evaluate_saved_model(
    model_path: Path, n_samples: int = 3600, random_state: int = 42
) -> Dict[str, Any]:
    clf = joblib.load(model_path)
    X, y = generate_synthetic_safety_dataset(n_samples=n_samples, random_state=random_state)
    _, X_test, _, y_test = train_test_split(
        X, y, test_size=0.25, random_state=random_state, stratify=y
    )
    y_pred = clf.predict(X_test)
    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision_macro": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "recall_macro": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "f1_macro": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=[0, 1, 2]).tolist(),
        "class_labels": CLASS_LABELS,
        "test_samples": int(len(y_test)),
        "false_positive_high_risk": int(np.sum((y_test != 2) & (y_pred == 2))),
        "false_negative_high_risk": int(np.sum((y_test == 2) & (y_pred != 2))),
    }


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    result = evaluate_saved_model(base / "artifacts" / "models" / "rf_risk_model.joblib")
    print(json.dumps(result, indent=2))
