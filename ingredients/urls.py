
from django.urls import path

from .views import (
    DetectionEnginesView,
    IngredientDetectionView,
    ConfirmIngredientDetectionsView,
    IngredientListCreateView,
    IngredientDetailView,
    ExpiringIngredientsView,
    IngredientHistoryView
)

urlpatterns = [
    # AI Detection
    path(
        'detect/',
        IngredientDetectionView.as_view(),
        name='ingredient-detect'
    ),

    # Moteurs de detection disponibles
    path(
        'engines/',
        DetectionEnginesView.as_view(),
        name='detection-engines'
    ),

    # Confirm AI detections and save ingredients
    path(
        'confirm-detections/',
        ConfirmIngredientDetectionsView.as_view(),
        name='confirm-detections'
    ),

    # CRUD
    path('', IngredientListCreateView.as_view(), name='ingredients'),
    path('<int:pk>/', IngredientDetailView.as_view(), name='ingredient-detail'),

    # Expiration alerts
    path('expiring/', ExpiringIngredientsView.as_view(), name='expiring-ingredients'),

    # History
    path('history/', IngredientHistoryView.as_view(), name='ingredient-history'),
]
