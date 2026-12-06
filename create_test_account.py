"""Cree (ou remet a zero) un compte de demonstration pret a tester.

Usage :
    python manage.py shell -c "exec(open('create_test_account.py', encoding='utf-8').read())"
"""

from collections import OrderedDict
from datetime import timedelta

from accounts.models import FoodProfile
from django.contrib.auth.models import User
from django.utils import timezone
from ingredients.models import Ingredient
from nutrition.models import MealEntry
from recipes.models import Recipe

USERNAME = "test"
PASSWORD = "FrigLab2026!"
EMAIL = "test@friglab.local"

user, created = User.objects.get_or_create(
    username=USERNAME,
    defaults={"email": EMAIL, "first_name": "Compte", "last_name": "Test"},
)
user.email = EMAIL
user.is_active = True
user.set_password(PASSWORD)
user.save()

profile, _ = FoodProfile.objects.get_or_create(user=user)
profile.diet = "omnivore"
profile.sex = "female"
profile.age = 30
profile.weight_kg = 65
profile.height_cm = 168
profile.activity_level = "moderate"
profile.goal = "lose"
profile.default_servings = 2
profile.max_prep_time = 45
profile.allergies = ["Arachides"]
profile.restrictions = []
profile.disliked_ingredients = ["Champignon"]
profile.favorite_cuisines = ["Française", "Méditerranéenne"]
profile.refresh_targets()
profile.save()

# Inventaire de depart pour que les suggestions soient pertinentes
Ingredient.objects.filter(user=user).delete()
initial = [
    ("Tomate", 4, "pièce", "vegetables"),
    ("Œufs", 6, "pièce", "other"),
    ("Oignon", 2, "pièce", "vegetables"),
    ("Lait", 1, "litre", "dairy"),
    ("Riz", 500, "gramme", "grains"),
    ("Fromage râpé", 100, "gramme", "dairy"),
]
for name, quantity, unit, category in initial:
    Ingredient.objects.create(
        user=user, name=name, quantity=quantity, unit=unit, category=category
    )

# Suivi nutritionnel de demonstration : deux journees de repas coherentes
# avec l'objectif du profil, pour que la fenetre de suivi ne soit pas vide.
MealEntry.objects.filter(user=user).delete()

today = timezone.localdate()
demo_meals = OrderedDict([
    (0, [
        ("breakfast", "Flocons d'avoine, lait et banane", "1 bol", 380, 15, 62, 7),
        ("lunch", "Riz au poulet et tomates", "1 assiette", 620, 42, 68, 16),
        ("snack", "Yaourt nature et amandes", "1 pot", 210, 12, 12, 13),
    ]),
    (1, [
        ("breakfast", "Œufs brouillés et pain complet", "2 œufs", 410, 24, 30, 21),
        ("lunch", "Salade de lentilles", "1 assiette", 480, 26, 58, 13),
        ("dinner", "Soupe de légumes et fromage", "1 bol", 350, 20, 24, 18),
    ]),
    (2, [
        ("breakfast", "Smoothie lait-avoine", "1 verre", 290, 11, 38, 10),
        ("lunch", "Pâtes complètes aux légumes", "1 assiette", 560, 22, 82, 14),
        ("dinner", "Omelette aux champignons", "2 parts", 430, 28, 8, 30),
    ]),
])

for days_ago, meals in demo_meals.items():
    day = today - timedelta(days=days_ago)

    for meal_type, name, portion, calories, protein, carbs, fat in meals:
        MealEntry.objects.create(
            user=user,
            date=day,
            meal_type=meal_type,
            name=name,
            portion=portion,
            calories=calories,
            protein=protein,
            carbs=carbs,
            fat=fat,
            source="manual",
        )

print("=" * 56)
print("  COMPTE DE TEST PRET")
print("=" * 56)
print(f"  Identifiant  : {USERNAME}")
print(f"  Mot de passe : {PASSWORD}")
print(f"  Email        : {EMAIL}")
print(f"  Cree         : {created}")
print(f"  Ingrédients  : {Ingredient.objects.filter(user=user).count()}")
print(f"  Recettes     : {Recipe.objects.count()}")
print(f"  Repas suivis : {MealEntry.objects.filter(user=user).count()}")
print(
    f"  Objectifs    : {profile.daily_calorie_target} kcal | "
    f"{profile.daily_protein_target} g prot. | "
    f"{profile.daily_carbs_target} g gluc. | "
    f"{profile.daily_fat_target} g lip."
)
print("=" * 56)
