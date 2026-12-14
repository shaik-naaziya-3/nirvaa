from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split

from ml.schemas import CLASS_LABELS, FEATURE_NAMES


def generate_synthetic_safety_dataset(
    n_samples: int = 3600, random_state: int = 42
) -> Tuple[pd.DataFrame, np.ndarray]:
    """
    Generate a reproducible synthetic mobility safety dataset aligned with NIRVAA scenarios:
    - Normal travel & meetup stops
    - GPS signal loss / poor accuracy WITHOUT danger (teaches model not to equate missing GPS with danger)
    - Route deviation
    - Unexpected prolonged stops during TRAVEL/RETURN
    - Missed check-ins & overdue stage confirmations
    - Multi-factor high-risk anomalies
    """
    rng = np.random.default_rng(random_state)
    rows = []
    labels = []

    per_bucket = n_samples // 6

    # 1. Normal rides & normal meetup dwell (SAFE = 0)
    for _ in range(per_bucket):
        stage = float(rng.choice([0, 1, 2, 3], p=[0.4, 0.15, 0.25, 0.2]))
        stop_dur = rng.uniform(0, 520) if stage == 2 else rng.uniform(0, 145)
        rows.append({
            "route_deviation_m": float(rng.uniform(0, 165)),
            "stop_duration_s": float(stop_dur),
            "missed_checkins_count": 0.0,
            "duration_deviation_ratio": float(rng.uniform(0.3, 1.24)),
            "speed_mps": float(rng.uniform(0.0, 2.0) if stage in (1, 2) else rng.uniform(4.0, 16.0)),
            "speed_delta_mps": float(rng.uniform(0.0, 3.8)),
            "heading_change_deg": float(rng.uniform(0.0, 45.0)),
            "gps_accuracy_m": float(rng.uniform(4.0, 35.0)),
            "gps_available": 1.0,
            "signal_loss_duration_s": 0.0,
            "journey_stage_code": stage,
            "confirmation_pending": float(rng.choice([0.0, 1.0], p=[0.7, 0.3])),
            "confirmation_overdue": 0.0,
        })
        labels.append(0)

    # 2. Unreliable or missing GPS during otherwise normal behavior (SAFE = 0)
    # Explicitly ensures missing GPS reduces confidence rather than inflating danger.
    for _ in range(per_bucket):
        gps_avail = float(rng.choice([0.0, 1.0], p=[0.6, 0.4]))
        rows.append({
            "route_deviation_m": float(rng.uniform(0, 130)),
            "stop_duration_s": float(rng.uniform(0, 120)),
            "missed_checkins_count": 0.0,
            "duration_deviation_ratio": float(rng.uniform(0.4, 1.2)),
            "speed_mps": float(rng.uniform(0.0, 12.0)),
            "speed_delta_mps": float(rng.uniform(0.0, 3.5)),
            "heading_change_deg": float(rng.uniform(0.0, 40.0)),
            "gps_accuracy_m": float(rng.uniform(120.0, 800.0) if gps_avail else 999.0),
            "gps_available": gps_avail,
            "signal_loss_duration_s": float(rng.uniform(30.0, 300.0) if not gps_avail else 0.0),
            "journey_stage_code": float(rng.choice([0, 1, 2, 3])),
            "confirmation_pending": float(rng.choice([0.0, 1.0], p=[0.65, 0.35])),
            "confirmation_overdue": 0.0,
        })
        labels.append(0)

    # 3. Moderate route deviation or moderate unexpected stop (MODERATE_RISK = 1)
    for _ in range(per_bucket):
        mode = rng.choice(["dev", "stop", "duration"])
        dev = float(rng.uniform(135, 480) if mode == "dev" else rng.uniform(20, 175))
        stop = float(rng.uniform(130, 390) if mode == "stop" else rng.uniform(0, 135))
        dur = float(rng.uniform(1.15, 1.65) if mode == "duration" else rng.uniform(0.6, 1.3))
        rows.append({
            "route_deviation_m": dev,
            "stop_duration_s": stop,
            "missed_checkins_count": float(rng.choice([0.0, 1.0], p=[0.75, 0.25])),
            "duration_deviation_ratio": dur,
            "speed_mps": float(rng.uniform(0.0, 1.5) if mode == "stop" else rng.uniform(4.0, 18.0)),
            "speed_delta_mps": float(rng.uniform(1.2, 7.0)),
            "heading_change_deg": float(rng.uniform(20.0, 100.0)),
            "gps_accuracy_m": float(rng.uniform(5.0, 40.0)),
            "gps_available": 1.0,
            "signal_loss_duration_s": 0.0,
            "journey_stage_code": float(rng.choice([0, 3])),
            "confirmation_pending": 1.0,
            "confirmation_overdue": float(rng.choice([0.0, 1.0], p=[0.7, 0.3])),
        })
        labels.append(1)

    # 4. Missed check-in / overdue confirmation with mild movement anomaly (MODERATE_RISK = 1)
    for _ in range(per_bucket):
        rows.append({
            "route_deviation_m": float(rng.uniform(50, 320)),
            "stop_duration_s": float(rng.uniform(50, 320)),
            "missed_checkins_count": float(rng.choice([0.0, 1.0], p=[0.2, 0.8])),
            "duration_deviation_ratio": float(rng.uniform(1.02, 1.55)),
            "speed_mps": float(rng.uniform(0.0, 10.0)),
            "speed_delta_mps": float(rng.uniform(0.5, 5.5)),
            "heading_change_deg": float(rng.uniform(10.0, 80.0)),
            "gps_accuracy_m": float(rng.uniform(5.0, 45.0)),
            "gps_available": 1.0,
            "signal_loss_duration_s": float(rng.uniform(0.0, 30.0)),
            "journey_stage_code": float(rng.choice([0, 1, 2, 3])),
            "confirmation_pending": 1.0,
            "confirmation_overdue": 1.0,
        })
        labels.append(1)

    # 5. Severe route deviation + erratic turns (HIGH_RISK = 2)
    for _ in range(per_bucket):
        rows.append({
            "route_deviation_m": float(rng.uniform(380, 1800)),
            "stop_duration_s": float(rng.uniform(30, 450)),
            "missed_checkins_count": float(rng.choice([0.0, 1.0, 2.0], p=[0.25, 0.45, 0.3])),
            "duration_deviation_ratio": float(rng.uniform(1.12, 2.2)),
            "speed_mps": float(rng.uniform(0.5, 22.0)),
            "speed_delta_mps": float(rng.uniform(3.5, 14.0)),
            "heading_change_deg": float(rng.uniform(65.0, 175.0)),
            "gps_accuracy_m": float(rng.uniform(5.0, 45.0)),
            "gps_available": 1.0,
            "signal_loss_duration_s": 0.0,
            "journey_stage_code": float(rng.choice([0, 3])),
            "confirmation_pending": 1.0,
            "confirmation_overdue": float(rng.choice([0.0, 1.0], p=[0.35, 0.65])),
        })
        labels.append(2)

    # 6. Prolonged unexpected stop + missed check-ins (HIGH_RISK = 2)
    remaining = n_samples - len(rows)
    for _ in range(remaining):
        rows.append({
            "route_deviation_m": float(rng.uniform(180, 1200)),
            "stop_duration_s": float(rng.uniform(360, 1200)),
            "missed_checkins_count": float(rng.choice([1.0, 2.0, 3.0], p=[0.35, 0.45, 0.2])),
            "duration_deviation_ratio": float(rng.uniform(1.35, 2.5)),
            "speed_mps": float(rng.uniform(0.0, 0.6)),
            "speed_delta_mps": float(rng.uniform(3.0, 12.0)),
            "heading_change_deg": float(rng.uniform(20.0, 150.0)),
            "gps_accuracy_m": float(rng.uniform(4.0, 35.0)),
            "gps_available": 1.0,
            "signal_loss_duration_s": 0.0,
            "journey_stage_code": float(rng.choice([0, 3])),
            "confirmation_pending": 1.0,
            "confirmation_overdue": 1.0,
        })
        labels.append(2)

    df = pd.DataFrame(rows, columns=FEATURE_NAMES)
    y = np.array(labels, dtype=int)

    # Introduce realistic 4% boundary ambiguity / measurement jitter so evaluation reflects
    # real-world class overlap rather than trivially separable synthetic rules.
    n_flip = max(1, int(0.04 * len(y)))
    flip_idx = rng.choice(len(y), size=n_flip, replace=False)
    for idx in flip_idx:
        if y[idx] == 0:
            y[idx] = 1
        elif y[idx] == 2:
            y[idx] = 1
        else:
            y[idx] = int(rng.choice([0, 2]))

    return df, y


def train_and_save_model(
    model_path: Path,
    metadata_path: Path,
    n_samples: int = 3600,
    random_state: int = 42,
) -> Dict[str, Any]:
    X, y = generate_synthetic_safety_dataset(n_samples=n_samples, random_state=random_state)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=random_state, stratify=y
    )

    clf = RandomForestClassifier(
        n_estimators=160,
        max_depth=12,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    rec = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1, 2]).tolist()
    report = classification_report(
        y_test,
        y_pred,
        labels=[0, 1, 2],
        target_names=[CLASS_LABELS[0], CLASS_LABELS[1], CLASS_LABELS[2]],
        output_dict=True,
        zero_division=0,
    )

    # Compute High-Risk false positive & false negative rates on test set
    y_test_hr = (y_test == 2)
    y_pred_hr = (y_pred == 2)
    tp_hr = int(np.sum(y_test_hr & y_pred_hr))
    fp_hr = int(np.sum(~y_test_hr & y_pred_hr))
    fn_hr = int(np.sum(y_test_hr & ~y_pred_hr))
    tn_hr = int(np.sum(~y_test_hr & ~y_pred_hr))
    fpr_hr = float(fp_hr / max(fp_hr + tn_hr, 1))
    fnr_hr = float(fn_hr / max(fn_hr + tp_hr, 1))

    feature_importances = {
        name: round(float(imp), 4)
        for name, imp in sorted(
            zip(FEATURE_NAMES, clf.feature_importances_),
            key=lambda item: item[1],
            reverse=True,
        )
    }

    model_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)

    model_version = f"rf_nirvaa_v1_{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    joblib.dump(clf, model_path)

    metadata: Dict[str, Any] = {
        "model_version": model_version,
        "algorithm": "RandomForestClassifier",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset_type": "synthetic_mobility_safety_scenarios",
        "evaluation_disclaimer": (
            "Metrics are computed on a held-out split of reproducible synthetic safety "
            "scenarios (random_state=42) and do not represent proven real-world field effectiveness."
        ),
        "n_total_samples": int(len(X)),
        "n_train_samples": int(len(X_train)),
        "n_test_samples": int(len(X_test)),
        "feature_names": FEATURE_NAMES,
        "class_labels": CLASS_LABELS,
        "metrics": {
            "accuracy": round(acc, 4),
            "precision_macro": round(prec, 4),
            "recall_macro": round(rec, 4),
            "f1_macro": round(f1, 4),
            "high_risk_false_positive_rate": round(fpr_hr, 4),
            "high_risk_false_negative_rate": round(fnr_hr, 4),
            "confusion_matrix": cm,
            "classification_report": report,
        },
        "feature_importances": feature_importances,
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    meta = train_and_save_model(
        model_path=base / "artifacts" / "models" / "rf_risk_model.joblib",
        metadata_path=base / "artifacts" / "models" / "rf_risk_metadata.json",
    )
    print(json.dumps(meta["metrics"], indent=2))
