
"""
Trains the anomaly detection model on synthetic tourist data
and saves it as model.joblib in the same directory.

Run:
    python train_model.py
"""

import random
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import IsolationForest

from features import FEATURE_NAMES


# --------------------------------------------------
# Configuration
# --------------------------------------------------

random.seed(42)
np.random.seed(42)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "model.joblib"

N_NORMAL = 1900
N_ANOMALY = 100


# --------------------------------------------------
# Generate normal tourist behavior
# --------------------------------------------------

def normal_sample():

    avg_speed = max(0, np.random.normal(12, 8))
    max_speed = avg_speed + max(0, np.random.normal(8, 6))
    gap_minutes = max(0, np.random.normal(12, 8))
    path_std = max(0, np.random.normal(0.8, 0.5))

    zone_entries = np.random.choice(
        [0, 1],
        p=[0.95, 0.05]
    )

    return [
        avg_speed,
        max_speed,
        gap_minutes,
        path_std,
        float(zone_entries)
    ]


# --------------------------------------------------
# Generate anomalous tourist behavior
# --------------------------------------------------

def anomaly_sample():

    kind = random.choice([
        "inactivity",
        "speed_spoof",
        "route_deviation",
        "zone_pattern"
    ])

    if kind == "inactivity":

        avg_speed = max(0, np.random.normal(5, 4))
        max_speed = avg_speed + max(0, np.random.normal(3, 2))
        gap_minutes = np.random.uniform(90, 400)
        path_std = max(0, np.random.normal(0.5, 0.3))
        zone_entries = np.random.choice([0, 1])

    elif kind == "speed_spoof":

        avg_speed = np.random.uniform(150, 600)
        max_speed = avg_speed + np.random.uniform(50, 300)
        gap_minutes = max(0, np.random.normal(10, 5))
        path_std = np.random.uniform(5, 20)
        zone_entries = np.random.choice([0, 1])

    elif kind == "route_deviation":

        avg_speed = max(0, np.random.normal(20, 10))
        max_speed = avg_speed + max(0, np.random.normal(15, 8))
        gap_minutes = max(0, np.random.normal(15, 10))
        path_std = np.random.uniform(8, 30)
        zone_entries = np.random.choice([0, 1, 2])

    else:

        avg_speed = max(0, np.random.normal(12, 6))
        max_speed = avg_speed + max(0, np.random.normal(8, 5))
        gap_minutes = max(0, np.random.normal(12, 6))
        path_std = max(0, np.random.normal(1.5, 1))
        zone_entries = np.random.uniform(4, 10)

    return [
        avg_speed,
        max_speed,
        gap_minutes,
        path_std,
        float(zone_entries)
    ]


# --------------------------------------------------
# Build training dataset
# --------------------------------------------------

def build_dataset(
    n_normal=N_NORMAL,
    n_anomaly=N_ANOMALY
):

    X = (
        [normal_sample() for _ in range(n_normal)]
        +
        [anomaly_sample() for _ in range(n_anomaly)]
    )

    X = np.asarray(X, dtype=np.float64)

    expected_features = len(FEATURE_NAMES)

    if X.ndim != 2 or X.shape[1] != expected_features:
        raise ValueError(
            f"Feature mismatch: expected {expected_features}, "
            f"received shape {X.shape}"
        )

    np.random.shuffle(X)

    return X


# --------------------------------------------------
# Train and save model
# --------------------------------------------------

def main():

    print("=" * 60)
    print("TOURIST SAFETY ANOMALY MODEL TRAINING")
    print("=" * 60)

    print(f"Python-compatible sklearn version: {sklearn.__version__}")
    print(f"NumPy version: {np.__version__}")

    X = build_dataset()

    contamination = N_ANOMALY / (N_NORMAL + N_ANOMALY)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=42,
        n_jobs=-1
    )

    print("\nTraining model...")

    model.fit(X)

    # Save model next to this training script.
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, MODEL_PATH, compress=3)

    print("\nModel saved successfully!")
    print(f"Model location: {MODEL_PATH}")

    # --------------------------------------------------
    # Verify saved model can be loaded
    # --------------------------------------------------

    print("\nVerifying saved model...")

    loaded_model = joblib.load(MODEL_PATH)

    if not isinstance(loaded_model, IsolationForest):
        raise TypeError("Saved model is not an IsolationForest model.")

    if loaded_model.n_features_in_ != len(FEATURE_NAMES):
        raise ValueError("Saved model feature count does not match.")

    print("Model loading verification successful!")

    # --------------------------------------------------
    # Test sample predictions
    # --------------------------------------------------

    checks = {

        "Ordinary sightseeing":
            [10, 15, 8, 0.6, 0],

        "Gone dark 3 hours":
            [4, 6, 180, 0.4, 0],

        "GPS teleport":
            [300, 450, 5, 10, 0],

        "Wandering off itinerary":
            [18, 25, 12, 20, 1],

        "Repeated risk-zone entries":
            [10, 14, 10, 1.2, 6]
    }

    print("\nMODEL PREDICTION RESULTS")
    print("-" * 60)

    for label, features in checks.items():

        prediction = loaded_model.predict([features])[0]

        score = loaded_model.decision_function([features])[0]

        result = "ANOMALY" if prediction == -1 else "NORMAL"

        print(
            f"{label:35s} -> "
            f"{result:8s} "
            f"(score={score:+.3f})"
        )

    print("-" * 60)
    print(f"Training samples: {len(X)}")
    print(f"Feature names: {FEATURE_NAMES}")
    print("TRAINING COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    main()
