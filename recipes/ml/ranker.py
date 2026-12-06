"""
Chargement et utilisation du modèle de classement des recettes.

Le modèle est chargé paresseusement : si l'artefact est absent, le moteur de
recommandation continue de fonctionner avec son score à règles (mode hybride
dégradé, sans erreur pour l'utilisateur).
"""

import json
from pathlib import Path

from .features import FEATURE_NAMES, feature_vector

ARTIFACT_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "recipe_ranker.pkl"
METADATA_PATH = ARTIFACT_DIR / "recipe_ranker.json"

_model = None
_metadata = {}
_loaded = False


def load_model():
    """Charge le modèle une seule fois par processus."""
    global _model, _metadata, _loaded

    if _loaded:
        return _model

    _loaded = True

    if not MODEL_PATH.exists():
        return None

    try:
        import joblib

        _model = joblib.load(MODEL_PATH)

        if METADATA_PATH.exists():
            _metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    except Exception as error:  # artefact corrompu ou version incompatible
        print(f"[FrigLab] Modèle de classement indisponible : {error}")
        _model = None

    return _model


def is_available():
    return load_model() is not None


def metadata():
    load_model()
    return _metadata


def predict_scores(features_rows):
    """
    Retourne une liste de scores (0-100) ou None si le modèle est absent.
    """
    model = load_model()

    if model is None or not features_rows:
        return None

    import numpy as np

    matrix = np.array(
        [feature_vector(row) for row in features_rows],
        dtype=float
    )

    predictions = model.predict(matrix)

    return [
        float(max(0.0, min(100.0, value)))
        for value in predictions
    ]


def save_model(model, metadata_payload):
    """Enregistre l'artefact et ses métadonnées."""
    import joblib

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    payload = dict(metadata_payload)
    payload["feature_names"] = FEATURE_NAMES

    METADATA_PATH.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    return MODEL_PATH, METADATA_PATH
