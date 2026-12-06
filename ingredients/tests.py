"""Tests des moteurs de detection d'ingredients.

Les services externes sont simules : aucun appel reseau, aucune cle requise.
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import SimpleTestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from .ai import providers


def _sample_image():
    """Petite image JPEG temporaire (10 x 10 pixels)."""
    handle = tempfile.NamedTemporaryFile(suffix=".jpg", delete=False)
    Image.new("RGB", (10, 10), (240, 240, 240)).save(handle.name, "JPEG")
    handle.close()

    return Path(handle.name)


class FakeResponse:
    """Reponse HTTP minimale pour simuler requests.post."""

    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class ProviderConversionTests(SimpleTestCase):
    """Conversion des reponses de service vers le format FrigLab."""

    def setUp(self):
        self.class_names = ["tomato", "egg", "milk", "onion"]

    def test_names_are_mapped_to_model_classes(self):
        payload = {
            "ingredients": [
                {"name": "Tomato", "confidence": 0.92},
                {"name": "oeuf", "confidence": 0.81},
                {"name": "lait entier", "confidence": 0.7},
            ]
        }

        detections = providers._to_detections(payload, self.class_names)
        names = [item["name"] for item in detections]

        self.assertEqual(names[0], "tomato")
        self.assertIn("egg", names)
        self.assertIn("milk", names)
        self.assertEqual(detections[0]["confidence_score"], 92.0)

    def test_unknown_labels_are_kept(self):
        payload = {"ingredients": [{"name": "concombre", "confidence": 0.6}]}

        detections = providers._to_detections(payload, self.class_names)

        self.assertEqual(len(detections), 1)
        self.assertEqual(detections[0]["name"], "concombre")
        self.assertIsNone(detections[0]["bounding_box"])

    def test_percentage_confidence_is_normalised(self):
        payload = {"ingredients": [{"name": "tomato", "confidence": 88}]}

        detections = providers._to_detections(payload, self.class_names)

        self.assertEqual(detections[0]["confidence_score"], 88.0)

    def test_duplicates_keep_the_best_score(self):
        payload = {
            "ingredients": [
                {"name": "tomato", "confidence": 0.4},
                {"name": "Tomates", "confidence": 0.9},
            ]
        }

        detections = providers._to_detections(payload, self.class_names)

        self.assertEqual(len(detections), 1)
        self.assertEqual(detections[0]["confidence_score"], 90.0)

    def test_empty_result_is_supported(self):
        self.assertEqual(
            providers._to_detections({"ingredients": []}, self.class_names),
            [],
        )

    def test_json_inside_markdown_is_accepted(self):
        text = 'Voici le resultat :\n```json\n{"ingredients": []}\n```'
        self.assertEqual(
            providers._extract_json(text),
            {"ingredients": []},
        )


class GeminiProviderTests(SimpleTestCase):
    """Appel Gemini simule."""

    def setUp(self):
        self.image = _sample_image()

    def tearDown(self):
        self.image.unlink(missing_ok=True)

    @override_settings(GEMINI_API_KEY="")
    def test_missing_key_raises_provider_unavailable(self):
        with self.assertRaises(providers.ProviderUnavailable):
            providers.detect_with_gemini(self.image, ["tomato"])

    @override_settings(
        GEMINI_API_KEY="cle-test",
        GEMINI_VISION_MODEL="gemini-flash-latest",
    )
    def test_successful_detection(self):
        response = FakeResponse({
            "candidates": [{
                "content": {
                    "parts": [{
                        "text": json.dumps({
                            "ingredients": [
                                {"name": "tomato", "confidence": 0.87},
                                {"name": "milk", "confidence": 0.66},
                            ]
                        })
                    }]
                }
            }]
        })

        with patch.object(providers.requests, "post", return_value=response) as post:
            detections = providers.detect_with_gemini(
                self.image,
                ["tomato", "milk"],
            )

        self.assertEqual([item["name"] for item in detections], ["tomato", "milk"])
        self.assertEqual(detections[0]["confidence_score"], 87.0)

        # La cle ne part jamais dans le corps de la requete.
        sent = post.call_args
        self.assertIn("key", sent.kwargs["params"])
        self.assertNotIn("cle-test", json.dumps(sent.kwargs["json"]))

    @override_settings(GEMINI_API_KEY="cle-test")
    def test_quota_error_is_reported(self):
        response = FakeResponse(
            {"error": {"message": "Quota exceeded"}},
            status_code=429,
        )

        with patch.object(providers.requests, "post", return_value=response):
            with self.assertRaises(providers.DetectionFailure) as context:
                providers.detect_with_gemini(self.image, ["tomato"])

        self.assertIn("429", str(context.exception))
        self.assertIn("Quota", str(context.exception))


class GroqProviderTests(SimpleTestCase):
    """Appel OpenAI-compatible simule (Groq)."""

    def setUp(self):
        self.image = _sample_image()

    def tearDown(self):
        self.image.unlink(missing_ok=True)

    @override_settings(GROQ_API_KEY="")
    def test_missing_key_raises_provider_unavailable(self):
        with self.assertRaises(providers.ProviderUnavailable):
            providers.detect_with_groq(self.image, ["tomato"])

    @override_settings(GROQ_API_KEY="cle-groq", GROQ_VISION_MODEL="llama-vision")
    def test_successful_detection(self):
        response = FakeResponse({
            "choices": [{
                "message": {
                    "content": '{"ingredients": [{"name": "egg", "confidence": 0.75}]}'
                }
            }]
        })

        with patch.object(providers.requests, "post", return_value=response) as post:
            detections = providers.detect_with_groq(self.image, ["egg"])

        self.assertEqual(detections[0]["name"], "egg")
        self.assertEqual(post.call_args.kwargs["headers"]["Authorization"], "Bearer cle-groq")
        self.assertEqual(post.call_args.kwargs["json"]["model"], "llama-vision")


class EngineRegistryTests(SimpleTestCase):
    """Disponibilite des moteurs selon la configuration."""

    @override_settings(GEMINI_API_KEY="", GROQ_API_KEY="", OPENROUTER_API_KEY="")
    def test_only_local_is_available_without_keys(self):
        engines = {item["name"]: item for item in providers.available_engines()}

        self.assertTrue(engines["local"]["available"])
        self.assertFalse(engines["gemini"]["available"])
        self.assertIn("GEMINI_API_KEY", engines["gemini"]["hint"])
        self.assertIsNone(engines["local"]["hint"])

    @override_settings(GEMINI_API_KEY="cle-test")
    def test_gemini_is_listed_when_configured(self):
        engines = {item["name"]: item for item in providers.available_engines()}

        self.assertTrue(engines["gemini"]["available"])


class DetectionApiEngineTests(APITestCase):
    """Choix du moteur via l'API."""

    def setUp(self):
        self.user = User.objects.create_user(username="moteur", password="Moteur2026!")
        self.client.force_authenticate(user=self.user)

    def test_engines_endpoint_lists_available_engines(self):
        response = self.client.get(reverse("detection-engines"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["default"], "local")

        names = [item["name"] for item in response.data["engines"]]
        self.assertEqual(names, ["local", "gemini", "groq", "openrouter"])

    def test_unknown_engine_is_rejected(self):
        image = _sample_image()

        try:
            with open(image, "rb") as handle:
                response = self.client.post(
                    f"{reverse('ingredient-detect')}?engine=modele-inconnu",
                    {"image": handle},
                    format="multipart",
                )
        finally:
            image.unlink(missing_ok=True)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Moteur de détection inconnu", response.data["error"])

    @override_settings(GEMINI_API_KEY="")
    def test_api_engine_without_key_returns_502(self):
        image = _sample_image()

        try:
            with open(image, "rb") as handle:
                response = self.client.post(
                    f"{reverse('ingredient-detect')}?engine=gemini",
                    {"image": handle},
                    format="multipart",
                )
        finally:
            image.unlink(missing_ok=True)

        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIn("GEMINI_API_KEY", response.data["error"])

# ==========================================
# ANALYSE DETAILLEE (DECOUPAGE EN TUILES)
# ==========================================

class TilePlanningTests(SimpleTestCase):
    """Geometrie du decoupage, sans inference."""

    def test_small_image_is_not_sliced(self):
        from .ai.slicing import plan_tiles

        self.assertEqual(plan_tiles(400, 400, 640), [(0, 0, 400)])

    def test_large_image_is_covered_without_gap(self):
        from .ai.slicing import plan_tiles

        tiles = plan_tiles(1000, 1000, 640)

        self.assertGreater(len(tiles), 1)

        for x, y, size in tiles:
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x + size, 1000)
            self.assertLessEqual(y + size, 1000)

        # Les quatre coins doivent etre couverts par au moins une tuile.
        for corner_x, corner_y in [(0, 0), (999, 0), (0, 999), (999, 999)]:
            covered = any(
                x <= corner_x < x + size and y <= corner_y < y + size
                for x, y, size in tiles
            )
            self.assertTrue(covered, f"coin ({corner_x}, {corner_y}) non couvert")

    def test_tile_count_is_bounded(self):
        from .ai.slicing import MAX_TILES, plan_tiles

        tiles = plan_tiles(6000, 4000, 640)

        self.assertLessEqual(len(tiles), MAX_TILES)

    def test_should_slice_only_for_large_images(self):
        from .ai.slicing import should_slice

        self.assertFalse(should_slice(640, 640, 640))
        self.assertFalse(should_slice(900, 900, 640))
        self.assertTrue(should_slice(1000, 1000, 640))


class DetectionDetailModeTests(APITestCase):
    """Le parametre `detail` de l'API de detection."""

    def setUp(self):
        self.user = User.objects.create_user(username="detail", password="Detail2026!")
        self.client.force_authenticate(user=self.user)

    def _post(self, query):
        image = _sample_image()

        try:
            with open(image, "rb") as handle:
                return self.client.post(
                    f"{reverse('ingredient-detect')}?{query}",
                    {"image": handle},
                    format="multipart",
                )
        finally:
            image.unlink(missing_ok=True)

    def test_detail_flag_is_forwarded(self):
        with patch("ingredients.ai.detector.detect_ingredients") as detect:
            detect.return_value = []

            response = self._post("detail=1")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIs(detect.call_args.kwargs["detail"], True)
        self.assertIs(response.data["detail"], True)

    def test_detail_flag_can_be_disabled(self):
        with patch("ingredients.ai.detector.detect_ingredients") as detect:
            detect.return_value = []

            response = self._post("detail=0")

        self.assertIs(detect.call_args.kwargs["detail"], False)
        self.assertIs(response.data["detail"], False)

    def test_detail_is_automatic_when_absent(self):
        with patch("ingredients.ai.detector.detect_ingredients") as detect:
            detect.return_value = []

            response = self._post("")

        self.assertIsNone(detect.call_args.kwargs["detail"])
        self.assertIsNone(response.data["detail"])
