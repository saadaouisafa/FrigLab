from django.core.management.base import BaseCommand
from django.db import transaction

from recipes.models import Recipe, RecipeIngredient, RecipeStep
from recipes.seed_data import RECIPES


class Command(BaseCommand):
    help = "Charge le catalogue de recettes Frig'Lab (commande idempotente)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Supprime les recettes qui ne font pas partie du catalogue livré."
        )

    @transaction.atomic
    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0
        titles = []

        for data in RECIPES:
            titles.append(data["title"])

            defaults = {
                "description": data.get("description", ""),
                "category": data.get("category", "lunch"),
                "cuisine": data.get("cuisine", ""),
                "difficulty": data.get("difficulty", "easy"),
                "prep_time": data.get("prep_time", 10),
                "cook_time": data.get("cook_time", 0),
                "servings": data.get("servings", 2),
                "image_emoji": data.get("image_emoji", "🍲"),
                "utensils": data.get("utensils", []),
                "diet_tags": data.get("diet_tags", []),
            }

            defaults.update(data.get("nutrition", {}))

            recipe, created = Recipe.objects.update_or_create(
                title=data["title"],
                defaults=defaults
            )

            if created:
                created_count += 1
            else:
                updated_count += 1

            recipe.ingredients.all().delete()
            recipe.steps.all().delete()

            RecipeIngredient.objects.bulk_create([
                RecipeIngredient(
                    recipe=recipe,
                    name=ingredient["name"],
                    quantity=ingredient.get("quantity", 1),
                    unit=ingredient.get("unit", ""),
                    category=ingredient.get("category", ""),
                    optional=ingredient.get("optional", False),
                    is_staple=ingredient.get("is_staple", False),
                    substitutes=ingredient.get("substitutes", []),
                    order=index,
                )
                for index, ingredient in enumerate(data["ingredients"])
            ])

            RecipeStep.objects.bulk_create([
                RecipeStep(
                    recipe=recipe,
                    order=index + 1,
                    instruction=step["instruction"],
                    duration=step.get("duration"),
                )
                for index, step in enumerate(data["steps"])
            ])

        removed_count = 0

        if options["reset"]:
            removed_count = Recipe.objects.exclude(title__in=titles).delete()[0]

        self.stdout.write(self.style.SUCCESS(
            f"Catalogue chargé : {created_count} créée(s), "
            f"{updated_count} mise(s) à jour, {removed_count} supprimée(s)."
        ))
