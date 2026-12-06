from rest_framework import serializers

from .models import MealEntry


class MealEntrySerializer(serializers.ModelSerializer):
    meal_label = serializers.CharField(
        source="get_meal_type_display",
        read_only=True,
    )

    class Meta:
        model = MealEntry
        fields = [
            "id",
            "date",
            "meal_type",
            "meal_label",
            "name",
            "portion",
            "calories",
            "protein",
            "carbs",
            "fat",
            "source",
            "recipe",
            "created_at",
        ]
        read_only_fields = ["id", "created_at", "source", "recipe"]

    def validate_calories(self, value):
        if value is None or value < 0:
            raise serializers.ValidationError(
                "Les calories doivent être positives."
            )
        return value

    def validate(self, attrs):
        for field in ("protein", "carbs", "fat"):
            value = attrs.get(field)
            if value is not None and value < 0:
                raise serializers.ValidationError({
                    field: "Cette valeur doit être positive."
                })

        if not attrs.get("name", "").strip():
            raise serializers.ValidationError({
                "name": "Indiquez le nom de l'aliment ou du plat."
            })

        return attrs


class RecipeMealSerializer(serializers.Serializer):
    """Ajout d'une recette du catalogue au suivi du jour."""

    recipe_id = serializers.IntegerField()
    meal_type = serializers.ChoiceField(
        choices=[choice[0] for choice in MealEntry.MEAL_CHOICES],
        default="lunch",
    )
    servings = serializers.FloatField(default=1, min_value=0.25, max_value=10)
    date = serializers.DateField(required=False)
