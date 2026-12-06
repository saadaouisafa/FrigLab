from pathlib import Path
from unittest import mock
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from rest_framework.test import APITestCase

from accounts.models import FoodProfile
from ingredients.models import Ingredient
from shopping.models import ShoppingItem

from recipes.ml import ranker
from recipes.ml.dataset import relevance_label
from recipes.ml.features import FEATURE_NAMES, build_features
from recipes.services.recommender import canonical_name

from .models import Recipe, RecipeHistory, RecipeIngredient, RecipeStep

User = get_user_model()


def create_recipe(title, category="lunch", diet_tags=None, ingredients=None,
                  prep_time=10, cook_time=0):
    recipe = Recipe.objects.create(
        title=title,
        description=f"Description de {title}",
        category=category,
        prep_time=prep_time,
        cook_time=cook_time,
        servings=2,
        calories=320,
        protein=12,
        fat=10,
        saturated_fat=2,
        carbs=30,
        sugars=5,
        fiber=4,
        salt=0.8,
        utensils=["Couteau", "Poêle"],
        diet_tags=diet_tags or [],
    )

    for index, ingredient in enumerate(ingredients or []):
        RecipeIngredient.objects.create(
            recipe=recipe,
            name=ingredient["name"],
            quantity=ingredient.get("quantity", 1),
            unit=ingredient.get("unit", "pièce"),
            optional=ingredient.get("optional", False),
            is_staple=ingredient.get("is_staple", False),
            substitutes=ingredient.get("substitutes", []),
            order=index,
        )

    RecipeStep.objects.create(
        recipe=recipe,
        order=1,
        instruction="Préparer la recette.",
        duration=5
    )

    return recipe


class RecipeSuggestionTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="testeur",
            email="testeur@example.com",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)

        Ingredient.objects.create(user=self.user, name="Tomate", quantity=3)
        Ingredient.objects.create(user=self.user, name="Œufs", quantity=4)
        Ingredient.objects.create(user=self.user, name="Oignon", quantity=2)

        self.salad = create_recipe(
            "Salade de tomates",
            ingredients=[
                {"name": "Tomate", "quantity": 2},
                {"name": "Oignon", "quantity": 1},
                {"name": "Sel", "is_staple": True},
            ],
            diet_tags=["vegan", "gluten_free"]
        )
        self.omelette = create_recipe(
            "Omelette",
            ingredients=[
                {"name": "Œufs", "quantity": 4},
                {"name": "Tomate", "quantity": 1},
                {"name": "Fromage", "quantity": 50, "unit": "g"},
            ],
            diet_tags=["vegetarian"]
        )
        self.chicken = create_recipe(
            "Poulet rôti",
            ingredients=[
                {"name": "Blanc de poulet", "quantity": 300, "unit": "g"},
                {"name": "Riz", "quantity": 150, "unit": "g"},
            ],
            diet_tags=["halal"]
        )

    def test_suggestions_return_three_recipes_sorted_by_score(self):
        response = self.client.get(
            reverse("recipe-suggestions"),
            {"limit": 3}
        )

        self.assertEqual(response.status_code, 200)
        recipes = response.data["recipes"]

        self.assertEqual(len(recipes), 3)

        scores = [recipe["match_score"] for recipe in recipes]
        self.assertEqual(scores, sorted(scores, reverse=True))

        # La salade utilise les ingrédients disponibles : elle doit rester
        # en tête, que le classement vienne du modèle ou des règles.
        self.assertEqual(recipes[0]["title"], "Salade de tomates")
        self.assertGreaterEqual(recipes[0]["match_score"], 80)
        self.assertIn(recipes[0]["score_source"], {"ml", "rules"})

    def test_suggestions_expose_missing_ingredients(self):
        response = self.client.get(reverse("recipe-suggestions"))
        omelette = next(
            recipe for recipe in response.data["recipes"]
            if recipe["title"] == "Omelette"
        )

        missing_names = [item["name"] for item in omelette["missing"]]

        self.assertIn("Fromage", missing_names)
        self.assertEqual(omelette["missing_count"], 1)

    def test_vegan_diet_excludes_recipes_with_animal_products(self):
        profile = FoodProfile.objects.get_or_create(user=self.user)[0]
        profile.diet = "vegan"
        profile.save()

        response = self.client.get(reverse("recipe-suggestions"), {"limit": 5})
        titles = [recipe["title"] for recipe in response.data["recipes"]]

        self.assertIn("Salade de tomates", titles)
        self.assertNotIn("Omelette", titles)
        self.assertNotIn("Poulet rôti", titles)

    def test_allergy_excludes_recipe(self):
        profile = FoodProfile.objects.get_or_create(user=self.user)[0]
        profile.allergies = ["œuf"]
        profile.save()

        response = self.client.get(reverse("recipe-suggestions"), {"limit": 5})
        titles = [recipe["title"] for recipe in response.data["recipes"]]

        self.assertNotIn("Omelette", titles)

    def test_max_prep_time_filters_recipes(self):
        slow_recipe = create_recipe(
            "Ratatouille longue",
            prep_time=40,
            cook_time=30,
            ingredients=[{"name": "Tomate", "quantity": 4}]
        )

        profile = FoodProfile.objects.get_or_create(user=self.user)[0]
        profile.max_prep_time = 20
        profile.save()

        response = self.client.get(reverse("recipe-suggestions"), {"limit": 5})
        titles = [recipe["title"] for recipe in response.data["recipes"]]

        self.assertNotIn(slow_recipe.title, titles)

    def test_suggestions_are_filtered_by_category(self):
        response = self.client.get(
            reverse("recipe-suggestions"),
            {"category": "dinner"}
        )

        for recipe in response.data["recipes"]:
            self.assertEqual(recipe["category"], "dinner")


class RecipeDetailTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="detail",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)

        Ingredient.objects.create(user=self.user, name="Tomate", quantity=2)

        self.recipe = create_recipe(
            "Recette détaillée",
            ingredients=[
                {"name": "Tomate", "quantity": 2},
                {"name": "Feta", "quantity": 50, "unit": "g",
                 "substitutes": ["Fromage frais"]},
            ],
            diet_tags=["vegetarian"]
        )

    def test_detail_returns_steps_nutrition_and_availability(self):
        response = self.client.get(
            reverse("recipe-detail", args=[self.recipe.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["steps"]), 1)
        self.assertIn("nutrition", response.data)
        self.assertTrue(
            any(item["label"] == "Énergie" for item in response.data["nutrition"])
        )

        available = {
            item["name"]: item["available"]
            for item in response.data["ingredients"]
        }

        self.assertTrue(available["Tomate"])
        self.assertFalse(available["Feta"])

        self.assertEqual(response.data["missing"][0]["name"], "Feta")
        self.assertEqual(
            response.data["missing"][0]["substitutes"],
            ["Fromage frais"]
        )

    def test_detail_records_history(self):
        self.client.get(reverse("recipe-detail", args=[self.recipe.id]))
        self.client.get(reverse("recipe-detail", args=[self.recipe.id]))

        entry = RecipeHistory.objects.get(user=self.user, recipe=self.recipe)

        self.assertEqual(entry.times_consulted, 2)

    def test_history_can_be_listed_and_deleted(self):
        self.client.get(reverse("recipe-detail", args=[self.recipe.id]))

        listing = self.client.get(reverse("recipe-history"))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(
            listing.data["results"][0]["recipe"]["title"],
            "Recette détaillée"
        )

        entry_id = listing.data["results"][0]["id"]
        deletion = self.client.delete(
            reverse("recipe-history-detail", args=[entry_id])
        )

        self.assertEqual(deletion.status_code, 204)
        self.assertFalse(RecipeHistory.objects.exists())


class RecipeShoppingListTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="courses",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)

        Ingredient.objects.create(user=self.user, name="Tomate", quantity=2)

        self.recipe = create_recipe(
            "Recette courses",
            ingredients=[
                {"name": "Tomate", "quantity": 2},
                {"name": "Feta", "quantity": 100, "unit": "g"},
                {"name": "Basilic", "quantity": 1, "unit": "bouquet",
                 "optional": True},
            ]
        )

    def test_missing_ingredients_are_added_to_shopping_list(self):
        response = self.client.post(
            reverse("recipe-shopping-list", args=[self.recipe.id])
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["created"], 1)

        item = ShoppingItem.objects.get(user=self.user, name="Feta")
        self.assertEqual(float(item.quantity), 100)
        self.assertEqual(item.unit, "g")

        # L'ingrédient disponible et l'ingrédient facultatif sont ignorés.
        self.assertEqual(ShoppingItem.objects.count(), 1)

    def test_existing_shopping_item_is_updated(self):
        ShoppingItem.objects.create(
            user=self.user,
            name="feta",
            quantity=50,
            unit="g"
        )

        response = self.client.post(
            reverse("recipe-shopping-list", args=[self.recipe.id])
        )

        self.assertEqual(response.data["updated"], 1)
        self.assertEqual(ShoppingItem.objects.count(), 1)

        item = ShoppingItem.objects.get(user=self.user)
        self.assertEqual(float(item.quantity), 150)

    def test_endpoints_require_authentication(self):
        self.client.force_authenticate(user=None)

        self.assertEqual(
            self.client.get(reverse("recipe-suggestions")).status_code,
            401
        )
        self.assertEqual(
            self.client.post(
                reverse("recipe-shopping-list", args=[self.recipe.id])
            ).status_code,
            401
        )

class SeededCatalogueTests(APITestCase):
    """Vérifie le catalogue livré et l'alignement FR/EN des ingrédients."""

    def setUp(self):
        call_command("seed_recipes", verbosity=0)

        self.user = User.objects.create_user(
            username="catalogue",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)

    def test_catalogue_is_complete(self):
        self.assertEqual(Recipe.objects.count(), 15)

        for recipe in Recipe.objects.all():
            self.assertTrue(recipe.ingredients.exists(), recipe.title)
            self.assertTrue(recipe.steps.exists(), recipe.title)
            self.assertGreater(recipe.calories, 0, recipe.title)

    def test_seed_is_idempotent(self):
        call_command("seed_recipes", verbosity=0)

        self.assertEqual(Recipe.objects.count(), 15)
        self.assertEqual(
            RecipeIngredient.objects.filter(
                recipe__title="Salade de fruits frais"
            ).count(),
            6
        )

    def test_english_detection_names_match_french_recipes(self):
        # Le modèle YOLO renvoie « tomato », « egg » : l'alias doit
        # correspondre aux recettes nommées « Tomate » et « Œufs ».
        Ingredient.objects.create(user=self.user, name="tomato", quantity=4)
        Ingredient.objects.create(user=self.user, name="egg", quantity=6)

        response = self.client.get(reverse("recipe-suggestions"), {"limit": 5})
        titles = [recipe["title"] for recipe in response.data["recipes"]]

        self.assertIn("Salade tomate, concombre et oignon", titles)
        self.assertIn("Omelette aux légumes", titles)

class MlFeatureTests(APITestCase):
    """Variables explicatives et barème de pertinence du modèle."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="features",
            password="MotDePasse123!"
        )
        self.recipe = create_recipe(
            "Recette test ML",
            ingredients=[
                {"name": "Tomate", "quantity": 2},
                {"name": "Feta", "quantity": 50, "unit": "g"},
                {"name": "Sel", "is_staple": True},
            ]
        )

    def test_features_measure_inventory_coverage(self):
        features = build_features(
            self.recipe,
            inventory_keys={canonical_name("Tomate")},
            disliked_keys=set(),
            target_calories=400,
            max_prep_time=None
        )

        self.assertAlmostEqual(features["required_coverage"], 0.5)
        self.assertEqual(features["required_matched"], 1.0)
        self.assertEqual(features["required_missing"], 1.0)
        self.assertEqual(set(features.keys()), set(FEATURE_NAMES))

    def test_calorie_fit_is_maximal_at_target(self):
        available = {canonical_name("Tomate"), canonical_name("Feta")}

        close = build_features(
            self.recipe, available, set(), target_calories=320
        )
        far = build_features(
            self.recipe, available, set(), target_calories=900
        )

        self.assertAlmostEqual(close["calorie_fit"], 1.0)
        self.assertLess(far["calorie_fit"], close["calorie_fit"])

    def test_relevance_label_rewards_available_ingredients(self):
        full = build_features(
            self.recipe,
            {canonical_name("Tomate"), canonical_name("Feta")},
            set(),
            target_calories=320
        )
        empty = build_features(
            self.recipe, set(), set(), target_calories=320
        )

        self.assertGreater(
            relevance_label(full),
            relevance_label(empty)
        )


class HybridScoringTests(APITestCase):
    """Le modèle classe les recettes, avec repli sur les règles."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="hybride",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)

        Ingredient.objects.create(user=self.user, name="Tomate", quantity=4)

        self.recipe = create_recipe(
            "Salade complète",
            ingredients=[
                {"name": "Tomate", "quantity": 2},
                {"name": "Oignon", "quantity": 1},
            ],
            diet_tags=["vegan"]
        )

    def test_score_source_reports_registry(self):
        response = self.client.get(reverse("recipe-suggestions"))
        recipe = response.data["recipes"][0]

        self.assertIn(recipe["score_source"], {"ml", "rules"})
        self.assertIn("rule_score", recipe)
        self.assertIn("nutrition_fit", recipe)

    def test_model_scores_when_artifact_is_available(self):
        if not ranker.is_available():
            self.skipTest("Artefact du modèle absent : exécutez train_recipe_model.")

        response = self.client.get(reverse("recipe-suggestions"))
        recipe = response.data["recipes"][0]

        self.assertEqual(recipe["score_source"], "ml")
        self.assertGreaterEqual(recipe["match_score"], 0)
        self.assertLessEqual(recipe["match_score"], 100)

    def test_fallback_to_rules_without_artifact(self):
        with mock.patch.object(
            ranker, "MODEL_PATH", Path("artefact_inexistant.pkl")
        ), mock.patch.object(ranker, "_loaded", False), mock.patch.object(
            ranker, "_model", None
        ):
            response = self.client.get(reverse("recipe-suggestions"))

        recipe = response.data["recipes"][0]

        self.assertEqual(recipe["score_source"], "rules")
        # 1 ingrédient requis sur 2 disponibles -> 50 % par les règles.
        self.assertEqual(recipe["match_score"], 50)


    def test_model_info_endpoint(self):
        response = self.client.get(reverse("recipe-model-info"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("available", response.data)
        self.assertEqual(response.data["fallback"], "rules")
        self.assertIn(response.data["available"], [True, False])
    def test_trained_model_quality(self):
        if not ranker.is_available():
            self.skipTest("Artefact du modèle absent : exécutez train_recipe_model.")

        metadata = ranker.metadata()

        self.assertLess(metadata["mae"], 8)
        self.assertGreater(metadata["r2"], 0.8)
        self.assertEqual(metadata["feature_names"], FEATURE_NAMES)
