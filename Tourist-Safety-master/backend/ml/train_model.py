
"""
Loads and validates the tourist anomaly detection model.
"""

from pathlib import Path

import joblib
import sklearn
from sklearn.ensemble import IsolationForest

from .features import build_features, FEATURE_NAMES

MODEL_PATH = Path(__file__).resolve().parent / "model.joblib"


def load_model():

    if not MODEL_PATH.exists():
        raise RuntimeError(
            f"Model file missing: {MODEL_PATH}. "
            "Run python ml/train_model.py from backend."
        )

    try:
        model = joblib.load(MODEL_PATH)
    except Exception as exc:
        raise RuntimeError(
            "Unable to load anomaly model. "
            f"Installed scikit-learn: {sklearn.__version__}. "
            "Regenerate model.joblib using this exact version "
            "and commit the regenerated file."
        ) from exc

    if not isinstance(model, IsolationForest):
        raise TypeError("Expected an IsolationForest model.")

    if model.n_features_in_ != len(FEATURE_NAMES):
        raise ValueError(
            f"Expected {len(FEATURE_NAMES)} features, "
            f"found {model.n_features_in_}."
        )

    return model


_model = load_model()


def score(points: list[dict], now, zone_entries_24h: int):
    features = build_features(points, now, zone_entries_24h)

    prediction = _model.predict([features])[0]
    raw_score = float(_model.decision_function([features])[0])

    return prediction == -1, raw_score, features


__all__ = ["score", "FEATURE_NAMES"]
