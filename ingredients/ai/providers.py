"""
Moteurs de detection externes (services de vision par API).

Le modele local (YOLO11 affine sur 84 ingredients) reste le moteur par defaut :
il fonctionne hors ligne, sans cle ni quota. Les trois services ci-dessous
servent d'alternative pour les photos difficiles (produits empiles, faible
lumiere, ingredients absents du jeu d'entrainement) :

    gemini      Google AI Studio — palier gratuit, modele Flash
    groq        Groq Cloud — palier gratuit, Llama 4 Scout (vision)
    openrouter  OpenRouter — modeles vision du palier gratuit

Chaque service est appele avec un prompt qui impose une sortie JSON stricte ;
les etiquettes renvoyees sont ensuite reliees aux 84 classes du modele local
pour que le reste de l'application (inventaire, recommandations) ne change pas.
"""

import base64
import json
import mimetypes
import re
from pathlib import Path

import requests
from django.conf import settings

from recipes.services.recommender import canonical_name, normalize_name

# Au-dela de ce delai, on considere le service injoignable.
TIMEOUT_SECONDS = 90

# Garde-fou : une photo de frigo ne contient pas 40 ingredients distincts.
MAX_ITEMS = 40

SUPPORTED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


class ProviderUnavailable(RuntimeError):
    """Le moteur demande n'est pas configure (cle absente, modele vide)."""


class DetectionFailure(RuntimeError):
    """Le service a repondu mais l'analyse a echoue."""


# ==========================================
# PROMPT PARTAGE
# ==========================================

PROMPT_TEMPLATE = """Tu analyses la photo d'un refrigerateur, d'un placard ou
d'un plan de travail pour en lister les ingredients visibles.

Reponds uniquement avec un objet JSON de la forme :
{{"ingredients": [{{"name": "...", "confidence": 0.0}}]}}

Regles :
- "confidence" est un nombre entre 0 et 1 (certitude de l'identification).
- Utilise en priorite un nom de cette liste fermee quand l'aliment y figure,
  en recopiant exactement le nom anglais fourni :
{classes}
- Si un aliment n'appartient pas a la liste, donne un nom court en francais
  (par exemple "concombre", "yaourt nature"). Ne traduis pas les noms de la liste.
- Un seul objet par aliment reellement present : pas de doublon, pas de
  sous-partie ("couvercle", "etiquette", "emballage" sont ignores).
- Ignore les personnes, le texte, les logos et les elements de decor.
- Si aucun ingredient n'est visible, renvoie {{"ingredients": []}}.

Ne commente pas, ne justifie pas : seulement le JSON."""


def build_prompt(class_names):
    """Prompt complet, avec la liste fermee des classes du modele local."""
    names = [str(name) for name in class_names]

    if not names:
        block = "(aucune liste particuliere)"
    else:
        block = "\n".join(f"  - {name}" for name in names)

    return PROMPT_TEMPLATE.format(classes=block)


# ==========================================
# OUTILS COMMUNS
# ==========================================


def _encode_image(image_path):
    """Retourne (base64, mime) pour l'image demandee."""
    path = Path(image_path)

    if not path.exists():
        raise DetectionFailure(f"Image introuvable : {path}")

    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise DetectionFailure(
            f"Format non pris en charge : {path.suffix or 'inconnu'}"
        )

    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"

    return base64.b64encode(path.read_bytes()).decode("ascii"), mime


def _extract_json(text):
    """Isole l'objet JSON d'une reponse qui contiendrait du texte autour."""
    if not text:
        raise DetectionFailure("Reponse vide du service de vision.")

    cleaned = text.strip()

    # Certains modeles encadrent le JSON d'un bloc Markdown.
    fenced = re.search(r"```(?:json)?\s*(.+?)```", cleaned, re.DOTALL)

    if fenced:
        cleaned = fenced.group(1).strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")

        if start == -1 or end <= start:
            raise DetectionFailure(
                "Le service n'a pas renvoye de JSON exploitable."
            ) from None

        try:
            return json.loads(cleaned[start:end + 1])
        except json.JSONDecodeError as error:
            raise DetectionFailure(
                f"JSON invalide renvoye par le service : {error}"
            ) from error


def _class_index(class_names):
    """Index normalise -> nom de classe du modele local."""
    index = {}

    for class_name in class_names:
        index.setdefault(normalize_name(class_name), class_name)
        index.setdefault(canonical_name(class_name), class_name)

    return index


def _resolve_name(raw_name, index):
    """
    Relie une etiquette renvoyee par le service a une classe du modele local.

    Les noms inconnus sont conserves tels quels : mieux vaut un ingredient en
    plus, non normalise, qu'un aliment silencieusement perdu.
    """
    if not raw_name:
        return None

    cleaned = str(raw_name).strip()

    if not cleaned:
        return None

    for candidate in (normalize_name(cleaned), canonical_name(cleaned)):
        if candidate in index:
            return index[candidate]

    return cleaned[:80]


def _to_detections(payload, class_names):
    """Convertit la reponse du service au format attendu par l'API FrigLab."""
    if isinstance(payload, list):
        items = payload
    elif isinstance(payload, dict):
        items = (
            payload.get("ingredients")
            or payload.get("items")
            or payload.get("detections")
            or []
        )
    else:
        items = []

    if not isinstance(items, list):
        raise DetectionFailure("Structure JSON inattendue.")

    index = _class_index(class_names)
    best = {}

    for item in items:
        if isinstance(item, str):
            name, score = item, 0.5
        elif isinstance(item, dict):
            name = item.get("name") or item.get("label") or item.get("ingredient")
            score = item.get("confidence", item.get("score", 0.5))
        else:
            continue

        resolved = _resolve_name(name, index)

        if not resolved:
            continue

        try:
            confidence = float(score)
        except (TypeError, ValueError):
            confidence = 0.5

        # Certains modeles repondent en pourcentage.
        if confidence > 1:
            confidence = confidence / 100

        confidence = max(0.0, min(1.0, confidence))

        previous = best.get(resolved)

        if previous is None or confidence > previous:
            best[resolved] = confidence

    detections = [
        {
            "name": name,
            "confidence_score": round(confidence * 100, 2),
            "bounding_box": None,
        }
        for name, confidence in best.items()
    ]

    detections.sort(key=lambda item: -item["confidence_score"])

    return detections[:MAX_ITEMS]


def _http_error(response, service):
    """Message d'erreur lisible a partir d'une reponse HTTP en echec."""
    try:
        detail = response.json()
    except ValueError:
        detail = response.text

    if isinstance(detail, dict):
        error = detail.get("error")

        if isinstance(error, dict):
            detail = error.get("message") or error
        elif isinstance(error, str):
            detail = error

    return DetectionFailure(
        f"{service} a refuse la requete (HTTP {response.status_code}) : "
        f"{str(detail)[:300]}"
    )


# ==========================================
# GOOGLE GEMINI
# ==========================================


def gemini_is_configured():
    return bool(getattr(settings, "GEMINI_API_KEY", ""))


def detect_with_gemini(image_path, class_names, api_key=None, model=None):
    """Detection via l'API Google AI Studio (palier gratuit)."""
    api_key = api_key or getattr(settings, "GEMINI_API_KEY", "")

    if not api_key:
        raise ProviderUnavailable(
            "Clé GEMINI_API_KEY absente : renseignez-la dans le fichier .env."
        )

    model = model or getattr(
        settings, "GEMINI_VISION_MODEL", "gemini-flash-latest"
    )

    image_data, mime = _encode_image(image_path)

    body = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": build_prompt(class_names)},
                    {
                        "inline_data": {
                            "mime_type": mime,
                            "data": image_data,
                        }
                    },
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "ingredients": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "name": {"type": "STRING"},
                                "confidence": {"type": "NUMBER"},
                            },
                            "required": ["name", "confidence"],
                        },
                    }
                },
                "required": ["ingredients"],
            },
        },
    }

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent"
    )

    try:
        response = requests.post(
            url,
            params={"key": api_key},
            json=body,
            timeout=TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        raise DetectionFailure(
            f"Gemini injoignable : {error}"
        ) from error

    if response.status_code != 200:
        raise _http_error(response, "Gemini")

    try:
        candidates = response.json().get("candidates") or []
        parts = candidates[0]["content"]["parts"]
        text = "".join(part.get("text", "") for part in parts)
    except (KeyError, IndexError, TypeError) as error:
        raise DetectionFailure(
            "Réponse Gemini inexploitable (aucun contenu)."
        ) from error

    return _to_detections(_extract_json(text), class_names)


# ==========================================
# SERVICES COMPATIBLES OPENAI
# ==========================================


def _detect_openai_compatible(
    image_path,
    class_names,
    api_key,
    model,
    base_url,
    service_name,
    extra_headers=None,
    requires_json_mode=True,
):
    if not api_key:
        raise ProviderUnavailable(
            f"Clé API absente pour {service_name} : renseignez-la dans .env."
        )

    if not model:
        raise ProviderUnavailable(
            f"Aucun modèle configuré pour {service_name}."
        )

    image_data, mime = _encode_image(image_path)

    body = {
        "model": model,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": build_prompt(class_names)},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime};base64,{image_data}"
                        },
                    },
                ],
            }
        ],
    }

    if requires_json_mode:
        body["response_format"] = {"type": "json_object"}

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        **(extra_headers or {}),
    }

    try:
        response = requests.post(
            base_url,
            json=body,
            headers=headers,
            timeout=TIMEOUT_SECONDS,
        )
    except requests.RequestException as error:
        raise DetectionFailure(
            f"{service_name} injoignable : {error}"
        ) from error

    if response.status_code != 200:
        raise _http_error(response, service_name)

    try:
        text = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise DetectionFailure(
            f"Réponse {service_name} inexploitable (aucun contenu)."
        ) from error

    return _to_detections(_extract_json(text), class_names)


def groq_is_configured():
    return bool(getattr(settings, "GROQ_API_KEY", ""))


def detect_with_groq(image_path, class_names, api_key=None, model=None):
    """Detection via Groq Cloud (Llama 4 Scout, palier gratuit)."""
    return _detect_openai_compatible(
        image_path,
        class_names,
        api_key or getattr(settings, "GROQ_API_KEY", ""),
        model or getattr(settings, "GROQ_VISION_MODEL", ""),
        "https://api.groq.com/openai/v1/chat/completions",
        "Groq",
    )


def openrouter_is_configured():
    return bool(
        getattr(settings, "OPENROUTER_API_KEY", "")
        and getattr(settings, "OPENROUTER_VISION_MODEL", "")
    )


def detect_with_openrouter(image_path, class_names, api_key=None, model=None):
    """Detection via OpenRouter (modeles vision du palier gratuit)."""
    return _detect_openai_compatible(
        image_path,
        class_names,
        api_key or getattr(settings, "OPENROUTER_API_KEY", ""),
        model or getattr(settings, "OPENROUTER_VISION_MODEL", ""),
        "https://openrouter.ai/api/v1/chat/completions",
        "OpenRouter",
        extra_headers={
            "HTTP-Referer": getattr(settings, "FRONTEND_URL", "") or "http://localhost:5173",
            "X-Title": "FrigLab",
        },
    )


# ==========================================
# REGISTRE
# ==========================================

_ENGINES = {
    "local": {
        "label": "Modèle local FrigLab (YOLO11)",
        "kind": "local",
        "described": (
            "Modèle entraîné sur 84 ingrédients, fonctionne hors ligne, "
            "sans clé ni quota."
        ),
        "configured": lambda: True,
        "reason": None,
    },
    "gemini": {
        "label": "Google Gemini (API gratuite)",
        "kind": "api",
        "described": (
            "Analyse l'image entière : reconnaît aussi les aliments absents "
            "du jeu d'entraînement. Palier gratuit, clé requise."
        ),
        "configured": gemini_is_configured,
        "reason": "Définissez GEMINI_API_KEY dans le fichier .env.",
    },
    "groq": {
        "label": "Groq · Llama 4 Scout (API gratuite)",
        "kind": "api",
        "described": (
            "Réponse très rapide, palier gratuit généreux. Clé requise."
        ),
        "configured": groq_is_configured,
        "reason": "Définissez GROQ_API_KEY dans le fichier .env.",
    },
    "openrouter": {
        "label": "OpenRouter (modèles vision gratuits)",
        "kind": "api",
        "described": (
            "Accès à plusieurs modèles vision gratuits. Clé et nom de "
            "modèle requis."
        ),
        "configured": openrouter_is_configured,
        "reason": (
            "Définissez OPENROUTER_API_KEY et OPENROUTER_VISION_MODEL "
            "dans le fichier .env."
        ),
    },
}

ENGINE_NAMES = tuple(_ENGINES)

ENGINE_LABELS = {name: config["label"] for name, config in _ENGINES.items()}


def available_engines():
    """Liste des moteurs et de leur disponibilité, pour l'API et l'interface."""
    engines = []

    for name, config in _ENGINES.items():
        try:
            configured = bool(config["configured"]())
        except Exception:  # noqa: BLE001 - une cle mal formee ne doit pas planter
            configured = False

        engines.append({
            "name": name,
            "label": config["label"],
            "kind": config["kind"],
            "description": config["described"],
            "available": configured
            if config["kind"] == "api"
            else True,
            "hint": None if (config["kind"] == "local" or configured)
            else config["reason"],
        })

    return engines


def detect_with_engine(engine, image_path, class_names):
    """Execute la detection avec le moteur demande."""
    if engine == "gemini":
        return detect_with_gemini(image_path, class_names)

    if engine == "groq":
        return detect_with_groq(image_path, class_names)

    if engine == "openrouter":
        return detect_with_openrouter(image_path, class_names)

    raise ProviderUnavailable(f"Moteur inconnu : {engine}")
