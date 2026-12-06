from django.conf import settings
from django.db import models


class Recipe(models.Model):
    """
    Recette proposée par Frig'Lab (US-07, US-08).

    Les valeurs nutritionnelles sont exprimées par portion.
    """

    CATEGORY_CHOICES = [
        ("breakfast", "Petit-déjeuner"),
        ("lunch", "Déjeuner"),
        ("dinner", "Dîner"),
        ("snack", "Collation"),
    ]

    DIFFICULTY_CHOICES = [
        ("easy", "Facile"),
        ("medium", "Moyen"),
        ("hard", "Difficile"),
    ]

    DIET_TAG_CHOICES = [
        ("vegetarian", "Végétarien"),
        ("vegan", "Végan"),
        ("pescatarian", "Pescétarien"),
        ("gluten_free", "Sans gluten"),
        ("lactose_free", "Sans lactose"),
        ("halal", "Halal"),
    ]

    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default="lunch"
    )
    cuisine = models.CharField(max_length=60, blank=True)
    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="easy"
    )

    prep_time = models.PositiveIntegerField(default=10)
    cook_time = models.PositiveIntegerField(default=0)
    servings = models.PositiveSmallIntegerField(default=2)

    image_emoji = models.CharField(max_length=8, default="🍲")

    calories = models.FloatField(default=0)
    protein = models.FloatField(default=0)
    fat = models.FloatField(default=0)
    saturated_fat = models.FloatField(default=0)
    carbs = models.FloatField(default=0)
    sugars = models.FloatField(default=0)
    fiber = models.FloatField(default=0)
    salt = models.FloatField(default=0)

    utensils = models.JSONField(default=list, blank=True)
    diet_tags = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    @property
    def total_time(self):
        return self.prep_time + self.cook_time

    @property
    def category_label(self):
        return self.get_category_display()

    @property
    def difficulty_label(self):
        return self.get_difficulty_display()


class RecipeIngredient(models.Model):
    """
    Ingrédient nécessaire à une recette.

    `optional` : ingrédient non bloquant (garniture, épice).
    `is_staple` : produit de base supposé présent (sel, poivre, huile).
    `substitutes` : alternatives proposées si l'ingrédient manque.
    """

    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="ingredients"
    )

    name = models.CharField(max_length=120)
    quantity = models.FloatField(default=1)
    unit = models.CharField(max_length=30, blank=True)
    category = models.CharField(max_length=30, blank=True)

    optional = models.BooleanField(default=False)
    is_staple = models.BooleanField(default=False)
    substitutes = models.JSONField(default=list, blank=True)

    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.name} ({self.quantity} {self.unit})".strip()


class RecipeStep(models.Model):
    """Étape de préparation d'une recette (US-08)."""

    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="steps"
    )

    order = models.PositiveSmallIntegerField(default=1)
    instruction = models.TextField()
    duration = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Durée indicative en minutes"
    )

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return f"Étape {self.order} — {self.recipe.title}"


class RecipeHistory(models.Model):
    """
    Historique des recettes consultées par un utilisateur (US-10).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recipe_history"
    )

    recipe = models.ForeignKey(
        Recipe,
        on_delete=models.CASCADE,
        related_name="history_entries"
    )

    times_consulted = models.PositiveIntegerField(default=1)
    last_consulted_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_consulted_at"]
        unique_together = ("user", "recipe")
        verbose_name_plural = "Historique des recettes"

    def __str__(self):
        return f"{self.user.username} — {self.recipe.title}"
