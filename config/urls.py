
from django.contrib import admin
from django.urls import path, include

from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import (
    LoginView,
    RegisterView,
    ProfileView,
    ChangePasswordView,
    DeleteAccountView,
    FoodProfileView
)

from config.views import favicon, favicon_png, landing


urlpatterns = [
    # PAGE D'ACCUEIL DU BACKEND + FAVICON
    path('', landing, name='landing'),
    path('favicon.ico', favicon, name='favicon'),
    path('favicon.png', favicon_png, name='favicon-png'),

    path('admin/', admin.site.urls),

    # ACCOUNTS
    path(
        'api/accounts/register/',
        RegisterView.as_view(),
        name='register'
    ),

    path(
        'api/accounts/login/',
        LoginView.as_view(),
        name='token_obtain_pair'
    ),

    path(
        'api/accounts/token/refresh/',
        TokenRefreshView.as_view(),
        name='token_refresh'
    ),

    # PROFILE
    path(
        'api/accounts/profile/',
        ProfileView.as_view(),
        name='profile'
    ),

    # FOOD PROFILE (préférences et restrictions alimentaires)
    path(
        'api/accounts/food-profile/',
        FoodProfileView.as_view(),
        name='food-profile'
    ),

    # CHANGE PASSWORD
    path(
        'api/accounts/change-password/',
        ChangePasswordView.as_view(),
        name='change-password'
    ),

    # DELETE ACCOUNT
    path(
        'api/accounts/delete-account/',
        DeleteAccountView.as_view(),
        name='delete-account'
    ),

    # INGREDIENTS
    path(
        'api/ingredients/',
        include('ingredients.urls')
    ),

    # RECIPES
    path(
        'api/recipes/',
        include('recipes.urls')
    ),

    # NUTRITION (suivi nutritionnel quotidien)
    path("api/nutrition/",
        include('nutrition.urls')
    ),

    # SHOPPING LIST
    path(
        'api/',
        include('shopping.urls')
    ),
]




