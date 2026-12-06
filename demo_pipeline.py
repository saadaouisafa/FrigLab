"""Chaine complete : photo du refrigerateur -> ingredients -> recettes.

Les deux modeles sont appeles l'un apres l'autre :
  1. YOLO11  : detection des ingredients sur la photo (`ingredients/ai/weights/best.pt`)
  2. Modele de classement : prediction de la pertinence des recettes
     (`recipes/ml/artifacts/recipe_ranker.pkl`)

Aucune ecriture en base : l'inventaire detecte est utilise en memoire.

Usage :
    python manage.py shell -c "exec(open('demo_pipeline.py', encoding='utf-8').read())"
    (modifier IMAGE_PATH / USERNAME ci-dessous)
"""

from django.contrib.auth.models import User

from ingredients.ai.detector import detect_ingredients
from recipes.models import Recipe
from recipes.services.recommender import (
    apply_ml_scores,
    build_disliked_names,
    build_forbidden_names,
    canonical_name,
    diet_is_compatible,
    evaluate_recipe,
    get_food_profile,
    is_time_compatible,
)

IMAGE_PATH = "ml_training/dataset/test/images/1685518156922_jpg.rf.3e4e64aab6f955f00b9f63e0153756b8.jpg"
USERNAME = "test"
LIMIT = 3

print("=" * 64)
print(" ETAPE 1 — Detection des ingredients (YOLO11)")
print("=" * 64)
print(f" Image : {IMAGE_PATH}")

detections = detect_ingredients(IMAGE_PATH)

if not detections:
    print(" Aucun ingredient detecte (essayez une autre photo ou baissez le seuil).")
else:
    for item in sorted(detections, key=lambda d: -d["confidence_score"]):
        print(f"   - {item['name']:<18} {item['confidence_score']:>6.2f} %")

# Inventaire en memoire : {cle canonique: {...}}
inventory = {}
for item in detections:
    key = canonical_name(item["name"])
    entry = inventory.setdefault(
        key, {"name": item["name"], "quantity": 0.0, "unit": "pièce"}
    )
    entry["quantity"] += 1

print(f"\n Inventaire detecte : {len(inventory)} ingredient(s) unique(s)")

print()
print("=" * 64)
print(" ETAPE 2 — Prediction des recettes (regles + modele ML)")
print("=" * 64)

user = User.objects.get(username=USERNAME)
profile = get_food_profile(user)
forbidden = build_forbidden_names(profile)
disliked = build_disliked_names(profile)

results = []
for recipe in Recipe.objects.prefetch_related("ingredients", "steps"):
    if not diet_is_compatible(recipe, profile) or not is_time_compatible(recipe, profile):
        continue

    evaluation = evaluate_recipe(
        recipe, inventory, profile, forbidden=forbidden, disliked=disliked
    )
    if evaluation is None:
        continue

    results.append({"recipe": recipe, **evaluation})

apply_ml_scores(results, profile, inventory, disliked)

results.sort(
    key=lambda item: (
        -item["score"],
        -item["rule_score"],
        item["missing_count"],
        item["recipe"].total_time,
        item["recipe"].title,
    )
)

print(f" Profil    : {profile.get_diet_display()} | {profile.daily_calorie_target} kcal/jour")
print(f" Candidats : {len(results)} recettes evaluees\n")

for rank, item in enumerate(results[:LIMIT], start=1):
    recipe = item["recipe"]
    manquants = ", ".join(entry["name"] for entry in item["missing"]) or "aucun"
    print(f" {rank}. {recipe.title}")
    print(
        f"    score {item['score']}/100 (source: {item['score_source']}, "
        f"regles: {item['rule_score']}) | {recipe.total_time} min | "
        f"{recipe.calories:.0f} kcal/portion"
    )
    print(f"    manquants : {manquants}")
    print()
