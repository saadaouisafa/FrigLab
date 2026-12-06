"""
Génération du jeu de données d'entraînement du modèle de classement.

Faute d'historique d'utilisateurs réels, le dataset est synthétisé à partir
du catalogue de recettes : des contextes aléatoires (inventaires, profils,
objectifs caloriques, temps disponible) sont confrontés à chaque recette,
puis un barème de pertinence fournit l'étiquette à apprendre.
"""

import random

from recipes.models import Recipe
from recipes.services.recommender import canonical_name

from .features import build_features

TARGET_CALORIES_CHOICES = [400, 450, 500, 550, 600, 700, 800]
MAX_PREP_TIME_CHOICES = [None, 15, 20, 25, 30, 45, 60]


def relevance_label(features, rng=None):
    """
    Barème de pertinence (0-100) utilisé comme vérité terrain.

    Le barème est volontairement non linéaire : la couverture des ingrédients
    domine, mais l'adéquation calorique et le temps disponible modulent le
    score, et les aliments non appréciés pénalisent la recette.
    """
    coverage = features["required_coverage"]

    score = (
        100 * coverage
        + 22 * features["optional_coverage"] * coverage
        + 16 * features["calorie_fit"] * (0.5 + 0.5 * coverage)
        + 12 * features["time_fit"]
        + 7 * min(1.0, features["protein"] / 30)
        + 6 * min(1.0, features["fiber"] / 8)
        + 5 * features["staple_ratio"]
        - 20 * features["disliked_ratio"]
        - 10 * features["missing_ratio"]
        - 12 * max(0.0, features["salt"] - 1.5)
    )

    score = max(0.0, min(100.0, score))

    if rng is not None:
        score += rng.gauss(0, 2.5)

    return round(max(0.0, min(100.0, score)), 2)


def build_ingredient_pool(recipes):
    """Univers des ingrédients utilisés pour simuler des inventaires."""
    return sorted({
        canonical_name(ingredient.name)
        for recipe in recipes
        for ingredient in recipe.ingredients.all()
    })


def generate_dataset(samples=20000, seed=42):
    """
    Retourne (features_rows, labels) de taille `samples`.
    """
    recipes = list(Recipe.objects.prefetch_related("ingredients"))

    if not recipes:
        raise ValueError(
            "Aucune recette en base : lancez `manage.py seed_recipes` avant "
            "l'entraînement."
        )

    rng = random.Random(seed)
    pool = build_ingredient_pool(recipes)

    features_rows = []
    labels = []

    while len(features_rows) < samples:
        fill_ratio = rng.uniform(0.15, 0.55)
        inventory = {key for key in pool if rng.random() < fill_ratio}
        disliked = {key for key in inventory if rng.random() < 0.06}

        target_calories = rng.choice(TARGET_CALORIES_CHOICES)
        max_prep_time = rng.choice(MAX_PREP_TIME_CHOICES)

        for recipe in recipes:
            features = build_features(
                recipe,
                inventory,
                disliked,
                target_calories=target_calories,
                max_prep_time=max_prep_time,
                diet_match=rng.random() > 0.03
            )

            features_rows.append(features)
            labels.append(relevance_label(features, rng))

    return features_rows[:samples], labels[:samples]
