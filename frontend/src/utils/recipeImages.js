/**
 * Choix du visuel d'une recette.
 *
 * Règle unique : on n'affiche une photo que si elle est CERTAINE.
 *   1. l'API fournit une image pour la recette  → on l'utilise ;
 *   2. la recette porte un emoji du catalogue   → photo correspondante ;
 *   3. sinon                                    → aucune photo (logo monogramme).
 *
 * Aucun tirage au sort, aucune approximation sur le titre : une nouvelle
 * recette ne reçoit donc jamais la photo d'un autre plat.
 */

// Photo exacte, indexée par l'emoji du catalogue : cette clé décrit le plat
// lui-même, fourni par la base de données.
export const EMOJI_PHOTOS = {
  "🥗": "/images/recipe-salad.jpg",
  "🍳": "/images/recipe-omelette.jpg",
  "🥤": "/images/recipe-smoothie.jpg",
  "🍝": "/images/recipe-pasta.jpg",
  "🍛": "/images/recipe-rice.jpg",
  "🥣": "/images/recipe-soup.jpg",
  "🐟": "/images/recipe-fish.jpg",
  "🐠": "/images/recipe-fish.jpg",
  "🍓": "/images/recipe-fruit-salad.jpg",
  "🥔": "/images/recipe-potatoes.jpg",
  "🥪": "/images/recipe-sandwich.jpg",
  "🍨": "/images/recipe-yogurt.jpg",
  "🍤": "/images/recipe-shrimp.jpg",
  "🍆": "/images/recipe-ratatouille.jpg",
  "🥕": "/images/recipe-lentils.jpg",
  "🍞": "/images/recipe-toast.jpg",
  "🍗": "/images/recipe-chicken.jpg",
  "🍖": "/images/recipe-chicken.jpg",
  "🥧": "/images/recipe-tart.jpg",
  "🍰": "/images/recipe-tart.jpg",
};

export function normalizeTitle(value = "") {
  return String(value)
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/œ/g, "oe")
    .replace(/æ/g, "ae");
}

/** Image fournie par l'API (champ image / image_url / photo), si elle existe. */
export function providedImage(recipe) {
  const candidate = recipe?.image || recipe?.image_url || recipe?.photo;

  return typeof candidate === "string" && candidate.trim()
    ? candidate.trim()
    : null;
}

/** Photo certaine pour cette recette, ou null : on ne devine jamais. */
export function recipePhoto(recipe) {
  const direct = providedImage(recipe);
  if (direct) return direct;

  const emoji = String(recipe?.image_emoji ?? "")
    .replace(/\ufe0f/g, "")
    .trim();

  return emoji && EMOJI_PHOTOS[emoji] ? EMOJI_PHOTOS[emoji] : null;
}
