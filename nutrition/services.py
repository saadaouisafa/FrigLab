"""
Agrégation du suivi nutritionnel quotidien.

Ce module transforme les repas enregistrés (`MealEntry`) en un état de la
journée : objectifs personnalisés, apports consommés, restes à couvrir,
répartition par repas, tendance sur sept jours et conseil adapté à l'objectif
du profil (perte, maintien ou prise de poids).
"""

from datetime import timedelta

from django.utils import timezone

from accounts.services.nutrition import apply_targets, compute_targets

# Répartition conseillée des calories entre les repas de la journée.
MEAL_DISTRIBUTION = {
    "breakfast": 0.25,
    "lunch": 0.35,
    "dinner": 0.30,
    "snack": 0.10,
}

MEAL_ORDER = ["breakfast", "lunch", "dinner", "snack"]

GOAL_LABELS = {
    "lose": "Perte de poids",
    "maintain": "Maintien du poids",
    "gain": "Prise de poids",
}

GOAL_SUMMARIES = {
    "lose": (
        "Déficit léger : l'objectif reste au-dessus du métabolisme de base "
        "pour préserver la masse musculaire."
    ),
    "maintain": (
        "Apports alignés sur la dépense énergétique estimée (TDEE)."
    ),
    "gain": (
        "Surplus modéré pour favoriser la prise de masse sans stockage excessif."
    ),
}


def _round(value, digits=1):
    return round(float(value or 0), digits)


def _targets_for(profile):
    """Objectifs du profil, recalculés s'ils sont absents."""
    if not profile:
        return None

    if profile.daily_calorie_target:
        return {
            "calories": profile.daily_calorie_target,
            "protein": profile.daily_protein_target,
            "carbs": profile.daily_carbs_target,
            "fat": profile.daily_fat_target,
            "bmr": profile.bmr,
            "tdee": profile.tdee,
        }

    return apply_targets(profile)


def _macro_state(consumed, target, unit="g"):
    """État d'un macronutriment : consommé, objectif et reste."""
    consumed = _round(consumed)

    if not target:
        return {
            "consumed": consumed,
            "target": None,
            "remaining": None,
            "percent": None,
            "status": "unknown",
        }

    target = _round(target)
    percent = round((consumed / target) * 100) if target else 0

    if percent < 80:
        status = "low"
    elif percent <= 110:
        status = "ok"
    else:
        status = "high"

    return {
        "consumed": consumed,
        "target": target,
        "remaining": _round(target - consumed),
        "percent": percent,
        "status": status,
    }


def _bmi(profile):
    """Indice de masse corporelle, si les données morphologiques existent."""
    if not profile or not profile.weight_kg or not profile.height_cm:
        return None

    height_m = float(profile.height_cm) / 100
    return round(float(profile.weight_kg) / (height_m ** 2), 1)


def _insight(goal, calories, protein, remaining_calories, remaining_protein):
    """
    Conseil personnalisé, formulé selon l'objectif et l'heure de la journée.

    Le texte reste volontairement prudent : il s'appuie sur les restes
    calculés, sans jamais prescrire de régime.
    """
    now_hour = timezone.localtime().hour

    if calories["target"] is None:
        return (
            "Complétez votre profil alimentaire (âge, taille, poids, sexe) "
            "pour obtenir des objectifs personnalisés."
        )

    if remaining_calories < -200:
        return (
            f"Vous dépassez votre objectif de {abs(round(remaining_calories))} kcal. "
            "Privilégiez des protéines maigres et des légumes pour les prochains "
            "repas, sans sauter de repas."
        )

    if now_hour >= 18 and remaining_calories >= 400:
        return (
            f"Il vous reste {round(remaining_calories)} kcal : de quoi composer "
            f"un dîner complet avec environ {max(round(remaining_protein), 0)} g "
            "de protéines."
        )

    if now_hour >= 18 and remaining_calories >= 0:
        return (
            f"Il vous reste {round(remaining_calories)} kcal pour la soirée : "
            "un dîner léger et riche en légumes suffira à équilibrer la journée."
        )

    if remaining_calories < 0:
        return (
            f"Objectif dépassé de {abs(round(remaining_calories))} kcal. "
            "Une marche et un dîner léger permettent de rééquilibrer la semaine."
        )

    if goal == "gain" and remaining_calories >= 500:
        return (
            f"Il vous reste {round(remaining_calories)} kcal : ajoutez une "
            "collation protéinée pour atteindre votre objectif de prise de poids."
        )

    if remaining_protein >= 30:
        return (
            f"Encore {round(remaining_protein)} g de protéines à couvrir : "
            "œufs, poisson ou légumineuses sont les options les plus efficaces."
        )

    return (
        f"Il vous reste {round(remaining_calories)} kcal. Vous êtes sur la bonne "
        "trajectoire pour aujourd'hui."
    )


def build_day(user, day=None):
    """Construit l'état complet d'une journée de suivi nutritionnel."""
    from .models import MealEntry

    day = day or timezone.localdate()

    profile = getattr(user, "food_profile", None)
    targets = _targets_for(profile)

    entries = list(
        MealEntry.objects.filter(user=user, date=day).order_by("created_at")
    )

    totals = {
        "calories": sum(entry.calories for entry in entries),
        "protein": sum(entry.protein for entry in entries),
        "carbs": sum(entry.carbs for entry in entries),
        "fat": sum(entry.fat for entry in entries),
    }

    calorie_target = targets["calories"] if targets else None

    calories = _macro_state(totals["calories"], calorie_target)
    protein = _macro_state(totals["protein"], targets["protein"] if targets else None)
    carbs = _macro_state(totals["carbs"], targets["carbs"] if targets else None)
    fat = _macro_state(totals["fat"], targets["fat"] if targets else None)

    remaining_calories = (
        _round(calorie_target - totals["calories"]) if calorie_target else 0
    )
    remaining_protein = (
        _round(targets["protein"] - totals["protein"]) if targets else 0
    )

    # Détail par repas, y compris les repas vides (pour la saisie).
    meals = []
    for meal_type in MEAL_ORDER:
        meal_entries = [entry for entry in entries if entry.meal_type == meal_type]
        share = MEAL_DISTRIBUTION[meal_type]

        meals.append({
            "type": meal_type,
            "label": dict(MealEntry.MEAL_CHOICES)[meal_type],
            "calories": _round(sum(e.calories for e in meal_entries)),
            "protein": _round(sum(e.protein for e in meal_entries)),
            "carbs": _round(sum(e.carbs for e in meal_entries)),
            "fat": _round(sum(e.fat for e in meal_entries)),
            "target_calories": (
                round(calorie_target * share) if calorie_target else None
            ),
            "entries": [
                {
                    "id": entry.id,
                    "name": entry.name,
                    "portion": entry.portion,
                    "calories": _round(entry.calories),
                    "protein": _round(entry.protein),
                    "carbs": _round(entry.carbs),
                    "fat": _round(entry.fat),
                    "source": entry.source,
                    "recipe": entry.recipe_id,
                }
                for entry in meal_entries
            ],
        })

    # Tendance : sept derniers jours, calories consommées par jour.
    series = []
    for offset in range(6, -1, -1):
        current = day - timedelta(days=offset)
        day_total = sum(
            entry.calories
            for entry in MealEntry.objects.filter(user=user, date=current)
            .only("calories")
        )
        series.append({
            "date": current.isoformat(),
            "calories": _round(day_total),
            "logged": bool(day_total),
        })

    goal = profile.goal if profile else "maintain"

    return {
        "date": day.isoformat(),
        "goal": goal,
        "goal_label": GOAL_LABELS.get(goal, "Maintien du poids"),
        "goal_summary": GOAL_SUMMARIES.get(goal, ""),
        "profile": {
            "has_morphology": bool(profile and profile.has_morphology),
            "sex": profile.sex if profile else "",
            "age": profile.age if profile else None,
            "weight_kg": profile.weight_kg if profile else None,
            "height_cm": profile.height_cm if profile else None,
            "activity_level": profile.activity_level if profile else "",
            "bmi": _bmi(profile),
            "bmr": targets["bmr"] if targets else None,
            "tdee": targets["tdee"] if targets else None,
        },
        "targets": {
            "calories": calorie_target,
            "protein": targets["protein"] if targets else None,
            "carbs": targets["carbs"] if targets else None,
            "fat": targets["fat"] if targets else None,
        },
        "consumed": {
            "calories": calories["consumed"],
            "protein": protein["consumed"],
            "carbs": carbs["consumed"],
            "fat": fat["consumed"],
        },
        "remaining": {
            "calories": remaining_calories if calorie_target else None,
            "protein": protein["remaining"],
            "carbs": carbs["remaining"],
            "fat": fat["remaining"],
        },
        "macros": {
            "calories": calories,
            "protein": protein,
            "carbs": carbs,
            "fat": fat,
        },
        "meals": meals,
        "entry_count": len(entries),
        "insight": _insight(
            goal,
            calories,
            protein,
            remaining_calories,
            remaining_protein,
        ),
        "series": series,
    }


def recipe_entry_values(recipe, servings):
    """
    Valeurs nutritionnelles d'une portion de recette.

    `recipe.calories` et les macros sont exprimées par portion ; `servings`
    indique le nombre de portions réellement consommées.
    """
    factor = max(float(servings or 1), 0.25)

    return {
        "calories": round(recipe.calories * factor, 1),
        "protein": round(recipe.protein * factor, 1),
        "carbs": round(recipe.carbs * factor, 1),
        "fat": round(recipe.fat * factor, 1),
    }


def compute_targets_preview(profile):
    """Aperçu des objectifs, sans écriture en base."""
    return compute_targets(profile)
