from django.conf import settings
from django.db import models


class FoodProfile(models.Model):
    """
    Profil alimentaire de l'utilisateur (US-06).

    Il regroupe les préférences et restrictions utilisées par le moteur
    de recommandation pour filtrer et classer les recettes.
    """

    DIET_CHOICES = [
        ("omnivore", "Omnivore"),
        ("vegetarian", "Végétarien"),
        ("vegan", "Végan"),
        ("pescatarian", "Pescétarien"),
        ("halal", "Halal"),
        ("gluten_free", "Sans gluten"),
        ("lactose_free", "Sans lactose"),
    ]

    SEX_CHOICES = [
        ("male", "Homme"),
        ("female", "Femme"),
    ]

    ACTIVITY_CHOICES = [
        ("sedentary", "Sédentaire"),
        ("light", "Légère"),
        ("moderate", "Modérée"),
        ("active", "Intense"),
        ("very_active", "Très intense"),
    ]

    GOAL_CHOICES = [
        ("lose", "Perdre du poids"),
        ("maintain", "Maintenir mon poids"),
        ("gain", "Prendre du poids"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="food_profile"
    )

    diet = models.CharField(
        max_length=20,
        choices=DIET_CHOICES,
        default="omnivore"
    )

    # Données morphologiques utilisées pour estimer les besoins
    age = models.PositiveSmallIntegerField(null=True, blank=True)
    sex = models.CharField(
        max_length=10,
        choices=SEX_CHOICES,
        blank=True,
        default=""
    )
    weight_kg = models.FloatField(null=True, blank=True)
    height_cm = models.FloatField(null=True, blank=True)
    activity_level = models.CharField(
        max_length=20,
        choices=ACTIVITY_CHOICES,
        default="moderate"
    )
    goal = models.CharField(
        max_length=10,
        choices=GOAL_CHOICES,
        default="maintain"
    )

    # Valeurs calculées (Mifflin-St Jeor) — lecture seule côté API
    bmr = models.FloatField(null=True, blank=True)
    tdee = models.FloatField(null=True, blank=True)

    allergies = models.JSONField(default=list, blank=True)
    restrictions = models.JSONField(default=list, blank=True)
    disliked_ingredients = models.JSONField(default=list, blank=True)
    favorite_cuisines = models.JSONField(default=list, blank=True)

    max_prep_time = models.PositiveIntegerField(null=True, blank=True)
    default_servings = models.PositiveSmallIntegerField(default=2)

    daily_calorie_target = models.PositiveIntegerField(null=True, blank=True)
    daily_protein_target = models.PositiveIntegerField(null=True, blank=True)
    daily_carbs_target = models.PositiveIntegerField(null=True, blank=True)
    daily_fat_target = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Profil alimentaire"
        verbose_name_plural = "Profils alimentaires"

    def __str__(self):
        return f"Profil alimentaire de {self.user.username}"

    @property
    def has_morphology(self):
        """Indique si les données nécessaires au calcul sont présentes."""
        return all([self.age, self.weight_kg, self.height_cm, self.sex])

    def refresh_targets(self):
        """
        Recalcule les besoins nutritionnels (BMR, TDEE, calories, macros).
        Retourne le dictionnaire calculé, ou None si les données manquent.
        """
        from .services.nutrition import apply_targets

        return apply_targets(self)
