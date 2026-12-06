import math
from pathlib import Path

from django.conf import settings

from .slicing import plan_tiles, should_slice

# ==========================================
# REGLAGES D'INFERENCE
# ==========================================
# Valeurs choisies par mesure sur 100 images du jeu de test (voir
# `bench_detector.py`) : precision / rappel au niveau des boites, IoU >= 0.5.
#
#   640 / conf 0,25 / sans TTA : P 0,683  R 0,808  F1 0,740
#   640 / conf 0,45 / avec TTA : P 0,729  R 0,800  F1 0,763
#   640 / conf 0,55 / avec TTA : P 0,786  R 0,780  F1 0,783  <- retenu
#
# Le test-time augmentation et un seuil plus haut suppriment 43 % de fausses
# detections (92 -> 52) au prix de 7 detections correctes (47 -> 54 manquees) :
# l'utilisateur nettoie beaucoup moins de lignes inutiles.
#
# Le modele a ete entraine en 640 px : augmenter la resolution d'inference
# degrade les resultats (mismatch entrainement/inference), 960 et 1280 ont
# donc ete ecartes malgre l'intuition inverse.
DEFAULT_CONF = 0.55
DEFAULT_IOU = 0.5
DEFAULT_IMGSZ = 640
DEFAULT_AUGMENT = True

# ------------------------------------------
# ANALYSE DETAILLEE (photo de refrigerateur complet)
# ------------------------------------------
# Sur une photo dense (plusieurs dizaines de produits, 1 000 px et plus),
# les reglages ci-dessus ne rendent que deux ou trois aliments : ramenes a
# 640 px, les objets font quelques dizaines de pixels. L'analyse detaillee
# ajoute une passe globale et un decoupage en tuiles agrandies (voir
# `slicing.py`).

# Une image plus grande que 1,5 fois l'entree du modele beneficie du
# decoupage. En dessous, une passe globale suffit : rien ne change.
DETAIL_AUTO_RATIO = 1.5

# Passe globale : resolution plus haute pour les gros objets (pasteque,
# bouteille), seuil plus strict pour ne pas bruiter la fusion.
DETAIL_FULL_IMGSZ = 1280
DETAIL_FULL_CONF = 0.45

# Tuiles : seuil volontairement bas. Un aliment vu dans deux tuiles qui se
# recouvrent est reconfirme par la fusion ci-dessous, donc on peut se
# permettre de laisser passer des candidats faibles au niveau tuile.
DETAIL_TILE_CONF = 0.20

# Score minimal apres fusion (en pourcentage) pour retenir un aliment.
DETAIL_MIN_CONF = 30.0

# Recouvrement a partir duquel deux boites issues de fenetres differentes
# designent le meme objet. Plus bas que MERGE_IOU : une tuile voit l'objet
# legerement decale, la meme pomme ressort avec deux boites a IoU 0,4.
# Mesure sur la photo de test : 0,55 laisse 11 pommes et 9 oranges pour 6 et
# 4 objets reels, 0,40 ramene a 11 et 6 sans perdre de tomate.
FUSE_IOU = 0.40

# Deux boites de meme classe dont les centres sont plus proches que cette
# fraction de leur diagonale designent le meme objet. Complete la fusion par
# recouvrement : deux fenetres qui encadrent l'objet differemment donnent
# deux boites a faible IoU mais au meme centre.
# Mesure sur la photo de test : 0,55 ramene 11 pommes a 7, 3 bananes a 1,
# 6 oranges a 4 et 2 oeufs a 1, sans fusionner deux fruits voisins.
CENTER_DEDUPE_FACTOR = 0.55

# Deux boites de la meme classe qui se recouvrent au-dela de ce seuil
# designent le meme objet : on ne garde que la plus sure.
MERGE_IOU = 0.55

_model = None
_model_names = {}


def load_model():
    """
    Charger le modele YOLO entraine pour FrigLab.

    L'import d'ultralytics est differe : Django peut demarrer (migrations,
    tests, administration) meme si la dependance IA n'est pas installee.
    """
    global _model, _model_names

    if _model is None:
        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise RuntimeError(
                "Le moteur de détection est indisponible : "
                "installez ultralytics (pip install -r requirements.txt)."
            ) from error

        weights_path = (
            Path(__file__).resolve().parent
            / "weights"
            / "best.pt"
        )

        if not weights_path.exists():
            raise FileNotFoundError(
                f"Modèle introuvable : {weights_path}"
            )

        _model = YOLO(str(weights_path))
        _model_names = dict(_model.names)

    return _model


def model_class_names():
    """Liste des 84 ingredients reconnus par le modele."""
    load_model()
    return _model_names


def _box_iou(box_a, box_b):
    """Intersection sur union de deux boites [x1, y1, x2, y2]."""
    x1 = max(box_a[0], box_b[0])
    y1 = max(box_a[1], box_b[1])
    x2 = min(box_a[2], box_b[2])
    y2 = min(box_a[3], box_b[3])

    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    area_a = (box_a[2] - box_a[0]) * (box_a[3] - box_a[1])
    area_b = (box_b[2] - box_b[0]) * (box_b[3] - box_b[1])
    union = area_a + area_b - inter

    return inter / union if union > 0 else 0.0


def _merge_duplicates(detections, threshold=MERGE_IOU):
    """
    Supprime les detections redondantes : meme classe, meme objet.

    Le modele produit parfois plusieurs boites pour un seul aliment
    (une boite sur le produit, une sur son etiquette). On conserve la
    detection la plus sure.
    """
    kept = []

    for candidate in sorted(
        detections, key=lambda item: item["confidence_score"], reverse=True
    ):
        duplicate = False

        for existing in kept:
            if existing["name"] != candidate["name"]:
                continue

            if _box_iou(
                existing["_box"], candidate["_box"]
            ) >= threshold:
                duplicate = True
                break

        if not duplicate:
            kept.append(candidate)

    for item in kept:
        item.pop("_box", None)

    return kept


def _collect(result, x_offset=0.0, y_offset=0.0):
    """Convertit un resultat YOLO en detections FrigLab."""
    detections = []

    if result.boxes is None:
        return detections

    for box in result.boxes:
        class_id = int(box.cls[0])
        confidence = float(box.conf[0])

        x1, y1, x2, y2 = box.xyxy[0].tolist()

        # Une tuile est une fenetre: les coordonnees sont ramenees dans le
        # repere de l'image d'origine.
        x1 += x_offset
        x2 += x_offset
        y1 += y_offset
        y2 += y_offset

        detections.append({
            "name": _model_names.get(class_id, str(class_id)),
            "confidence_score": round(confidence * 100, 2),
            "_box": (x1, y1, x2, y2),
            "bounding_box": {
                "x1": round(x1, 2),
                "y1": round(y1, 2),
                "x2": round(x2, 2),
                "y2": round(y2, 2)
            }
        })

    return detections


def _fuse_detections(detections, merge_iou=FUSE_IOU, min_score=DETAIL_MIN_CONF):
    """
    Fusionne les detections d'une meme classe qui designent le meme objet.

    Deux tuiles voisines voient le meme aliment avec des boites legerement
    differentes. On les regroupe (meme classe, IoU >= merge_iou), puis :

    - la boite retenue est la moyenne ponderee par le score ;
    - le score est combine en « ou » probabiliste : 1 - (1 - s1)(1 - s2)...
      Deux observations a 24 % valent donc 42 %, une seule reste a 24 %.

    Un aliment vu dans plusieurs fenetres remonte ainsi au-dessus du seuil,
    alors qu'une hallucination isolee reste basse.
    """
    clusters = []

    for candidate in sorted(detections, key=lambda item: -item["confidence_score"]):
        placed = False

        for cluster in clusters:
            if cluster["name"] != candidate["name"]:
                continue

            for _score, box in cluster["hits"]:
                if _box_iou(box, candidate["_box"]) >= merge_iou:
                    cluster["hits"].append(
                        (candidate["confidence_score"], candidate["_box"])
                    )
                    placed = True
                    break

            if placed:
                break

        if not placed:
            clusters.append({
                "name": candidate["name"],
                "hits": [(candidate["confidence_score"], candidate["_box"])],
            })

    fused = []

    for cluster in clusters:
        missing = 1.0
        weight_total = 0.0
        weighted_box = [0.0, 0.0, 0.0, 0.0]

        for score, box in cluster["hits"]:
            clamped = min(max(score, 0.0), 99.5)
            missing *= 1.0 - clamped / 100.0

            weight = max(score, 1.0)
            weight_total += weight

            for index in range(4):
                weighted_box[index] += box[index] * weight

        score = round((1.0 - missing) * 100, 2)

        if score < min_score or weight_total <= 0:
            continue

        x1, y1, x2, y2 = (value / weight_total for value in weighted_box)

        fused.append({
            "name": cluster["name"],
            "confidence_score": score,
            "bounding_box": {
                "x1": round(x1, 2),
                "y1": round(y1, 2),
                "x2": round(x2, 2),
                "y2": round(y2, 2),
            },
        })

    return fused


def _dedupe_by_center(detections, factor=CENTER_DEDUPE_FACTOR):
    """
    Supprime les boites de meme classe centrees sur le meme objet.

    La fusion par recouvrement laisse passer les cas ou deux fenetres
    encadrent l'objet differemment : les boites se recouvrent peu mais
    pointent le meme aliment. On compare ici les centres, a une distance
    relative a la taille de la plus petite boite.
    """
    kept = []

    for candidate in sorted(detections, key=lambda item: -item["confidence_score"]):
        box = candidate["bounding_box"]
        center_x = (box["x1"] + box["x2"]) / 2
        center_y = (box["y1"] + box["y2"]) / 2
        diagonal = math.hypot(box["x2"] - box["x1"], box["y2"] - box["y1"])

        duplicate = False

        for existing in kept:
            if existing["name"] != candidate["name"]:
                continue

            other = existing["bounding_box"]
            other_x = (other["x1"] + other["x2"]) / 2
            other_y = (other["y1"] + other["y2"]) / 2
            other_diagonal = math.hypot(
                other["x2"] - other["x1"], other["y2"] - other["y1"]
            )

            distance = math.hypot(center_x - other_x, center_y - other_y)

            if distance < factor * min(diagonal, other_diagonal):
                duplicate = True
                break

        if not duplicate:
            kept.append(candidate)

    return kept


def _detect_whole_image(model, image_path, conf, imgsz, augment):
    """Passe unique sur l'image entiere (comportement historique)."""
    results = model.predict(
        source=image_path,
        conf=DEFAULT_CONF if conf is None else conf,
        iou=DEFAULT_IOU,
        imgsz=DEFAULT_IMGSZ if imgsz is None else imgsz,
        augment=DEFAULT_AUGMENT if augment is None else augment,
        verbose=False
    )

    detections = []

    for result in results:
        detections.extend(_collect(result))

    return detections


def _detect_detailed(model, image_path, conf, imgsz, augment):
    """
    Passe globale en haute resolution + tuiles agrandies.

    Une seule inférence par lot pour toutes les tuiles : le decoupage coute
    quelques secondes, pas une seconde par tuile.
    """
    from PIL import Image

    # Les passes sont volontairement sans TTA : le decoupage apporte deja le
    # gain de rappel, et l'augmentation doublerait le temps de reponse.
    use_augment = False if augment is None else bool(augment)
    tile_imgsz = DEFAULT_IMGSZ if imgsz is None else imgsz
    tile_conf = DETAIL_TILE_CONF if conf is None else conf
    full_conf = DETAIL_FULL_CONF if conf is None else conf

    with Image.open(image_path) as source:
        image = source.convert("RGB")

    width, height = image.size
    tiles = plan_tiles(width, height, tile_imgsz)

    if len(tiles) <= 1:
        # Image deja petite : le decoupage n'apporte rien.
        return _detect_whole_image(model, image_path, conf, imgsz, augment)

    detections = []

    # 1. Passe globale a 1 280 px : les objets qui debordent des tuiles
    #    (pasteque, bouteille, saladier) restent entiers.
    full_results = model.predict(
        source=image,
        conf=full_conf,
        iou=DEFAULT_IOU,
        imgsz=DETAIL_FULL_IMGSZ,
        augment=use_augment,
        verbose=False
    )

    for result in full_results:
        detections.extend(_collect(result))

    # 2. Tuiles agrandies a la taille d'entree du modele.
    crops = [
        image.crop((x, y, min(x + size, width), min(y + size, height)))
        for x, y, size in tiles
    ]

    tile_results = model.predict(
        source=crops,
        conf=tile_conf,
        iou=DEFAULT_IOU,
        imgsz=tile_imgsz,
        augment=use_augment,
        verbose=False
    )

    for (x, y, _size), result in zip(tiles, tile_results):
        detections.extend(_collect(result, x_offset=x, y_offset=y))

    # Les fenetres se recouvrent : un meme aliment revient plusieurs fois.
    return _dedupe_by_center(_fuse_detections(detections))


def detect_ingredients(
    image_path,
    conf=None,
    imgsz=None,
    augment=None,
    merge=True,
    engine=None,
    detail=None,
):
    """
    Detecter les ingredients dans une image.

    Retourner le nom, le score de confiance et les coordonnees de chaque
    ingredient, du plus sur au moins sur.

    `engine` choisit le moteur : "local" (modele YOLO entraine, par defaut) ou
    un service de vision externe ("gemini", "groq", "openrouter"). Voir
    `ingredients/ai/providers.py`.

    `detail` active l'analyse detaillee (tuiles) pour les photos denses.
    `None` = automatique : desactivee sur une petite image, ou elle n'apporte
    rien, activee au-dela de 1,5 fois la taille d'entree du modele.
    """
    from .providers import detect_with_engine

    selected = (engine or getattr(settings, "DETECTION_ENGINE", "local") or "local")
    selected = str(selected).strip().lower()

    if selected != "local":
        return detect_with_engine(
            selected,
            image_path,
            list(model_class_names().values()),
        )

    model = load_model()

    use_detail = detail

    if use_detail is None:
        try:
            from PIL import Image

            with Image.open(image_path) as source:
                width, height = source.size

            use_detail = should_slice(
                width,
                height,
                DEFAULT_IMGSZ if imgsz is None else imgsz,
                DETAIL_AUTO_RATIO,
            )
        except (OSError, ValueError):
            use_detail = False

    if use_detail:
        # Le mode detaille fusionne deja ses detections entre fenetres.
        detections = _detect_detailed(model, image_path, conf, imgsz, augment)
    else:
        detections = _detect_whole_image(model, image_path, conf, imgsz, augment)

        if merge:
            detections = _merge_duplicates(detections)
        else:
            for item in detections:
                item.pop("_box", None)

    detections.sort(key=lambda item: -item["confidence_score"])

    return detections
