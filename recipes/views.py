from decimal import Decimal

from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from shopping.models import ShoppingItem

from .models import Recipe, RecipeHistory
from .serializers import (
    RecipeHistorySerializer,
    serialize_recipe_detail,
    serialize_recipe_summary,
)
from .services.recommender import (
    apply_ml_scores,
    build_disliked_names,
    build_forbidden_names,
    build_inventory,
    canonical_name,
    diet_is_compatible,
    evaluate_recipe,
    get_food_profile,
    is_time_compatible,
    recommend_recipes,
)


def build_evaluation_context(user):
    """Charge le profil alimentaire et l'inventaire une seule fois."""
    profile = get_food_profile(user)

    return {
        "profile": profile,
        "inventory": build_inventory(user),
        "forbidden": build_forbidden_names(profile),
        "disliked": build_disliked_names(profile),
    }


def evaluate(recipe, context):
    return evaluate_recipe(
        recipe,
        context["inventory"],
        context["profile"],
        forbidden=context["forbidden"],
        disliked=context["disliked"],
    )


def parse_limit(raw_value, default=3, maximum=10):
    try:
        value = int(raw_value)
    except (TypeError, ValueError):
        return default

    return max(1, min(maximum, value))


# ==========================================
# LISTE ET SUGGESTIONS (US-07)
# ==========================================

class RecipeListView(APIView):
    """
    Toutes les recettes, classées selon leur compatibilité avec
    l'inventaire de l'utilisateur.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        category = request.query_params.get("category")
        search = (request.query_params.get("search") or "").strip()

        queryset = Recipe.objects.prefetch_related("ingredients", "steps")

        if category and category != "all":
            queryset = queryset.filter(category=category)

        if search:
            queryset = queryset.filter(title__icontains=search)

        context = build_evaluation_context(request.user)

        evaluated = []

        for recipe in queryset:
            if not diet_is_compatible(recipe, context["profile"]):
                continue

            evaluation = evaluate(recipe, context)

            if evaluation is None:
                continue

            evaluated.append({"recipe": recipe, **evaluation})

        apply_ml_scores(
            evaluated,
            context["profile"],
            context["inventory"],
            context["disliked"]
        )

        evaluated.sort(
            key=lambda item: (
                -item["score"],
                -item["rule_score"],
                item["missing_count"],
                item["recipe"].title,
            )
        )

        recipes = [
            serialize_recipe_summary(item["recipe"], item)
            for item in evaluated
        ]

        return Response({
            "count": len(recipes),
            "recipes": recipes,
        })


class RecipeSuggestionView(APIView):
    """
    Génère les meilleures suggestions de recettes pour l'utilisateur (US-07).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = parse_limit(request.query_params.get("limit"), default=3)
        category = request.query_params.get("category")

        if category in ("", "all"):
            category = None

        results, profile, _ = recommend_recipes(
            request.user,
            limit=limit,
            category=category
        )

        recipes = [
            serialize_recipe_summary(item["recipe"], item)
            for item in results
        ]

        return Response({
            "count": len(recipes),
            "limit": limit,
            "profile": {
                "diet": profile.diet,
                "diet_label": profile.get_diet_display(),
                "allergies": profile.allergies,
                "restrictions": profile.restrictions,
                "disliked_ingredients": profile.disliked_ingredients,
                "max_prep_time": profile.max_prep_time,
            },
            "recipes": recipes,
        })


# ==========================================
# FICHE RECETTE (US-08, US-09)
# ==========================================

class RecipeDetailView(APIView):
    """
    Détail d'une recette : ingrédients disponibles/manquants, étapes,
    informations nutritionnelles. La consultation est enregistrée (US-10).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        recipe = get_object_or_404(
            Recipe.objects.prefetch_related("ingredients", "steps"),
            pk=pk
        )

        context = build_evaluation_context(request.user)

        # Une recette contenant un allergène reste consultable :
        # on signale simplement les ingrédients incompatibles.
        evaluation = evaluate_recipe(
            recipe,
            context["inventory"],
            context["profile"],
            forbidden=set(),
            disliked=context["disliked"]
        )

        scored = [{"recipe": recipe, **evaluation}]
        apply_ml_scores(
            scored,
            context["profile"],
            context["inventory"],
            context["disliked"]
        )
        evaluation = scored[0]

        blocked_by = [
            ingredient.name
            for ingredient in recipe.ingredients.all()
            if canonical_name(ingredient.name) in context["forbidden"]
        ]

        data = serialize_recipe_detail(recipe, evaluation)
        data["blocked_by"] = blocked_by
        data["compatible_with_profile"] = (
            not blocked_by and diet_is_compatible(recipe, context["profile"])
        )
        data["respects_prep_time"] = is_time_compatible(
            recipe,
            context["profile"]
        )

        register_consultation(request.user, recipe)

        return Response(data)


def register_consultation(user, recipe):
    """Ajoute ou met à jour l'entrée d'historique (US-10)."""
    history, created = RecipeHistory.objects.get_or_create(
        user=user,
        recipe=recipe
    )

    if created:
        return history

    history.times_consulted += 1
    history.save(update_fields=["times_consulted", "last_consulted_at"])

    return history


# ==========================================
# LISTE DE COURSES DEPUIS UNE RECETTE (US-09)
# ==========================================

class RecipeShoppingListView(APIView):
    """
    Ajoute les ingrédients manquants d'une recette à la liste de courses.
    """

    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        recipe = get_object_or_404(
            Recipe.objects.prefetch_related("ingredients"),
            pk=pk
        )

        context = build_evaluation_context(request.user)

        evaluation = evaluate_recipe(
            recipe,
            context["inventory"],
            context["profile"],
            forbidden=set(),
            disliked=context["disliked"]
        )

        missing = [
            item for item in evaluation["missing"]
            if not item["optional"]
        ]

        if not missing:
            return Response({
                "message": "Aucun ingrédient manquant pour cette recette.",
                "created": 0,
                "updated": 0,
            })

        created_items = []
        updated_items = []

        for item in missing:
            key = canonical_name(item["name"])

            existing = next(
                (
                    entry for entry in ShoppingItem.objects.filter(
                        user=request.user,
                        is_purchased=False
                    )
                    if canonical_name(entry.name) == key
                ),
                None
            )

            quantity = Decimal(str(item["quantity"] or 1)).quantize(
                Decimal("0.01")
            )
            unit = item["unit"] or "pièce"

            if existing:
                existing.quantity = existing.quantity + quantity
                existing.save(update_fields=["quantity"])
                updated_items.append(existing.name)
            else:
                ShoppingItem.objects.create(
                    user=request.user,
                    name=item["name"],
                    quantity=quantity,
                    unit=unit
                )
                created_items.append(item["name"])

        return Response(
            {
                "message": (
                    f"{len(created_items)} ingrédient(s) ajouté(s) et "
                    f"{len(updated_items)} mis à jour dans votre liste de courses."
                ),
                "created": len(created_items),
                "updated": len(updated_items),
                "items": created_items + updated_items,
            },
            status=status.HTTP_201_CREATED
        )


# ==========================================
# HISTORIQUE DES RECETTES CONSULTÉES (US-10)
# ==========================================

class RecipeHistoryView(APIView):
    """Recettes consultées récemment."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        limit = parse_limit(request.query_params.get("limit"), default=20, maximum=50)

        queryset = (
            RecipeHistory.objects
            .filter(user=request.user)
            .select_related("recipe")
            .prefetch_related("recipe__ingredients")[:limit]
        )

        context = build_evaluation_context(request.user)
        evaluations = {}

        for entry in queryset:
            evaluation = evaluate_recipe(
                entry.recipe,
                context["inventory"],
                context["profile"],
                forbidden=set(),
                disliked=context["disliked"]
            )

            scored = [{"recipe": entry.recipe, **evaluation}]
            apply_ml_scores(
                scored,
                context["profile"],
                context["inventory"],
                context["disliked"]
            )

            evaluations[entry.recipe_id] = scored[0]

        serializer = RecipeHistorySerializer(
            queryset,
            many=True,
            context={"evaluations": evaluations}
        )

        return Response({
            "count": len(serializer.data),
            "results": serializer.data,
        })


class RecipeModelInfoView(APIView):
    """
    Informations sur le second modèle (classement des recettes) :
    disponibilité, métriques d'entraînement et variables utilisées.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from .ml import ranker

        metadata = ranker.metadata()

        return Response({
            "available": ranker.is_available(),
            "model": metadata.get("model"),
            "target": metadata.get("target"),
            "samples": metadata.get("samples"),
            "mae": metadata.get("mae"),
            "baseline_mae": metadata.get("baseline_mae"),
            "r2": metadata.get("r2"),
            "trained_at": metadata.get("trained_at"),
            "features": metadata.get("feature_names", []),
            "feature_importance": metadata.get("feature_importance", []),
            "fallback": "rules",
        })


class RecipeHistoryDetailView(APIView):
    """Supprime une recette de l'historique."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        entry = get_object_or_404(
            RecipeHistory,
            pk=pk,
            user=request.user
        )

        entry.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)
