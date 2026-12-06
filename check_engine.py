"""Essai manuel d'un moteur de detection sur une photo.

Usage :
    python check_engine.py photo.jpg                 # moteur local
    python check_engine.py photo.jpg --engine gemini # service de vision
    python check_engine.py photo.jpg --engine liste  # moteurs disponibles

Les moteurs externes lisent leur cle dans le fichier .env (voir .env.example).
"""

import argparse
import os
import sys
import time

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from ingredients.ai.detector import model_class_names  # noqa: E402
from ingredients.ai.providers import (  # noqa: E402
    ENGINE_NAMES,
    DetectionFailure,
    ProviderUnavailable,
    available_engines,
)


def show_engines():
    print(f"{'moteur':<12} {'etat':<12} libelle")
    print("-" * 64)

    for engine in available_engines():
        state = "disponible" if engine["available"] else "non configure"

        print(f"{engine['name']:<12} {state:<12} {engine['label']}")

        if engine["hint"]:
            print(f"{'':<12} {'':<12} -> {engine['hint']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", nargs="?", help="chemin de la photo a analyser")
    parser.add_argument(
        "--engine",
        default=None,
        help="moteur a utiliser (par defaut : DETECTION_ENGINE du .env)",
    )
    arguments = parser.parse_args()

    if arguments.engine == "liste" or not arguments.image:
        show_engines()
        return 0

    engine = (arguments.engine or os.getenv("DETECTION_ENGINE", "local")).lower()

    if engine not in ENGINE_NAMES:
        print(f"Moteur inconnu : {engine}. Valeurs acceptees : {', '.join(ENGINE_NAMES)}")
        return 2

    # Import differe : le moteur local charge ultralytics seulement si besoin.
    from ingredients.ai.detector import detect_ingredients

    started = time.time()

    try:
        detections = detect_ingredients(arguments.image, engine=engine)
    except ProviderUnavailable as error:
        print(f"Moteur non configure : {error}")
        return 3
    except DetectionFailure as error:
        print(f"Echec de l'analyse : {error}")
        return 4

    elapsed = time.time() - started

    print(f"Moteur   : {engine}")
    print(f"Duree    : {elapsed:.2f} s")
    print(f"Resultat : {len(detections)} detection(s)\n")

    for item in detections:
        print(f"  {item['name']:<22} {item['confidence_score']:>6.2f} %")

    if engine != "local":
        print("\nRappel : un service externe ne renvoie pas de coordonnees.")
    else:
        print(f"\nClasses connues : {len(model_class_names())}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
