from django.urls import path

from .views import (
    MealEntryDetailView,
    MealEntryListCreateView,
    NutritionDayView,
    RecipeMealCreateView,
)

urlpatterns = [
    path("day/", NutritionDayView.as_view(), name="nutrition-day"),
    path("meals/", MealEntryListCreateView.as_view(), name="meal-list"),
    path(
        "meals/<int:pk>/",
        MealEntryDetailView.as_view(),
        name="meal-detail",
    ),
    path(
        "meals/from-recipe/",
        RecipeMealCreateView.as_view(),
        name="meal-from-recipe",
    ),
]
