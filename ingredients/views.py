
import os
import tempfile
from datetime import date, timedelta

from django.conf import settings
from django.db import transaction

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser

from .ai.providers import (
    DetectionFailure,
    ENGINE_LABELS,
    ENGINE_NAMES,
    ProviderUnavailable,
    available_engines,
)
from .models import Ingredient, IngredientHistory
from .serializers import (
    IngredientSerializer,
    IngredientHistorySerializer
)


# ==========================================
# AI INGREDIENT DETECTION
# ==========================================

def _bounded_float(value, minimum, maximum):
    """Convertit une valeur optionnelle en float borné ; None si absente."""
    if value in (None, ""):
        return None

    try:
        number = float(value)
    except (TypeError, ValueError):
        return None

    return min(max(number, minimum), maximum)


def _bounded_int(value, allowed):
    """Convertit une valeur optionnelle en entier, restreinte à une liste."""
    if value in (None, ""):
        return None

    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return None

    return number if number in allowed else None


def _requested_engine(request):
    """Moteur de détection demandé, ou moteur par défaut de la configuration."""
    raw = (
        request.query_params.get("engine")
        or request.data.get("engine")
        or getattr(settings, "DETECTION_ENGINE", "local")
        or "local"
    )

    return str(raw).strip().lower()


def _requested_detail(request):
    """
    Analyse détaillée demandée ? `None` laisse le moteur décider selon la
    taille de l'image (voir `detect_ingredients`).
    """
    raw = request.query_params.get("detail")

    if raw is None:
        raw = request.data.get("detail")

    if raw in (None, ""):
        return None

    if isinstance(raw, bool):
        return raw

    return str(raw).strip().lower() in {"1", "true", "oui", "on", "yes"}


class DetectionEnginesView(APIView):
    """Liste des moteurs de détection et de leur disponibilité."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "default": getattr(settings, "DETECTION_ENGINE", "local"),
                "engines": available_engines(),
            }
        )


class IngredientDetectionView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded_image = request.FILES.get("image")

        if not uploaded_image:
            return Response(
                {"error": "Veuillez envoyer une image."},
                status=status.HTTP_400_BAD_REQUEST
            )

        temp_path = None

        try:
            # Import différé : l'application reste utilisable sans ultralytics.
            from .ai.detector import detect_ingredients

            with tempfile.NamedTemporaryFile(
                suffix=os.path.splitext(uploaded_image.name)[1] or ".jpg",
                delete=False
            ) as temp_file:
                temp_path = temp_file.name

                for chunk in uploaded_image.chunks():
                    temp_file.write(chunk)

            # Réglages optionnels : ?conf=0.4&imgsz=640&engine=gemini
            conf = _bounded_float(
                request.query_params.get("conf") or request.data.get("conf"),
                minimum=0.05,
                maximum=0.95
            )
            imgsz = _bounded_int(
                request.query_params.get("imgsz") or request.data.get("imgsz"),
                allowed=(320, 480, 640, 800, 960, 1280)
            )

            engine = _requested_engine(request)

            if engine not in ENGINE_NAMES:
                return Response(
                    {
                        "error": (
                            "Moteur de détection inconnu. Valeurs acceptées : "
                            + ", ".join(ENGINE_NAMES)
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            detail = _requested_detail(request)

            detections = detect_ingredients(
                temp_path,
                conf=conf,
                imgsz=imgsz,
                engine=engine,
                detail=detail
            )

            return Response(
                {
                    "message": "Détection terminée avec succès.",
                    "count": len(detections),
                    "distinct_count": len(
                        {item["name"] for item in detections}
                    ),
                    "engine": engine,
                    "engine_label": ENGINE_LABELS.get(engine, engine),
                    "detail": detail,
                    "settings": {
                        "conf": conf,
                        "imgsz": imgsz,
                        "engine": engine,
                        "detail": detail
                    },
                    "detections": detections
                },
                status=status.HTTP_200_OK
            )

        except (ProviderUnavailable, DetectionFailure) as error:
            return Response(
                {"error": str(error), "engine": _requested_engine(request)},
                status=status.HTTP_502_BAD_GATEWAY
            )

        except Exception as error:
            return Response(
                {
                    "error": f"Erreur pendant la détection : {str(error)}"
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        finally:
            if temp_path and os.path.exists(temp_path):
                os.remove(temp_path)


# ==========================================
# CONFIRM AND SAVE DETECTED INGREDIENTS
# ==========================================

class ConfirmIngredientDetectionsView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        ingredients_data = request.data.get("ingredients")

        if not isinstance(ingredients_data, list) or not ingredients_data:
            return Response(
                {
                    "error": "Veuillez fournir une liste d'ingrédients."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = IngredientSerializer(
            data=ingredients_data,
            many=True
        )

        serializer.is_valid(raise_exception=True)

        saved_ingredients = serializer.save(user=request.user)

        for ingredient in saved_ingredients:
            IngredientHistory.objects.create(
                user=request.user,
                ingredient=ingredient,
                ingredient_name=ingredient.name,
                action="created",
                description=(
                    f"{ingredient.name} ajouté après détection par IA"
                )
            )

        return Response(
            {
                "message": (
                    "Ingrédients confirmés et enregistrés avec succès."
                ),
                "count": len(saved_ingredients),
                "ingredients": IngredientSerializer(
                    saved_ingredients,
                    many=True
                ).data
            },
            status=status.HTTP_201_CREATED
        )


# ==========================================
# INGREDIENT CRUD
# ==========================================

class IngredientListCreateView(generics.ListCreateAPIView):
    serializer_class = IngredientSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Ingredient.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        ingredient = serializer.save(user=self.request.user)

        IngredientHistory.objects.create(
            user=self.request.user,
            ingredient=ingredient,
            ingredient_name=ingredient.name,
            action="created",
            description=f"{ingredient.name} ajouté à l'inventaire"
        )


class IngredientDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = IngredientSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Ingredient.objects.filter(user=self.request.user)

    def perform_update(self, serializer):
        ingredient = serializer.save()

        IngredientHistory.objects.create(
            user=self.request.user,
            ingredient=ingredient,
            ingredient_name=ingredient.name,
            action="updated",
            description=f"{ingredient.name} modifié"
        )

    def perform_destroy(self, instance):
        IngredientHistory.objects.create(
            user=self.request.user,
            ingredient_name=instance.name,
            action="deleted",
            description=f"{instance.name} supprimé de l'inventaire"
        )

        instance.delete()


# ==========================================
# EXPIRING INGREDIENTS
# ==========================================

class ExpiringIngredientsView(generics.ListAPIView):
    serializer_class = IngredientSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        today = date.today()
        limit_date = today + timedelta(days=3)

        return Ingredient.objects.filter(
            user=self.request.user,
            expiration_date__gte=today,
            expiration_date__lte=limit_date
        ).order_by("expiration_date")


# ==========================================
# INGREDIENT HISTORY
# ==========================================

class IngredientHistoryView(generics.ListAPIView):
    serializer_class = IngredientHistorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return IngredientHistory.objects.filter(
            user=self.request.user
        )
