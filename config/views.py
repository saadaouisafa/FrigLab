"""Vues techniques du projet (page d'accueil Django, favicon)."""

from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import render
from django.views.decorators.cache import cache_control


def _serve_icon(filename, content_type):
    """Renvoie un fichier du dossier `static/` sans dependre de STATIC_URL."""
    path = Path(settings.BASE_DIR) / "static" / filename
    if not path.is_file():
        raise Http404(f"{filename} introuvable")
    return FileResponse(path.open("rb"), content_type=content_type)


@cache_control(public=True, max_age=86400)
def favicon(request):
    """Sert /favicon.ico : evite le 404 declenche automatiquement par les navigateurs."""
    return _serve_icon("favicon.ico", "image/x-icon")


@cache_control(public=True, max_age=86400)
def favicon_png(request):
    """Variante PNG haute definition du favicon."""
    return _serve_icon("favicon.png", "image/png")


def landing(request):
    """Page d'accueil du backend : rappelle ou se trouve l'application React."""
    return render(
        request,
        "landing.html",
        {
            "frontend_url": getattr(settings, "FRONTEND_URL", "http://localhost:5173"),
            "debug": settings.DEBUG,
        },
    )
