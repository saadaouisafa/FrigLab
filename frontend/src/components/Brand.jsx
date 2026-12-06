import { IconSnowflake } from "./Icons";

/**
 * Signature de marque commune : pastille glacée + nom.
 * `tone` décrit le fond sur lequel la marque est posée :
 * "light" pour un fond clair (texte foncé), "dark" pour un fond sombre.
 */
function Brand({ tone = "light", size = 34, className = "" }) {
  return (
    <span className={`brand brand--${tone} ${className}`.trim()}>
      <span className="brand-mark" style={{ width: size, height: size }}>
        <IconSnowflake size={Math.round(size * 0.54)} />
      </span>
      <span className="brand-word">
        Frig<strong>Lab</strong>
      </span>
    </span>
  );
}

export default Brand;
