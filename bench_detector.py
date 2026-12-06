"""Compare plusieurs reglages d'inference du modele YOLO sur le jeu de test.

Calcule precision / rappel au niveau des boites (IoU >= 0.5, meme classe)
pour chaque configuration, sur un echantillon aleatoire du jeu de test.

Usage :
    python bench_detector.py [nombre_images]
"""

import json
import random
import sys
from pathlib import Path

import numpy as np
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
WEIGHTS = ROOT / "ingredients" / "ai" / "weights" / "best.pt"
IMAGES = ROOT / "ml_training" / "dataset" / "test" / "images"
LABELS = ROOT / "ml_training" / "dataset" / "test" / "labels"
OUTPUT = ROOT / "bench_detector_results.json"

CONFIGS = [
    {"name": "640 / 0.25 (actuel)", "imgsz": 640, "conf": 0.25, "augment": False},
    {"name": "640 / 0.45 + TTA", "imgsz": 640, "conf": 0.45, "augment": True},
    {"name": "640 / 0.55 + TTA", "imgsz": 640, "conf": 0.55, "augment": True},
]

SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 30
IOU_THRESHOLD = 0.5


def load_ground_truth(label_path, width, height):
    """Boites attendues au format xyxy pixels + identifiants de classe."""
    boxes, classes = [], []

    if not label_path.exists():
        return np.zeros((0, 4)), np.zeros((0,), dtype=int)

    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        cls_id = int(parts[0])
        cx, cy, bw, bh = (float(value) for value in parts[1:5])
        boxes.append(
            [
                (cx - bw / 2) * width,
                (cy - bh / 2) * height,
                (cx + bw / 2) * width,
                (cy + bh / 2) * height,
            ]
        )
        classes.append(cls_id)

    return np.array(boxes, dtype=float), np.array(classes, dtype=int)


def iou_matrix(a, b):
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))

    x1 = np.maximum(a[:, None, 0], b[None, :, 0])
    y1 = np.maximum(a[:, None, 1], b[None, :, 1])
    x2 = np.minimum(a[:, None, 2], b[None, :, 2])
    y2 = np.minimum(a[:, None, 3], b[None, :, 3])

    inter = np.clip(x2 - x1, 0, None) * np.clip(y2 - y1, 0, None)
    area_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    area_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    union = area_a[:, None] + area_b[None, :] - inter

    return np.where(union > 0, inter / union, 0)


def evaluate(model, images):
    true_pos = false_pos = false_neg = 0

    for image_path in images:
        result = model.predict(
            source=str(image_path),
            conf=CURRENT["conf"],
            iou=0.5,
            imgsz=CURRENT["imgsz"],
            augment=CURRENT["augment"],
            verbose=False,
        )[0]

        height, width = result.orig_shape
        gt_boxes, gt_classes = load_ground_truth(
            LABELS / f"{image_path.stem}.txt", width, height
        )

        if result.boxes is not None and len(result.boxes):
            det_boxes = result.boxes.xyxy.cpu().numpy()
            det_classes = result.boxes.cls.cpu().numpy().astype(int)
        else:
            det_boxes = np.zeros((0, 4))
            det_classes = np.zeros((0,), dtype=int)

        matched_gt = set()

        for det_index, det_class in enumerate(det_classes):
            candidates = np.where(gt_classes == det_class)[0]
            best_iou, best_gt = 0.0, -1

            for gt_index in candidates:
                if gt_index in matched_gt:
                    continue
                score = iou_matrix(
                    det_boxes[det_index : det_index + 1],
                    gt_boxes[gt_index : gt_index + 1],
                )[0, 0]
                if score > best_iou:
                    best_iou, best_gt = score, gt_index

            if best_iou >= IOU_THRESHOLD:
                true_pos += 1
                matched_gt.add(best_gt)
            else:
                false_pos += 1

        false_neg += len(gt_boxes) - len(matched_gt)

    precision = true_pos / (true_pos + false_pos) if true_pos + false_pos else 0.0
    recall = true_pos / (true_pos + false_neg) if true_pos + false_neg else 0.0
    f1 = (
        2 * precision * recall / (precision + recall) if precision + recall else 0.0
    )

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "true_pos": true_pos,
        "false_pos": false_pos,
        "false_neg": false_neg,
    }


if __name__ == "__main__":
    model = YOLO(str(WEIGHTS))

    all_images = sorted(IMAGES.glob("*.jpg"))
    random.Random(42).shuffle(all_images)
    sample = all_images[:SAMPLE]

    print(f"Echantillon : {len(sample)} images / {len(all_images)}")
    print(f"Seuil IoU   : {IOU_THRESHOLD}\n")

    results = []

    for config in CONFIGS:
        CURRENT = config
        metrics = evaluate(model, sample)
        row = {**config, **metrics}
        results.append(row)
        print(
            f"{config['name']:<26} P={metrics['precision']:.3f}  "
            f"R={metrics['recall']:.3f}  F1={metrics['f1']:.3f}  "
            f"(TP {metrics['true_pos']}, FP {metrics['false_pos']}, FN {metrics['false_neg']})"
        )

    OUTPUT.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"\nResultats ecrits dans {OUTPUT.name}")
