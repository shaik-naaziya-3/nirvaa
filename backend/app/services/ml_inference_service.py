from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

from app.core.config import get_settings
from ml.schemas import CLASS_LABELS, FEATURE_NAMES


@dataclass
class MlInferenceResult:
    ml_risk_score: Optional[float]
    ml_prediction: str
    model_confidence: float
    model_version: str
    feature_contributions: List[Dict[str, Any]]
    available: bool


class MLInferenceService:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: Any = None
        self._metadata: Dict[str, Any] = {}
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            settings = get_settings()
            model_path = Path(settings.ML_MODEL_PATH)
            meta_path = Path(settings.ML_METADATA_PATH)
            try:
                if model_path.exists():
                    self._model = joblib.load(model_path)
                if meta_path.exists():
                    self._metadata = json.loads(meta_path.read_text(encoding="utf-8"))
            except Exception:
                self._model = None
                self._metadata = {}
            finally:
                self._loaded = True

    def reload(self) -> None:
        with self._lock:
            self._loaded = False
            self._model = None
            self._metadata = {}
        self._ensure_loaded()

    def get_model_info(self) -> Dict[str, Any]:
        self._ensure_loaded()
        return {
            "available": self._model is not None,
            "model_version": self._metadata.get("model_version", "unavailable"),
            "algorithm": self._metadata.get("algorithm", "RandomForestClassifier"),
            "dataset_type": self._metadata.get("dataset_type", "synthetic_mobility_safety_scenarios"),
            "evaluation_disclaimer": self._metadata.get(
                "evaluation_disclaimer",
                "Evaluated on synthetic scenarios; does not represent proven real-world effectiveness.",
            ),
            "metrics": self._metadata.get("metrics", {}),
            "feature_importances": self._metadata.get("feature_importances", {}),
            "feature_names": FEATURE_NAMES,
        }

    def predict(
        self,
        features: Dict[str, float],
        gps_reliability: float,
        allow_ml: bool = True,
    ) -> MlInferenceResult:
        if not allow_ml:
            return MlInferenceResult(
                ml_risk_score=None,
                ml_prediction="OPTED_OUT",
                model_confidence=0.0,
                model_version="opted_out",
                feature_contributions=[],
                available=False,
            )

        self._ensure_loaded()
        if self._model is None:
            return MlInferenceResult(
                ml_risk_score=None,
                ml_prediction="UNAVAILABLE",
                model_confidence=round(0.25 * gps_reliability, 4),
                model_version="unavailable",
                feature_contributions=[],
                available=False,
            )

        try:
            row = {name: float(features.get(name, 0.0)) for name in FEATURE_NAMES}
            df = pd.DataFrame([row], columns=FEATURE_NAMES)
            probs = self._model.predict_proba(df)[0]
            classes = list(self._model.classes_)

            prob_map = {int(c): float(p) for c, p in zip(classes, probs)}
            p_mod = prob_map.get(1, 0.0)
            p_high = prob_map.get(2, 0.0)
            pred_cls = int(classes[int(np.argmax(probs))])

            ml_risk_score = round(min(100.0, max(0.0, p_mod * 50.0 + p_high * 100.0)), 2)
            raw_conf = float(np.max(probs))
            # Unreliable or missing GPS explicitly reduces reported confidence
            adjusted_conf = round(raw_conf * (0.35 + 0.65 * gps_reliability), 4)

            importances = getattr(self._model, "feature_importances_", None)
            contributions: List[Dict[str, Any]] = []
            if importances is not None:
                for fname, imp in sorted(
                    zip(FEATURE_NAMES, importances), key=lambda x: x[1], reverse=True
                )[:6]:
                    contributions.append({
                        "feature": fname,
                        "importance": round(float(imp), 4),
                        "value": round(float(row[fname]), 3),
                    })

            return MlInferenceResult(
                ml_risk_score=ml_risk_score,
                ml_prediction=CLASS_LABELS.get(pred_cls, "MODERATE_RISK"),
                model_confidence=adjusted_conf,
                model_version=str(self._metadata.get("model_version", "rf_nirvaa_v1")),
                feature_contributions=contributions,
                available=True,
            )
        except Exception:
            return MlInferenceResult(
                ml_risk_score=None,
                ml_prediction="UNAVAILABLE",
                model_confidence=0.0,
                model_version="error_fallback",
                feature_contributions=[],
                available=False,
            )


ml_inference_service = MLInferenceService()
