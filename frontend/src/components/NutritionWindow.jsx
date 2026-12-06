import { useEffect, useRef } from "react";

import NutritionPanel from "./NutritionPanel";

/**
 * Fenêtre modale du suivi nutritionnel (raccourci depuis le tableau de bord).
 * Le contenu est mutualisé avec la page `/nutrition` via `NutritionPanel`.
 */
const NutritionWindow = ({ open, onClose, onDayChange, initialDate }) => {
  const dialogRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;

    const onKeyDown = (event) => {
      if (event.key === "Escape") onClose();
    };

    document.addEventListener("keydown", onKeyDown);

    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";

    dialogRef.current?.focus();

    return () => {
      document.removeEventListener("keydown", onKeyDown);
      document.body.style.overflow = previousOverflow;
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="nutrition-overlay"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        className="nutrition-window"
        role="dialog"
        aria-modal="true"
        aria-labelledby="nutrition-window-title"
        tabIndex={-1}
        ref={dialogRef}
      >
        <NutritionPanel
          variant="modal"
          onClose={onClose}
          onDayChange={onDayChange}
          initialDate={initialDate}
        />
      </div>
    </div>
  );
};

export default NutritionWindow;
