from django.contrib import admin

from .models import FoodProfile


@admin.register(FoodProfile)
class FoodProfileAdmin(admin.ModelAdmin):

    list_display = ("user", "diet", "max_prep_time", "updated_at")
    list_filter = ("diet",)
    search_fields = ("user__username", "user__email")
