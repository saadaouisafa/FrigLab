"""Script manuel : lance la detection YOLO sur une image locale.

Usage :
    python run_detector.py test_fridge.jpg

Ce fichier s'appelait auparavant `test_detector.py`, ce qui le faisait
ramasser par `manage.py test` alors qu'il ne contient aucune assertion.
"""

import sys

from ingredients.ai.detector import detect_ingredients


def main():
    image_path = sys.argv[1] if len(sys.argv) > 1 else "test_fridge.jpg"

    try:
        results = detect_ingredients(image_path)
    except (RuntimeError, FileNotFoundError) as exc:
        print(f"Erreur : {exc}")
        return 1

    for item in results:
        print(item)

    return 0


if __name__ == "__main__":
    sys.exit(main())
