"""Banc d'essai du mode « analyse détaillée » (tuiles).

Compare, sur les mêmes images labellisées, la passe globale retenue en
production et le mode détaillé (passe globale 1 280 px + tuiles 385 px).

    python bench_detail.py 40

Les images du jeu de test font toutes 640 px : le découpage n'est donc pas
déclenché automatiquement, on le force ici pour mesurer son coût réel sur des
photos déjà cadrées serré.
"""

import json
import os
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django  # noqa: E402

django.setup()

from PIL import Image  # noqa: E402

from ingredients.ai.detector import detect_ingredients  # noqa: E402

IMAGES = Path("ml_training/dataset/test/images")
LABELS = Path("ml_training/dataset/test/labels")
IOU_THRESHOLD = 0.5

# Rempli au démarrage : identifiant de classe -> nom.
NAMES = {}


def load_ground_truth(label_path, width, height):
    boxes, classes = [], []

    if not label_path.exists():
        return boxes, classes

    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()

        if len(parts) < 5:
            continue

        class_id, cx, cy, w, h = parts[:5]
        cx, cy, w, h = float(cx) * width, float(cy) * height, float(w) * width, float(h) * height

        boxes.append([
            cx - w / 2,
            cy - h / 2,
            cx + w / 2,
            cy + h / 2,
        ])
        classes.append(int(class_id))

    return boxes, classes


def box_iou(a, b):
    x1 = max(a[0], b[0])
    y1 = max(a[1], b[1])
    x2 = min(a[2], b[2])
    y2 = min(a[3], b[3])

    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter

    return inter / union if union > 0 else 0.0


def evaluate(detections, gt_boxes, gt_classes):
    true_pos = false_pos = 0
    matched = set()

    for detection in detections:
        box = detection["bounding_box"]
        coordinates = [box["x1"], box["y1"], box["x2"], box["y2"]]

        best_iou, best_index = 0.0, -1

        for index, gt_class in enumerate(gt_classes):
            if index in matched:
                continue

            # Le modèle renvoie un nom, la vérité terrain un identifiant.
            if NAMES.get(gt_class) != detection["name"]:
                continue

            score = box_iou(coordinates, gt_boxes[index])

            if score > best_iou:
                best_iou, best_index = score, index

        if best_iou >= IOU_THRESHOLD:
            true_pos += 1
            matched.add(best_index)
        else:
            false_pos += 1

    return true_pos, false_pos, len(gt_boxes) - len(matched)


def summarise(label, totals, seconds):
    true_pos, false_pos, false_neg = totals
    precision = true_pos / (true_pos + false_pos) if true_pos + false_pos else 0.0
    recall = true_pos / (true_pos + false_neg) if true_pos + false_neg else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    print(
        f"{label:<34} P={precision:.3f}  R={recall:.3f}  F1={f1:.3f}  "
        f"(TP {true_pos}, FP {false_pos}, FN {false_neg})  {seconds:.0f}s"
    )

    return {
        "label": label,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "true_pos": true_pos,
        "false_pos": false_pos,
        "false_neg": false_neg,
        "seconds": round(seconds, 1),
    }


if __name__ == "__main__":
    sample_size = int(sys.argv[1]) if len(sys.argv) > 1 else 40

    files = sorted(IMAGES.glob("*.jpg"))
    random.Random(42).shuffle(files)
    sample = files[:sample_size]

    # Les noms de classes du modèle servent à comparer avec la vérité terrain.
    from ingredients.ai.detector import model_class_names

    NAMES.update(model_class_names())

    print(f"Échantillon : {len(sample)} images / {len(files)}\n")

    results = []

    for label, detail in [("Passe globale (production)", False), ("Analyse détaillée", True)]:
        totals = [0, 0, 0]
        started = time.time()

        for path in sample:
            with Image.open(path) as image:
                width, height = image.size

            detections = detect_ingredients(str(path), detail=detail)
            gt_boxes, gt_classes = load_ground_truth(
                LABELS / f"{path.stem}.txt", width, height
            )

            true_pos, false_pos, false_neg = evaluate(
                detections, gt_boxes, gt_classes
            )

            totals[0] += true_pos
            totals[1] += false_pos
            totals[2] += false_neg

        results.append(summarise(label, totals, time.time() - started))
        print()

    Path("bench_detail_results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )
    print("Résultats écrits dans bench_detail_results.json")
