"""Découpage d'une photo en tuiles pour l'analyse détaillée.

Le modèle a été entraîné sur des photos où chaque aliment occupe une large
part de l'image. Sur une photo de réfrigérateur complet (1 000 px et plus,
plusieurs dizaines de produits), les objets font quelques dizaines de pixels
une fois l'image ramenée à 640 px : ils passent sous le seuil de détection.

Découper la photo en tuiles agrandies à 640 px ramène chaque aliment à une
taille comparable à celle vue à l'entraînement. Mesures sur une photo de
test de 1 000 px (réfrigérateur complet, 84 classes) :

    passe globale 640 / TTA / conf 0,55 :  2 boîtes (banane, mayonnaise)
    tuiles 384 px + passe globale 1 280 :  34 boîtes (dont pastèque, œuf)

Ce module ne contient que la géométrie (fonctions pures), testable sans
ultralytics ; l'inférence reste dans `detector.py`.
"""

# Part de recouvrement entre deux tuiles voisines : un aliment à cheval sur
# une frontière doit apparaître entier dans au moins une tuile.
TILE_OVERLAP = 0.25

# Taille de tuile visée : le côté le plus court divisé par ce facteur.
# 1 000 px -> 385 px, 1 500 px -> 577 px, 2 000 px -> 640 px (plafond).
TILE_DIVISOR = 2.6

MIN_TILE = 320
MAX_TILE = 640
MAX_TILES = 24


def _tile_starts(total, tile, overlap):
    """Positions de départ des tuiles sur un axe, dernière tuile alignée."""
    if tile >= total:
        return [0]

    step = max(int(tile * (1 - overlap)), 1)
    starts = list(range(0, total - tile + 1, step))

    if not starts:
        starts = [0]

    # Couvre le bord droit / bas même si la dernière tuile est incomplète.
    if starts[-1] + tile < total:
        starts.append(total - tile)

    return sorted(set(starts))


def plan_tiles(width, height, imgsz=640, overlap=TILE_OVERLAP, max_tiles=MAX_TILES):
    """
    Grille de tuiles couvrant l'image.

    Retourne une liste de tuples ``(x, y, taille)`` en pixels de l'image
    d'origine. Le nombre de tuiles est borné par ``max_tiles`` : au-delà, la
    tuile est agrandie plutôt que de multiplier les inférences.

    Une image déjà petite (<= imgsz) donne une seule tuile : le découpage
    n'apporte alors rien.
    """
    if width <= 0 or height <= 0:
        return []

    # Image déjà à la taille d'entrée du modèle: une passe globale suffit,
    # découper ne ferait que dupliquer les inférences.
    if max(width, height) <= imgsz:
        return [(0, 0, max(width, height))]

    tile = int(round(min(width, height) / TILE_DIVISOR))
    tile = max(MIN_TILE, min(tile, MAX_TILE, imgsz))
    tile = min(tile, width, height)

    while True:
        columns = _tile_starts(width, tile, overlap)
        rows = _tile_starts(height, tile, overlap)

        if len(columns) * len(rows) <= max_tiles:
            break

        # Trop de tuiles : on agrandit la fenêtre plutôt que d'allonger le
        # temps de réponse.
        grown = tile + 64

        if grown >= max(width, height):
            return [(0, 0, max(width, height))]

        tile = grown

    return [
        (x, y, tile)
        for y in rows
        for x in columns
    ]


def should_slice(width, height, imgsz=640, ratio=1.5):
    """
    Vrai si l'image est assez grande pour que le découpage apporte quelque
    chose: en dessous, une passe globale suffit.
    """
    return max(width, height) > imgsz * ratio
