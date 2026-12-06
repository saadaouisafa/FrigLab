/**
 * Correspondance aliment → photo locale, partagée par l'inventaire
 * et la liste de courses pour que le même produit ait toujours
 * la même image dans l'application.
 */

const FOOD_PHOTOS = [
  { src: "/images/thumb-milk.jpg", keywords: ["lait", "milk", "yaourt", "yogourt", "creme"] },
  { src: "/images/thumb-cheese.jpg", keywords: ["fromage", "cheese"] },
  { src: "/images/thumb-eggs.jpg", keywords: ["oeuf", "egg"] },
  { src: "/images/thumb-chicken.jpg", keywords: ["poulet", "chicken", "dinde", "volaille"] },
  { src: "/images/thumb-tomato.jpg", keywords: ["tomate", "tomato"] },
  { src: "/images/thumb-carrot.jpg", keywords: ["carotte", "carrot"] },
  { src: "/images/thumb-onion.jpg", keywords: ["oignon", "onion", "echalote"] },
  { src: "/images/thumb-rice.jpg", keywords: ["riz", "rice", "semoule", "quinoa"] },
  { src: "/images/thumb-apple.jpg", keywords: ["pomme", "apple"] },
  { src: "/images/thumb-lettuce.jpg", keywords: ["salade", "laitue", "lettuce", "mache", "epinard"] },
];

export function normalizeFoodName(value = "") {
  return String(value)
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    // Les ligatures ne se décomposent pas : « Œufs » doit devenir « oeufs ».
    .replace(/œ/g, "oe")
    .replace(/æ/g, "ae");
}

/** Photo correspondant au nom de l'aliment, ou null si inconnu. */
export function getFoodPhoto(name = "") {
  const value = normalizeFoodName(name);

  if (!value) return null;

  // « pomme de terre » ne doit pas hériter de la photo de la pomme.
  if (value.includes("pomme de terre") || value.includes("patate")) return null;

  const match = FOOD_PHOTOS.find(({ keywords }) =>
    keywords.some((keyword) => value.includes(keyword))
  );

  return match ? match.src : null;
}
