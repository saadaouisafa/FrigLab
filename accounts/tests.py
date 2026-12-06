from django.contrib.auth import get_user_model
from django.urls import reverse

from rest_framework.test import APITestCase

from .models import FoodProfile

User = get_user_model()


class FoodProfileTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="profil",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)
        self.url = reverse("food-profile")

    def test_profile_is_created_on_first_access(self):
        self.assertFalse(FoodProfile.objects.exists())

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["diet"], "omnivore")
        self.assertEqual(FoodProfile.objects.count(), 1)

    def test_profile_can_be_updated(self):
        response = self.client.patch(
            self.url,
            {
                "diet": "vegetarian",
                "allergies": ["arachides"],
                "restrictions": ["porc"],
                "disliked_ingredients": ["coriandre"],
                "max_prep_time": 30,
                "default_servings": 3,
                "daily_calorie_target": 1800,
            },
            format="json"
        )

        self.assertEqual(response.status_code, 200)

        profile = FoodProfile.objects.get(user=self.user)

        self.assertEqual(profile.diet, "vegetarian")
        self.assertEqual(profile.allergies, ["arachides"])
        self.assertEqual(profile.max_prep_time, 30)
        self.assertEqual(profile.default_servings, 3)

    def test_lists_are_cleaned_and_deduplicated(self):
        response = self.client.patch(
            self.url,
            {"allergies": ["  Arachides  ", "arachides", "", "Lait"]},
            format="json"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["allergies"], ["Arachides", "Lait"])

    def test_non_list_value_is_rejected(self):
        response = self.client.patch(
            self.url,
            {"allergies": "arachides"},
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("allergies", response.data)

    def test_invalid_prep_time_is_rejected(self):
        response = self.client.patch(
            self.url,
            {"max_prep_time": 2},
            format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("max_prep_time", response.data)

    def test_endpoint_requires_authentication(self):
        self.client.force_authenticate(user=None)

        self.assertEqual(self.client.get(self.url).status_code, 401)

class NutritionTargetsTests(APITestCase):
    """Calcul automatique des besoins nutritionnels (module nutritionniste)."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="nutrition",
            password="MotDePasse123!"
        )
        self.client.force_authenticate(self.user)
        self.url = reverse("food-profile")

        self.morphology = {
            "age": 30,
            "sex": "male",
            "weight_kg": 80,
            "height_cm": 180,
            "activity_level": "moderate",
            "goal": "maintain",
        }

    def test_targets_are_computed_from_morphology(self):
        response = self.client.patch(
            self.url, self.morphology, format="json"
        )

        self.assertEqual(response.status_code, 200)

        # Mifflin-St Jeor : 10*80 + 6.25*180 - 5*30 + 5 = 1780 kcal
        self.assertEqual(response.data["bmr"], 1780)

        # TDEE = 1780 * 1.55 = 2759 kcal
        self.assertEqual(response.data["tdee"], 2759)
        self.assertEqual(response.data["daily_calorie_target"], 2759)

        # Protéines : 1.6 g/kg * 80 = 128 g
        self.assertEqual(response.data["daily_protein_target"], 128)
        self.assertGreater(response.data["daily_carbs_target"], 0)
        self.assertGreater(response.data["daily_fat_target"], 0)

    def test_female_formula_differs_from_male(self):
        self.client.patch(self.url, self.morphology, format="json")
        male_bmr = FoodProfile.objects.get(user=self.user).bmr

        female = dict(self.morphology, sex="female")
        self.client.patch(self.url, female, format="json")

        self.assertLess(FoodProfile.objects.get(user=self.user).bmr, male_bmr)

    def test_weight_loss_goal_lowers_calorie_target(self):
        self.client.patch(self.url, self.morphology, format="json")
        maintain = FoodProfile.objects.get(user=self.user).daily_calorie_target

        self.client.patch(
            self.url, {"goal": "lose"}, format="json"
        )
        lose = FoodProfile.objects.get(user=self.user).daily_calorie_target

        self.assertLess(lose, maintain)

    def test_targets_stay_empty_without_morphology(self):
        response = self.client.get(self.url)

        self.assertIsNone(response.data["bmr"])
        self.assertIsNone(response.data["daily_calorie_target"])

    def test_targets_are_read_only(self):
        self.client.patch(self.url, self.morphology, format="json")

        response = self.client.patch(
            self.url, {"daily_calorie_target": 5000}, format="json"
        )

        self.assertEqual(response.data["daily_calorie_target"], 2759)

    def test_invalid_age_is_rejected(self):
        response = self.client.patch(
            self.url, {"age": 5}, format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("age", response.data)
