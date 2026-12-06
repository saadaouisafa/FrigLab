from rest_framework import serializers

from .models import Recipe, RecipeHistory

NUTRITION_LABELS = [
    ("calories", "Énergie", "kcal"),
    ("protein", "Protéines", "g"),
    ("fat", "Lipides", "g"),
    ("saturated_fat", "Acides gras saturés", "g"),
    ("carbs", "Glucides", "g"),
    ("sugars", "Sucres", "g"),
    ("fiber", "Fibres", "g"),
    ("salt", "Sel", "g"),
]


def serialize_nutrition(recipe):
    """Valeurs nutritionnelles par portion (US-08)."""
    return [
        {
            "key": key,
            "label": label,
            "unit": unit,
            "value": getattr(recipe, key),
        }
        for key, label, unit in NUTRITION_LABELS
    ]


def serialize_recipe_summary(recipe, evaluation):
    """Carte recette utilisée dans la liste et les suggestions."""
    missing = evaluation["missing"] if evaluation else []
    required_missing = [item for item in missing if not item["optional"]]

    return {
        "id": recipe.id,
        "title": recipe.title,
        "description": recipe.description,
        "category": recipe.category,
        "category_label": recipe.category_label,
        "cuisine": recipe.cuisine,
        "difficulty": recipe.difficulty,
        "difficulty_label": recipe.difficulty_label,
        "image_emoji": recipe.image_emoji,
        "prep_time": recipe.prep_time,
        "cook_time": recipe.cook_time,
        "total_time": recipe.total_time,
        "servings": recipe.servings,
        "calories": recipe.calories,
        "diet_tags": recipe.diet_tags or [],
        "match_score": evaluation["score"] if evaluation else 0,
        "score_source": (evaluation or {}).get("score_source", "rules"),
        "rule_score": (evaluation or {}).get(
            "rule_score",
            evaluation["score"] if evaluation else 0
        ),
        "nutrition_fit": round(
            ((evaluation or {}).get("features") or {}).get("calorie_fit", 0) * 100
        ),
        "available": [
            item["name"] for item in (evaluation["available"] if evaluation else [])
        ],
        "missing": missing,
        "missing_count": len(missing),
        "required_missing_count": len(required_missing),
        "ingredients_total": recipe.ingredients.count(),
    }


def serialize_recipe_detail(recipe, evaluation):
    """Fiche recette complète : ingrédients, étapes, nutrition (US-07/08/09)."""
    data = serialize_recipe_summary(recipe, evaluation)

    available_names = {
        item["name"] for item in (evaluation["available"] if evaluation else [])
    }

    data.update({
        "utensils": recipe.utensils or [],
        "nutrition": serialize_nutrition(recipe),
        "nutrition_per": "portion",
        "ingredients": [
            {
                "id": ingredient.id,
                "name": ingredient.name,
                "quantity": ingredient.quantity,
                "unit": ingredient.unit,
                "optional": ingredient.optional,
                "is_staple": ingredient.is_staple,
                "substitutes": ingredient.substitutes or [],
                "available": ingredient.name in available_names,
            }
            for ingredient in recipe.ingredients.all()
        ],
        "steps": [
            {
                "order": step.order,
                "instruction": step.instruction,
                "duration": step.duration,
            }
            for step in recipe.steps.all()
        ],
    })

    return data


class RecipeHistorySerializer(serializers.ModelSerializer):
    """Recette consultée (US-10)."""

    recipe = serializers.SerializerMethodField()

    class Meta:
        model = RecipeHistory

        fields = [
            "id",
            "recipe",
            "times_consulted",
            "last_consulted_at",
            "created_at",
        ]

        read_only_fields = fields

    def get_recipe(self, instance):
        evaluation = self.context.get("evaluations", {}).get(instance.recipe_id)

        return serialize_recipe_summary(instance.recipe, evaluation)


class RecipeSerializer(serializers.ModelSerializer):
    """Sérialiseur minimal, utile pour l'administration et les tests."""

    class Meta:
        model = Recipe

        fields = [
            "id",
            "title",
            "description",
            "category",
            "cuisine",
            "difficulty",
            "image_emoji",
            "prep_time",
            "cook_time",
            "servings",
            "diet_tags",
        ]
