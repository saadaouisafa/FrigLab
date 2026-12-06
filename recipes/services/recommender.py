"""
Moteur de recommandation des recettes (US-07, US-09).

Le score de compatibilité compare les ingrédients d'une recette avec
l'inventaire de l'utilisateur. Les préférences et restrictions saisies
dans le profil alimentaire filtrent les recettes proposées.
"""

import re
import unicodedata

from accounts.models import FoodProfile
from ingredients.models import Ingredient

# ==========================================
# NORMALISATION DES NOMS D'INGRÉDIENTS
# ==========================================

# Le modèle YOLO renvoie des noms anglais, l'interface et les recettes
# utilisent le français : chaque variante est ramenée à une clé unique.
INGREDIENT_ALIASES = {
    "almond": ["amande", "amandes"],
    "apple": ["pomme", "pommes"],
    "asparagus": ["asperge", "asperges"],
    "avocado": ["avocat", "avocats"],
    "bakingpowder": ["levure chimique", "poudre a lever"],
    "bakingsoda": ["bicarbonate", "bicarbonate de soude"],
    "banana": ["banane", "bananes"],
    "bayleaves": ["laurier", "feuille de laurier"],
    "beef": ["boeuf", "viande de boeuf", "steak hache"],
    "bellpepper": ["poivron", "poivrons", "poivron rouge", "poivron vert"],
    "bread": ["pain", "pain de mie", "baguette"],
    "broccoli": ["brocoli", "brocolis"],
    "butter": ["beurre"],
    "cabbage": ["chou"],
    "carrot": ["carotte", "carottes"],
    "cauliflower": ["chou fleur"],
    "celery": ["celeri", "branche de celeri"],
    "cheese": ["fromage", "fromage frais"],
    "chicken": ["poulet", "viande de poulet"],
    "chickenbreast": ["blanc de poulet", "filet de poulet", "escalope de poulet"],
    "chilipepper": ["piment", "piment fort"],
    "chocolate": ["chocolat"],
    "cinnamon": ["cannelle"],
    "corn": ["mais", "mais doux"],
    "cream": ["creme", "creme fraiche", "creme liquide"],
    "cucumber": ["concombre", "concombres"],
    "egg": ["oeuf", "oeufs", "oeuf frais"],
    "eggplant": ["aubergine", "aubergines"],
    "fish": ["poisson", "filet de poisson"],
    "flour": ["farine"],
    "garlic": ["ail", "gousse d ail", "ail ecrase"],
    "ginger": ["gingembre"],
    "grapes": ["raisin", "raisins"],
    "grated_cheese": ["fromage rape", "fromage râpe"],
    "greenonion": ["oignon vert", "ciboule", "ciboulette chinoise"],
    "honey": ["miel"],
    "hotsauce": ["sauce piquante", "harissa"],
    "jam": ["confiture"],
    "ketchup": ["ketchup", "tomato ketchup"],
    "leek": ["poireau", "poireaux"],
    "lemon": ["citron", "citrons", "jus de citron"],
    "lettuce": ["salade", "laitue"],
    "lime": ["citron vert"],
    "mango": ["mangue"],
    "mayonaise": ["mayonnaise"],
    "milk": ["lait", "lait entier", "lait demi ecreme"],
    "mushrooms": ["champignon", "champignons", "champignon de paris"],
    "mustard": ["moutarde"],
    "noodles": ["nouilles", "pates chinoises"],
    "nuts": ["noix", "fruits a coque", "amandes effilees"],
    "oil": ["huile", "huile d olive", "huile de tournesol"],
    "onion": ["oignon", "oignons"],
    "orange": ["orange", "oranges"],
    "paprika": ["paprika"],
    "parsley": ["persil"],
    "pasta": ["pates", "pates alimentaires", "penne", "macaroni"],
    "peach": ["peche", "peches"],
    "peanutbutter": ["beurre de cacahuete"],
    "pear": ["poire", "poires"],
    "peas": ["petits pois", "pois"],
    "pecans": ["noix de pecan"],
    "pepper": ["poivre", "poivre noir"],
    "pineapple": ["ananas"],
    "plum": ["prune", "prunes"],
    "potato": ["pomme de terre", "pommes de terre", "patate"],
    "quinoa": ["quinoa"],
    "raddish": ["radis"],
    "redwine": ["vin rouge"],
    "rice": ["riz", "riz basmati", "riz long"],
    "rosemary": ["romarin"],
    "salmon": ["saumon", "pave de saumon"],
    "salt": ["sel"],
    "sausage": ["saucisse", "saucisses", "merguez"],
    "shrimp": ["crevette", "crevettes"],
    "soybeans": ["soja", "feves de soja"],
    "soysauce": ["sauce soja"],
    "spaghetti": ["spaghetti", "spaghettis"],
    "spinach": ["epinard", "epinards"],
    "strawberries": ["fraise", "fraises"],
    "sugar": ["sucre", "sucre en poudre"],
    "sweetpotato": ["patate douce"],
    "tomato": ["tomate", "tomates", "tomate fraiche"],
    "tomatosauce": ["sauce tomate", "coulis de tomate", "puree de tomate"],
    "tortillas": ["tortilla", "tortillas", "galette de ble"],
    "turnip": ["navet", "navets"],
    "water": ["eau"],
    "watermelon": ["pasteque"],
    "yogurt": ["yaourt", "yaourts", "yogourt", "yoghurt"],
    "zucchini": ["courgette", "courgettes"],

    # Ingrédients complémentaires utilisés dans les recettes
    "basil": ["basilic"],
    "breadcrumbs": ["chapelure"],
    "chickpeas": ["pois chiche", "pois chiches"],
    "coriander": ["coriandre"],
    "cornstarch": ["fecule", "fecule de mais"],
    "couscous": ["semoule", "couscous"],
    "cumin": ["cumin"],
    "lentils": ["lentille", "lentilles"],
    "mint": ["menthe"],
    "oats": ["flocons d avoine", "avoine"],
    "oregano": ["origan"],
    "sesame": ["sesame", "graines de sesame"],
    "stock": ["bouillon", "bouillon de legumes"],
    "thyme": ["thym"],
    "turmeric": ["curcuma", "safran des indes"],
    "tuna": ["thon", "thon en conserve"],
    "turkey": ["dinde", "escalope de dinde"],
    "vinegar": ["vinaigre", "vinaigre de cidre"],
}


def normalize_text(value):
    """Minuscules, sans accents ni ponctuation."""
    text = str(value or "")
    text = text.replace("œ", "oe").replace("Œ", "OE")
    text = text.replace("æ", "ae").replace("Æ", "AE")
    text = unicodedata.normalize("NFD", text)
    text = "".join(
        character for character in text
        if unicodedata.category(character) != "Mn"
    )
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def _singularize(word):
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def normalize_name(value):
    """Normalise un nom d'ingrédient (accents, ponctuation, pluriel simple)."""
    return " ".join(
        _singularize(word) for word in normalize_text(value).split()
    )


_NAME_TO_CANONICAL = {}

for _canonical, _variants in INGREDIENT_ALIASES.items():
    for _variant in [_canonical, *_variants]:
        _NAME_TO_CANONICAL[normalize_name(_variant)] = _canonical


def canonical_name(value):
    """
    Retourne la clé canonique d'un ingrédient.
    Les noms inconnus sont simplement normalisés.
    """
    normalized = normalize_name(value)

    if normalized in _NAME_TO_CANONICAL:
        return _NAME_TO_CANONICAL[normalized]

    # Correspondance partielle : « tomate cerise » -> « tomate »
    tokens = set(normalized.split())

    for known_name, canonical in _NAME_TO_CANONICAL.items():
        known_tokens = set(known_name.split())

        if known_tokens and known_tokens.issubset(tokens):
            return canonical

    return normalized


# ==========================================
# COMPATIBILITÉ AVEC LE PROFIL ALIMENTAIRE
# ==========================================

# Tags de recette acceptés pour chaque régime du profil.
DIET_COMPATIBILITY = {
    "omnivore": None,
    "vegetarian": {"vegetarian", "vegan"},
    "vegan": {"vegan"},
    "pescatarian": {"pescatarian", "vegetarian", "vegan"},
    "gluten_free": {"gluten_free"},
    "lactose_free": {"lactose_free"},
    "halal": {"halal"},
}

DISLIKED_PENALTY = 12


def get_food_profile(user):
    profile, _ = FoodProfile.objects.get_or_create(user=user)
    return profile


def diet_is_compatible(recipe, profile):
    """Vérifie que la recette respecte le régime choisi."""
    required_tags = DIET_COMPATIBILITY.get(profile.diet)

    if required_tags is None:
        return True

    return bool(set(recipe.diet_tags or []) & required_tags)


def build_forbidden_names(profile):
    """
    Ingrédients à exclure totalement : allergies et restrictions.
    """
    forbidden = set()

    for value in list(profile.allergies or []) + list(profile.restrictions or []):
        forbidden.add(canonical_name(value))

    return forbidden


def build_disliked_names(profile):
    return {canonical_name(value) for value in (profile.disliked_ingredients or [])}


# ==========================================
# INVENTAIRE UTILISATEUR
# ==========================================

def build_inventory(user):
    """
    Inventaire indexé par nom canonique : {clé: {"name": ..., "quantity": ...}}.
    """
    inventory = {}

    for ingredient in Ingredient.objects.filter(user=user):
        key = canonical_name(ingredient.name)
        entry = inventory.setdefault(
            key,
            {
                "name": ingredient.name,
                "quantity": 0.0,
                "unit": ingredient.unit or "",
            }
        )
        entry["quantity"] += float(ingredient.quantity or 0)

    return inventory


# ==========================================
# ÉVALUATION D'UNE RECETTE
# ==========================================

def evaluate_recipe(recipe, inventory, profile, forbidden=None, disliked=None):
    """
    Compare une recette à l'inventaire.

    Retourne un dict contenant le score de compatibilité, les ingrédients
    disponibles et les ingrédients manquants.
    """
    if forbidden is None:
        forbidden = build_forbidden_names(profile)

    if disliked is None:
        disliked = build_disliked_names(profile)

    available = []
    missing = []
    matched_optional = 0
    optional_total = 0
    penalty = 0

    required_total = 0
    required_matched = 0

    for ingredient in recipe.ingredients.all():
        key = canonical_name(ingredient.name)

        if key in forbidden:
            return None

        is_available = key in inventory or ingredient.is_staple

        if is_available:
            available.append({
                "name": ingredient.name,
                "quantity": ingredient.quantity,
                "unit": ingredient.unit,
                "is_staple": ingredient.is_staple,
            })

            if not ingredient.optional and not ingredient.is_staple:
                required_matched += 1

            if ingredient.optional and not ingredient.is_staple:
                matched_optional += 1
        else:
            missing.append({
                "name": ingredient.name,
                "quantity": ingredient.quantity,
                "unit": ingredient.unit,
                "optional": ingredient.optional,
                "substitutes": ingredient.substitutes or [],
            })

        if not ingredient.optional and not ingredient.is_staple:
            required_total += 1

        if ingredient.optional and not ingredient.is_staple:
            optional_total += 1

        if key in disliked:
            penalty += DISLIKED_PENALTY

    required_ratio = (
        required_matched / required_total if required_total else 1.0
    )
    optional_ratio = (
        matched_optional / optional_total if optional_total else 0.0
    )

    score = (required_ratio + 0.05 * optional_ratio) * 100 - penalty
    score = max(0, min(100, round(score)))

    return {
        "score": score,
        "available": available,
        "missing": missing,
        "missing_count": len(missing),
        "required_total": required_total,
        "required_matched": required_matched,
    }


def is_time_compatible(recipe, profile):
    if not profile.max_prep_time:
        return True

    return recipe.total_time <= profile.max_prep_time


# ==========================================
# CLASSEMENT PAR LE MODÈLE (APPROCHE HYBRIDE)
# ==========================================

def apply_ml_scores(results, profile, inventory, disliked):
    """
    Ajoute un score prédit par le modèle de classement à chaque recette.

    Le filtrage reste assuré par les règles (régime, allergies, restrictions,
    temps) : le modèle n'intervient que sur l'ordonnancement final. Si
    l'artefact est absent, `score` conserve la valeur des règles.
    """
    from accounts.services.nutrition import portion_target
    from recipes.ml.features import build_features
    from recipes.ml.ranker import predict_scores

    if not results:
        return results

    target_calories = portion_target(profile)
    inventory_keys = set(inventory.keys())
    feature_rows = []

    for item in results:
        features = build_features(
            item["recipe"],
            inventory_keys,
            disliked,
            target_calories=target_calories,
            max_prep_time=profile.max_prep_time,
            diet_match=True
        )

        item["features"] = features
        item["rule_score"] = item["score"]
        feature_rows.append(features)

    predictions = predict_scores(feature_rows)

    for index, item in enumerate(results):
        if predictions is None:
            item["score_source"] = "rules"
            continue

        item["score"] = round(predictions[index])
        item["score_source"] = "ml"

    return results


def recommend_recipes(user, limit=3, category=None):
    """
    Retourne les meilleures recettes pour l'inventaire et le profil
    de l'utilisateur (US-07).
    """
    from recipes.models import Recipe

    profile = get_food_profile(user)
    inventory = build_inventory(user)

    forbidden = build_forbidden_names(profile)
    disliked = build_disliked_names(profile)

    queryset = Recipe.objects.prefetch_related("ingredients", "steps")

    if category:
        queryset = queryset.filter(category=category)

    results = []

    for recipe in queryset:
        if not diet_is_compatible(recipe, profile):
            continue

        if not is_time_compatible(recipe, profile):
            continue

        evaluation = evaluate_recipe(
            recipe,
            inventory,
            profile,
            forbidden=forbidden,
            disliked=disliked
        )

        if evaluation is None:
            continue

        results.append({"recipe": recipe, **evaluation})

    apply_ml_scores(results, profile, inventory, disliked)

    results.sort(
        key=lambda item: (
            -item["score"],
            -item["rule_score"],
            item["missing_count"],
            item["recipe"].total_time,
            item["recipe"].title,
        )
    )

    return results[:limit], profile, inventory
