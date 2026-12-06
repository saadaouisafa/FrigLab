"""Compare un modele unique et une fusion de deux points de controle.

Fusion WBF (Weighted Boxes Fusion) par classe : les boites des deux modeles
sont regroupees par recouvrement, puis moyennees ponderees par leur score.

Usage :
    python bench_ensemble.py [nombre_images]
"""

import random
import sys
from pathlib import Path

import numpy as np
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parent
IMAGES = ROOT / "ml_training" / "dataset" / "test" / "images"
LABELS = ROOT / "ml_training" / "dataset" / "test" / "labels"

MODEL_A = ROOT / "ingredients" / "ai" / "weights" / "best.pt"
MODEL_B = ROOT / "ml_training" / "runs" / "friglab_food_detector_bbox" / "weights" / "best.pt"

SAMPLE = int(sys.argv[1]) if len(sys.argv) > 1 else 100
IOU_THRESHOLD = 0.5
WBF_IOU = 0.55


def load_ground_truth(label_path, width, height):
    boxes, classes = [], []

    if not label_path.exists():
        return np.zeros((0, 4)), np.zeros((0,), dtype=int)

    for line in label_path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if len(parts) < 5:
            continue
        cls_id = int(parts[0])
        cx, cy, bw, bh = (float(value) for value in parts[1:5])
        boxes.append([
            (cx - bw / 2) * width,
            (cy - bh / 2) * height,
            (cx + bw / 2) * width,
            (cy + bh / 2) * height,
        ])
        classes.append(cls_id)

    return np.array(boxes, dtype=float), np.array(classes, dtype=int)


def iou_pair(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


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


def weighted_boxes_fusion(detections, num_models=2, iou_thr=WBF_IOU):
    """
    detections : liste de tuples (boxes, classes, scores) en coordonnees pixels.
    Retourne (boxes, classes, scores) fusionnes.
    """
    clusters = []  # [{class, members:[(box, score)], box, score}]

    for boxes, classes, scores in detections:
        order = np.argsort(-scores)

        for index in order:
            box = boxes[index]
            cls = int(classes[index])
            score = float(scores[index])

            best_cluster, best_iou = None, 0.0

            for cluster in clusters:
                if cluster["class"] != cls:
                    continue
                overlap = iou_pair(cluster["box"], box)
                if overlap > best_iou and overlap >= iou_thr:
                    best_iou, best_cluster = overlap, cluster

            if best_cluster is None:
                clusters.append({
                    "class": cls,
                    "members": [(box, score)],
                    "box": box,
                    "score": score,
                })
            else:
                best_cluster["members"].append((box, score))
                weights = np.array([m[1] for m in best_cluster["members"]])
                stacked = np.array([m[0] for m in best_cluster["members"]])
                fused = (stacked * weights[:, None]).sum(axis=0) / weights.sum()
                best_cluster["box"] = fused
                best_cluster["score"] = float(weights.sum() / num_models)

    if not clusters:
        return np.zeros((0, 4)), np.zeros((0,), dtype=int), np.zeros((0,))

    boxes = np.array([c["box"] for c in clusters])
    classes = np.array([c["class"] for c in clusters], dtype=int)
    scores = np.array([c["score"] for c in clusters])

    return boxes, classes, scores


def count_errors(gt_boxes, gt_classes, det_boxes, det_classes, det_scores, conf):
    keep = det_scores >= conf
    det_boxes, det_classes = det_boxes[keep], det_classes[keep]

    matched_gt = set()
    true_pos = false_pos = 0

    order = np.argsort(-det_scores[keep]) if len(det_scores[keep]) else []

    for det_index in order:
        det_class = det_classes[det_index]
        candidates = np.where(gt_classes == det_class)[0]
        best_iou, best_gt = 0.0, -1

        for gt_index in candidates:
            if gt_index in matched_gt:
                continue
            score = iou_matrix(
                det_boxes[det_index:det_index + 1],
                gt_boxes[gt_index:gt_index + 1],
            )[0, 0]
            if score > best_iou:
                best_iou, best_gt = score, gt_index

        if best_iou >= IOU_THRESHOLD:
            true_pos += 1
            matched_gt.add(best_gt)
        else:
            false_pos += 1

    false_neg = len(gt_boxes) - len(matched_gt)

    return true_pos, false_pos, false_neg


def summarise(stats):
    true_pos, false_pos, false_neg = stats
    precision = true_pos / (true_pos + false_pos) if true_pos + false_pos else 0.0
    recall = true_pos / (true_pos + false_neg) if true_pos + false_neg else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1, true_pos, false_pos, false_neg


def predictions(model, image_path, conf=0.10):
    result = model.predict(
        source=str(image_path),
        conf=conf,
        iou=0.5,
        imgsz=640,
        augment=True,
        verbose=False,
    )[0]

    height, width = result.orig_shape

    if result.boxes is not None and len(result.boxes):
        boxes = result.boxes.xyxy.cpu().numpy()
        classes = result.boxes.cls.cpu().numpy().astype(int)
        scores = result.boxes.conf.cpu().numpy()
    else:
        boxes = np.zeros((0, 4))
        classes = np.zeros((0,), dtype=int)
        scores = np.zeros((0,))

    return boxes, classes, scores, width, height


if __name__ == "__main__":
    model_a = YOLO(str(MODEL_A))
    model_b = YOLO(str(MODEL_B))

    all_images = sorted(IMAGES.glob("*.jpg"))
    random.Random(42).shuffle(all_images)
    sample = all_images[:SAMPLE]

    print(f"Echantillon : {len(sample)} images")
    print(f"Seuil IoU   : {IOU_THRESHOLD}\n")

    configs = {
        "A seul (0,55)": 0.55,
        "B seul (0,55)": 0.55,
        "Fusion A+B (0,45)": 0.45,
        "Fusion A+B (0,55)": 0.55,
        "Fusion A+B (0,65)": 0.65,
    }

    totals = {name: [0, 0, 0] for name in configs}

    for index, image_path in enumerate(sample, start=1):
        a_boxes, a_cls, a_scores, width, height = predictions(model_a, image_path)
        b_boxes, b_cls, b_scores, _, _ = predictions(model_b, image_path)
        fused = weighted_boxes_fusion([
            (a_boxes, a_cls, a_scores),
            (b_boxes, b_cls, b_scores),
        ])

        gt_boxes, gt_classes = load_ground_truth(
            LABELS / f"{image_path.stem}.txt", width, height
        )

        for name, conf in configs.items():
            if name.startswith("A"):
                boxes, cls, scores = a_boxes, a_cls, a_scores
            elif name.startswith("B"):
                boxes, cls, scores = b_boxes, b_cls, b_scores
            else:
                boxes, cls, scores = fused

            stats = count_errors(
                gt_boxes, gt_classes, boxes, cls, scores, conf
            )
            totals[name] = [
                previous + current
                for previous, current in zip(totals[name], stats)
            ]

        if index % 20 == 0:
            print(f"  {index}/{len(sample)} images traitees")

    print()

    for name in configs:
        precision, recall, f1, tp, fp, fn = summarise(totals[name])
        print(
            f"{name:<20} P={precision:.3f}  R={recall:.3f}  F1={f1:.3f}  "
            f"(TP {tp}, FP {fp}, FN {fn})"
        )
