import { getFoodPhoto } from "../utils/foodPhotos";

/**
 * Vignette d'un produit : affiche sa photo locale quand elle existe.
 * Sinon rien n'est rendu : le libellé reste lisible sans fausse image.
 */
function FoodThumb({ name, className = "food-thumb" }) {
  const photo = getFoodPhoto(name);

  if (!photo) return null;

  return (
    <img
      className={className}
      src={photo}
      alt=""
      loading="lazy"
    />
  );
}

export default FoodThumb;
