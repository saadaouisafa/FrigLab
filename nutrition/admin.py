from django.contrib import admin

from .models import MealEntry


@admin.register(MealEntry)
class MealEntryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "user",
        "date",
        "meal_type",
        "calories",
        "protein",
        "source",
    )
    list_filter = ("meal_type", "source", "date")
    search_fields = ("name", "user__username")
    date_hierarchy = "date"
