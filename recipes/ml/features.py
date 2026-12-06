"""
Construction des variables explicatives du modèle de classement (US-07).

Ces variables sont calculées de la même façon à l'entraînement et en
production : c'est la seule source de vérité, ce qui évite tout décalage
entre le dataset et les prédictions.
"""

from recipes.services.recommender import canonical_name

FEATURE_NAMES = [
    "required_coverage",
    "required_matched",
    "required_missing",
    "optional_coverage",
    "staple_ratio",
    "missing_ratio",
    "disliked_ratio",
    "ingredients_count",
    "calories",
    "protein",
    "fat",
    "carbs",
    "fiber",
    "salt",
    "protein_per_100kcal",
    "fiber_per_100kcal",
    "calorie_fit",
    "total_time",
    "time_fit",
    "diet_match",
]


def _safe_ratio(numerator, denominator, default=0.0):
    if not denominator:
        return default

    return numerator / denominator


def build_features(
    recipe,
    inventory_keys,
    disliked_keys,
    target_calories=None,
    max_prep_time=None,
    diet_match=True,
):
    """
    Décrit la pertinence potentielle d'une recette pour un utilisateur.

    `inventory_keys` et `disliked_keys` contiennent des noms canoniques
    (voir `recipes.services.recommender.canonical_name`).
    """
    ingredients = list(recipe.ingredients.all())

    required = [
        ingredient for ingredient in ingredients
        if not ingredient.optional and not ingredient.is_staple
    ]
    optional = [
        ingredient for ingredient in ingredients
        if ingredient.optional and not ingredient.is_staple
    ]
    staples = [
        ingredient for ingredient in ingredients if ingredient.is_staple
    ]

    required_matched = sum(
        1 for ingredient in required
        if canonical_name(ingredient.name) in inventory_keys
    )
    optional_matched = sum(
        1 for ingredient in optional
        if canonical_name(ingredient.name) in inventory_keys
    )
    staples_available = sum(
        1 for ingredient in staples
        if canonical_name(ingredient.name) in inventory_keys
    )
    disliked_count = sum(
        1 for ingredient in ingredients
        if canonical_name(ingredient.name) in disliked_keys
    )

    required_missing = len(required) - required_matched
    calories = float(recipe.calories or 0)

    if target_calories:
        calorie_fit = max(
            0.0,
            1 - abs(calories - float(target_calories)) / float(target_calories)
        )
    else:
        calorie_fit = 0.5

    total_time = float(recipe.total_time or 0)

    if max_prep_time:
        time_fit = max(0.0, min(1.0, 1 - (total_time - max_prep_time) / max_prep_time))
    else:
        time_fit = 1.0

    return {
        "required_coverage": _safe_ratio(required_matched, len(required), 1.0),
        "required_matched": float(required_matched),
        "required_missing": float(required_missing),
        "optional_coverage": _safe_ratio(optional_matched, len(optional), 1.0),
        "staple_ratio": _safe_ratio(staples_available, len(staples), 1.0),
        "missing_ratio": _safe_ratio(
            required_missing + (len(optional) - optional_matched),
            len(ingredients)
        ),
        "disliked_ratio": _safe_ratio(disliked_count, len(ingredients)),
        "ingredients_count": float(len(ingredients)),
        "calories": calories,
        "protein": float(recipe.protein or 0),
        "fat": float(recipe.fat or 0),
        "carbs": float(recipe.carbs or 0),
        "fiber": float(recipe.fiber or 0),
        "salt": float(recipe.salt or 0),
        "protein_per_100kcal": (
            (float(recipe.protein or 0) / calories) * 100 if calories else 0.0
        ),
        "fiber_per_100kcal": (
            (float(recipe.fiber or 0) / calories) * 100 if calories else 0.0
        ),
        "calorie_fit": calorie_fit,
        "total_time": total_time,
        "time_fit": time_fit,
        "diet_match": 1.0 if diet_match else 0.0,
    }


def feature_vector(features):
    """Ordonne les variables selon FEATURE_NAMES (format attendu par le modèle)."""
    return [float(features[name]) for name in FEATURE_NAMES]
