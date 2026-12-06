from django.conf import settings
from django.db import models


class MealEntry(models.Model):
    """
    Consommation alimentaire enregistrée par l'utilisateur.

    Chaque ligne représente un aliment ou un plat consommé à une date donnée,
    rattaché à un repas de la journée. Le suivi nutritionnel agrège ces lignes
    pour comparer les apports réels aux objectifs du profil alimentaire.
    """

    MEAL_CHOICES = [
        ("breakfast", "Petit-déjeuner"),
        ("lunch", "Déjeuner"),
        ("dinner", "Dîner"),
        ("snack", "Collation"),
    ]

    SOURCE_CHOICES = [
        ("manual", "Saisie manuelle"),
        ("recipe", "Recette FrigLab"),
        ("ingredient", "Ingrédient du frigo"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="meal_entries",
    )

    date = models.DateField(db_index=True)

    meal_type = models.CharField(
        max_length=10,
        choices=MEAL_CHOICES,
        default="lunch",
    )

    name = models.CharField(max_length=150)

    # Portion consommée, à titre indicatif dans l'interface.
    portion = models.CharField(max_length=60, blank=True)

    # Valeurs nutritionnelles de la portion réellement consommée.
    calories = models.FloatField(default=0)
    protein = models.FloatField(default=0)
    carbs = models.FloatField(default=0)
    fat = models.FloatField(default=0)

    source = models.CharField(
        max_length=12,
        choices=SOURCE_CHOICES,
        default="manual",
    )

    # Recette d'origine, lorsqu'elle a été ajoutée au suivi en un clic.
    recipe = models.ForeignKey(
        "recipes.Recipe",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="meal_entries",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Repas enregistré"
        verbose_name_plural = "Repas enregistrés"
        ordering = ["date", "created_at"]
        indexes = [models.Index(fields=["user", "date"])]

    def __str__(self):
        return f"{self.name} ({self.get_meal_type_display()}, {self.date})"
