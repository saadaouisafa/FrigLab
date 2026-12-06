from django.urls import path

from .views import (
    RecipeDetailView,
    RecipeHistoryDetailView,
    RecipeHistoryView,
    RecipeListView,
    RecipeModelInfoView,
    RecipeShoppingListView,
    RecipeSuggestionView,
)

urlpatterns = [
    # Toutes les recettes classées par compatibilité
    path('', RecipeListView.as_view(), name='recipe-list'),

    # Suggestions personnalisées (US-07)
    path('suggestions/', RecipeSuggestionView.as_view(), name='recipe-suggestions'),

    # Informations sur le modèle de classement
    path('model/', RecipeModelInfoView.as_view(), name='recipe-model-info'),

    # Historique des recettes consultées (US-10)
    path('history/', RecipeHistoryView.as_view(), name='recipe-history'),
    path('history/<int:pk>/', RecipeHistoryDetailView.as_view(), name='recipe-history-detail'),

    # Fiche recette (US-08, US-09)
    path('<int:pk>/', RecipeDetailView.as_view(), name='recipe-detail'),
    path(
        '<int:pk>/shopping-list/',
        RecipeShoppingListView.as_view(),
        name='recipe-shopping-list'
    ),
]
