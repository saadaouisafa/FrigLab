from django.contrib import admin

from .models import Recipe, RecipeHistory, RecipeIngredient, RecipeStep


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1


class RecipeStepInline(admin.TabularInline):
    model = RecipeStep
    extra = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):

    list_display = ("title", "category", "difficulty", "total_time", "servings")
    list_filter = ("category", "difficulty")
    search_fields = ("title", "description", "cuisine")
    inlines = [RecipeIngredientInline, RecipeStepInline]


@admin.register(RecipeHistory)
class RecipeHistoryAdmin(admin.ModelAdmin):

    list_display = ("user", "recipe", "times_consulted", "last_consulted_at")
    search_fields = ("user__username", "recipe__title")
