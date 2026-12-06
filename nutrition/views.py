from datetime import datetime

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from recipes.models import Recipe

from .models import MealEntry
from .serializers import MealEntrySerializer, RecipeMealSerializer
from .services import build_day, recipe_entry_values


def _parse_date(value):
    """Date demandée, ou aujourd'hui si le paramètre est absent/invalide."""
    if not value:
        return timezone.localdate()

    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return timezone.localdate()


class NutritionDayView(APIView):
    """État complet du suivi nutritionnel pour une journée (US suivi)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        day = _parse_date(request.query_params.get("date"))

        return Response(build_day(request.user, day))


class MealEntryListCreateView(generics.ListCreateAPIView):
    """Liste des repas enregistrés et ajout d'un repas."""

    serializer_class = MealEntrySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = MealEntry.objects.filter(user=self.request.user)

        day = self.request.query_params.get("date")
        if day:
            queryset = queryset.filter(date=_parse_date(day))

        return queryset

    def perform_create(self, serializer):
        serializer.save(
            user=self.request.user,
            source="manual",
        )

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)

        # La fenêtre de suivi affiche l'état du jour : on le renvoie
        # directement pour éviter un second appel réseau.
        entry = MealEntry.objects.get(pk=response.data["id"])
        day = build_day(request.user, entry.date)

        return Response(
            {"entry": response.data, "day": day},
            status=status.HTTP_201_CREATED,
        )


class MealEntryDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Modification ou suppression d'un repas."""

    serializer_class = MealEntrySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return MealEntry.objects.filter(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        entry = self.get_object()
        day = entry.date

        self.perform_destroy(entry)

        return Response(
            {"deleted": True, "day": build_day(request.user, day)},
            status=status.HTTP_200_OK,
        )


class RecipeMealCreateView(APIView):
    """Ajoute une recette FrigLab au suivi du jour, en une requête."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = RecipeMealSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        recipe = get_object_or_404(Recipe, pk=data["recipe_id"])
        day = data.get("date") or timezone.localdate()

        values = recipe_entry_values(recipe, data["servings"])

        # Une portion = `recipe.servings` portions du plat : on exprime la
        # quantité en portions consommées, pas en parts du plat entier.
        portion = f"{data['servings']:g} portion(s)"

        entry = MealEntry.objects.create(
            user=request.user,
            date=day,
            meal_type=data["meal_type"],
            name=recipe.title,
            portion=portion,
            source="recipe",
            recipe=recipe,
            **values,
        )

        return Response(
            {
                "entry": MealEntrySerializer(entry).data,
                "day": build_day(request.user, day),
            },
            status=status.HTTP_201_CREATED,
        )
