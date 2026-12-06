from datetime import timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import FoodProfile
from recipes.models import Recipe

from .models import MealEntry
from .services import build_day


class NutritionDayTests(APITestCase):
    """Suivi nutritionnel : objectifs, restes et détail par repas."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="nutrition",
            password="MotDePasse2026!",
        )

        self.profile = FoodProfile.objects.create(
            user=self.user,
            age=25,
            sex="female",
            weight_kg=70,
            height_cm=168,
            activity_level="moderate",
            goal="lose",
        )
        self.profile.refresh_targets()

        self.client.force_authenticate(user=self.user)
        self.day = timezone.localdate()

    def test_day_returns_personalised_targets(self):
        response = self.client.get(reverse("nutrition-day"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.data

        self.assertEqual(data["goal"], "lose")
        self.assertEqual(data["goal_label"], "Perte de poids")
        self.assertTrue(data["profile"]["has_morphology"])
        self.assertGreater(data["targets"]["calories"], 0)
        self.assertGreater(data["targets"]["protein"], 0)

        # Perte de poids : objectif calorique sous le TDEE.
        self.assertLess(data["targets"]["calories"], data["profile"]["tdee"])

    def test_remaining_calories_decrease_with_entries(self):
        MealEntry.objects.create(
            user=self.user,
            date=self.day,
            meal_type="lunch",
            name="Riz au poulet",
            calories=650,
            protein=40,
            carbs=70,
            fat=18,
        )

        data = self.client.get(reverse("nutrition-day")).data
        target = data["targets"]["calories"]

        self.assertEqual(data["consumed"]["calories"], 650)
        self.assertEqual(data["remaining"]["calories"], round(target - 650, 1))
        self.assertEqual(data["entry_count"], 1)

        lunch = next(meal for meal in data["meals"] if meal["type"] == "lunch")
        self.assertEqual(lunch["calories"], 650)
        self.assertEqual(len(lunch["entries"]), 1)

    def test_day_without_profile_still_answers(self):
        other = User.objects.create_user(username="sansprofil", password="X2026!profil")
        self.client.force_authenticate(user=other)

        response = self.client.get(reverse("nutrition-day"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["profile"]["has_morphology"])
        self.assertIsNone(response.data["targets"]["calories"])
        self.assertIn("profil alimentaire", response.data["insight"])

    def test_series_covers_seven_days(self):
        MealEntry.objects.create(
            user=self.user,
            date=self.day - timedelta(days=2),
            meal_type="dinner",
            name="Soupe",
            calories=300,
        )

        data = self.client.get(reverse("nutrition-day")).data

        self.assertEqual(len(data["series"]), 7)
        self.assertEqual(data["series"][-1]["date"], self.day.isoformat())
        self.assertEqual(data["series"][4]["calories"], 300)


class MealEntryApiTests(APITestCase):
    """CRUD des repas et ajout d'une recette au suivi."""

    def setUp(self):
        self.user = User.objects.create_user(username="repas", password="Repas2026!")
        FoodProfile.objects.create(
            user=self.user,
            age=30,
            sex="male",
            weight_kg=80,
            height_cm=180,
            goal="maintain",
        ).refresh_targets()

        self.client.force_authenticate(user=self.user)

    def test_create_entry_returns_updated_day(self):
        response = self.client.post(
            reverse("meal-list"),
            {
                "date": timezone.localdate().isoformat(),
                "meal_type": "breakfast",
                "name": "Yaourt et fruits",
                "calories": 320,
                "protein": 18,
                "carbs": 40,
                "fat": 9,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["entry"]["name"], "Yaourt et fruits")
        self.assertEqual(response.data["day"]["consumed"]["calories"], 320)

    def test_entry_is_scoped_to_owner(self):
        entry = MealEntry.objects.create(
            user=self.user,
            date=timezone.localdate(),
            meal_type="lunch",
            name="Salade",
            calories=200,
        )

        intruder = User.objects.create_user(username="intrus", password="Intrus2026!")
        self.client.force_authenticate(user=intruder)

        response = self.client.get(reverse("meal-detail", args=[entry.pk]))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_entry_returns_updated_day(self):
        entry = MealEntry.objects.create(
            user=self.user,
            date=timezone.localdate(),
            meal_type="dinner",
            name="Pâtes",
            calories=500,
        )

        response = self.client.delete(reverse("meal-detail", args=[entry.pk]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["day"]["entry_count"], 0)
        self.assertFalse(MealEntry.objects.filter(pk=entry.pk).exists())

    def test_log_recipe_as_meal(self):
        recipe = Recipe.objects.create(
            title="Omelette aux champignons",
            calories=320,
            protein=22,
            carbs=6,
            fat=23,
            servings=2,
        )

        response = self.client.post(
            reverse("meal-from-recipe"),
            {
                "recipe_id": recipe.pk,
                "meal_type": "dinner",
                "servings": 2,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["entry"]["source"], "recipe")
        self.assertEqual(response.data["entry"]["calories"], 640)

    def test_invalid_entry_is_rejected(self):
        response = self.client.post(
            reverse("meal-list"),
            {
                "date": timezone.localdate().isoformat(),
                "meal_type": "lunch",
                "name": "   ",
                "calories": 100,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)


class BuildDayTests(APITestCase):
    """Le service de la journée reste utilisable sans requête HTTP."""

    def test_insight_mentions_overflow(self):
        user = User.objects.create_user(username="depassement", password="Dep2026!")
        FoodProfile.objects.create(
            user=user,
            age=40,
            sex="female",
            weight_kg=65,
            height_cm=165,
            activity_level="sedentary",
            goal="lose",
        ).refresh_targets()

        MealEntry.objects.create(
            user=user,
            date=timezone.localdate(),
            meal_type="dinner",
            name="Repas très riche",
            calories=4000,
        )

        data = build_day(user)

        self.assertLess(data["remaining"]["calories"], 0)
        self.assertIn("dépassez", data["insight"])
