"""
Estimation des besoins nutritionnels du profil (module « nutritionniste »).

Les besoins sont calculés à partir de l'équation de Mifflin-St Jeor :

    homme : 10 × poids(kg) + 6.25 × taille(cm) − 5 × âge + 5
    femme : 10 × poids(kg) + 6.25 × taille(cm) − 5 × âge − 161

Le métabolisme de base est ensuite multiplié par un facteur d'activité
(TDEE), puis ajusté selon l'objectif (perte, maintien, prise de masse).
"""

ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}

GOAL_CALORIE_FACTORS = {
    "lose": 0.85,
    "maintain": 1.0,
    "gain": 1.10,
}

# Apport protéique conseillé en grammes par kilo de poids corporel.
PROTEIN_PER_KG = {
    "lose": 2.0,
    "maintain": 1.6,
    "gain": 1.8,
}

FAT_CALORIE_RATIO = 0.25


def mifflin_st_jeor(weight_kg, height_cm, age, sex):
    """Métabolisme de base en kilocalories par jour."""
    base = 10 * float(weight_kg) + 6.25 * float(height_cm) - 5 * float(age)

    return base + (5 if sex == "male" else -161)


def compute_targets(profile):
    """
    Retourne les besoins estimés, ou None si les données morphologiques
    sont incomplètes.
    """
    if not all([
        profile.age,
        profile.weight_kg,
        profile.height_cm,
        profile.sex,
    ]):
        return None

    bmr = mifflin_st_jeor(
        profile.weight_kg,
        profile.height_cm,
        profile.age,
        profile.sex
    )

    activity_factor = ACTIVITY_FACTORS.get(profile.activity_level, 1.55)
    tdee = bmr * activity_factor

    goal_factor = GOAL_CALORIE_FACTORS.get(profile.goal, 1.0)
    calories = tdee * goal_factor

    protein = PROTEIN_PER_KG.get(profile.goal, 1.6) * float(profile.weight_kg)
    fat = (calories * FAT_CALORIE_RATIO) / 9
    remaining_calories = calories - (protein * 4) - (fat * 9)
    carbs = max(0, remaining_calories / 4)

    return {
        "bmr": round(bmr),
        "tdee": round(tdee),
        "daily_calorie_target": round(calories),
        "daily_protein_target": round(protein),
        "daily_carbs_target": round(carbs),
        "daily_fat_target": round(fat),
    }


def apply_targets(profile, save=True):
    """
    Calcule et enregistre les objectifs sur le profil.
    Retourne le dictionnaire des valeurs calculées (ou None).
    """
    targets = compute_targets(profile)

    if targets is None:
        return None

    for field, value in targets.items():
        setattr(profile, field, value)

    if save:
        profile.save(update_fields=[*targets.keys(), "updated_at"])

    return targets


def portion_target(profile):
    """
    Répartition des calories cibles sur trois repas principaux.
    Sert de repère pour juger de l'adéquation énergétique d'une recette.
    """
    if not profile.daily_calorie_target:
        targets = compute_targets(profile)

        if targets is None:
            return None

        return targets["daily_calorie_target"] / 3

    return float(profile.daily_calorie_target) / 3
