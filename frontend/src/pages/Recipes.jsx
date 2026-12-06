import { useCallback, useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";

import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import {
  IconArrowRight,
  IconCheck,
  IconClock,
  IconLeaf,
  IconNutrition,
  IconUser,
} from "../components/Icons";
import { normalizeTitle, recipePhoto } from "../utils/recipeImages";
import api from "../services/api";
import "./Recipes.css";

const CATEGORIES = [
  { value: "all", label: "Toutes" },
  { value: "breakfast", label: "Petit-déjeuner" },
  { value: "lunch", label: "Déjeuner" },
  { value: "dinner", label: "Dîner" },
  { value: "snack", label: "Collation" },
];

const SUGGESTION_COUNT = 3;

function Recipes() {
  const navigate = useNavigate();
  const location = useLocation();

  const [recipes, setRecipes] = useState([]);
  const [history, setHistory] = useState([]);

  const [category, setCategory] = useState("all");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  const [selectedId, setSelectedId] = useState(null);
  const [detail, setDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [addingToCart, setAddingToCart] = useState(false);

  const handleUnauthorized = useCallback(() => {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("user");

    navigate("/login", { replace: true });
  }, [navigate]);

  const describeError = (err, fallback) => {
    const data = err.response?.data;

    if (data && typeof data === "object") {
      const message = Object.values(data).flat().join(" ");

      if (message) return message;
    }

    return fallback;
  };

  // ==========================================
  // SUGGESTIONS (US-07)
  // ==========================================
  const loadSuggestions = useCallback(
    async (selectedCategory = "all") => {
      try {
        setError("");

        const params = { limit: SUGGESTION_COUNT };

        if (selectedCategory !== "all") {
          params.category = selectedCategory;
        }

        const response = await api.get("recipes/suggestions/", { params });

        setRecipes(response.data?.recipes || []);
      } catch (err) {
        if (err.response?.status === 401) {
          handleUnauthorized();
          return;
        }

        setError(
          describeError(
            err,
            "Impossible de charger les suggestions de recettes."
          )
        );
      }
    },
    [handleUnauthorized]
  );

  // ==========================================
  // HISTORIQUE DES RECETTES CONSULTÉES (US-10)
  // ==========================================
  const loadHistory = useCallback(async () => {
    try {
      const response = await api.get("recipes/history/", {
        params: { limit: 6 },
      });

      setHistory(response.data?.results || []);
    } catch (err) {
      if (err.response?.status === 401) {
        handleUnauthorized();
      }
    }
  }, [handleUnauthorized]);

  useEffect(() => {
    let active = true;

    const load = async () => {
      setLoading(true);

      await Promise.all([loadSuggestions("all"), loadHistory()]);

      if (active) setLoading(false);
    };

    load();

    return () => {
      active = false;
    };
  }, [loadSuggestions, loadHistory]);

  // Arrivée depuis la page Ingrédients après une détection IA :
  // les ingrédients viennent d'être enregistrés, les suggestions sont à jour.
  useEffect(() => {
    const detectes = location.state?.fromDetection;

    if (!detectes) return;

    setNotice(
      `${detectes} ingrédient(s) ajouté(s) à votre inventaire — ` +
        "suggestions recalculées à partir de votre frigo."
    );

    // Consomme l'état pour ne pas réafficher le message au retour arrière
    navigate("/recipes", { replace: true, state: null });

    const timer = window.setTimeout(() => setNotice(""), 7000);

    return () => window.clearTimeout(timer);
  }, [location.state, navigate]);

  const handleCategoryChange = async (value) => {
    setCategory(value);
    setGenerating(true);

    await loadSuggestions(value);

    setGenerating(false);
  };

  const handleGenerate = async () => {
    setGenerating(true);
    setNotice("");

    await loadSuggestions(category);

    setNotice("Nouvelles suggestions générées selon votre inventaire.");
    setGenerating(false);

    window.setTimeout(() => setNotice(""), 4000);
  };

  // ==========================================
  // FICHE RECETTE (US-08 / US-09)
  // ==========================================
  const openRecipe = async (recipeId) => {
    setSelectedId(recipeId);
    setDetail(null);
    setDetailLoading(true);
    setError("");

    try {
      const response = await api.get(`recipes/${recipeId}/`);

      setDetail(response.data);
      await loadHistory();
    } catch (err) {
      if (err.response?.status === 401) {
        handleUnauthorized();
        return;
      }

      setError(describeError(err, "Impossible de charger cette recette."));
      setSelectedId(null);
    } finally {
      setDetailLoading(false);
    }
  };

  const closeRecipe = () => {
    setSelectedId(null);
    setDetail(null);
  };

  const addMissingToShoppingList = async () => {
    if (!detail) return;

    setAddingToCart(true);
    setError("");

    try {
      const response = await api.post(
        `recipes/${detail.id}/shopping-list/`
      );

      setNotice(
        response.data?.message ||
          "Les ingrédients manquants ont été ajoutés à votre liste de courses."
      );

      window.setTimeout(() => setNotice(""), 4000);
    } catch (err) {
      if (err.response?.status === 401) {
        handleUnauthorized();
        return;
      }

      setError(
        describeError(err, "Impossible de mettre à jour la liste de courses.")
      );
    } finally {
      setAddingToCart(false);
    }
  };

  const removeHistoryEntry = async (historyId) => {
    try {
      await api.delete(`recipes/history/${historyId}/`);
      await loadHistory();
    } catch (err) {
      if (err.response?.status === 401) {
        handleUnauthorized();
      }
    }
  };

  const missingIngredients = (detail?.ingredients || []).filter(
    (ingredient) => !ingredient.available && !ingredient.optional
  );

  const substitutions = (detail?.ingredients || [])
    .filter(
      (ingredient) =>
        !ingredient.available &&
        (ingredient.substitutes || []).length > 0
    )
    .map((ingredient) => ({
      from: ingredient.name,
      to: ingredient.substitutes.join(", "),
    }));

  return (
    <div className="refrigerator-layout">
      <Sidebar />

      <div className="main-wrapper">
        <Navbar />

        <main className="main-content recipes-page">
          <div className="recipes-heading">
            <div>
              <p className="recipes-eyebrow">CUISINE INTELLIGENTE</p>
              <h1>
                Vos recettes <span>personnalisées</span>
              </h1>
              <p className="recipes-subtitle">
                Suggestions calculées à partir des ingrédients de votre
                inventaire et de votre profil alimentaire.
              </p>
            </div>

            <button
              type="button"
              className="generate-recipes-btn"
              onClick={handleGenerate}
              disabled={generating}
            >
              <span>✦</span>
              {generating ? "Génération..." : `Générer ${SUGGESTION_COUNT} recettes`}
            </button>
          </div>

          <section className="recipes-recommendation-banner">
            <div className="recipes-banner-icon">✦</div>

            <div>
              <strong>Suggestions adaptées à votre inventaire</strong>
              <p>
                {detailLoading
                  ? "Chargement de la recette..."
                  : "Chaque recette est comparée à vos ingrédients disponibles et filtrée selon votre profil alimentaire."}
              </p>
            </div>

            <span className="recipes-banner-count">
              {recipes.length} recette{recipes.length > 1 ? "s" : ""}
            </span>
          </section>

          {notice && (
            <div className="recipes-notice" role="status">
              <span>✓</span>
              <p>{notice}</p>
              <button
                type="button"
                onClick={() => setNotice("")}
                aria-label="Fermer le message"
              >
                ×
              </button>
            </div>
          )}

          {error && (
            <div className="recipes-notice error" role="alert">
              <span>!</span>
              <p>{error}</p>
              <button
                type="button"
                onClick={() => setError("")}
                aria-label="Fermer le message"
              >
                ×
              </button>
            </div>
          )}

          <div className="recipes-toolbar">
            <div>
              <h2>Recettes recommandées</h2>
              <p>
                {loading
                  ? "Analyse de votre inventaire..."
                  : `${recipes.length} suggestion(s) pour votre réfrigérateur.`}
              </p>
            </div>

            <div className="recipes-filters" aria-label="Filtrer les recettes">
              {CATEGORIES.map((item) => (
                <button
                  key={item.value}
                  type="button"
                  className={
                    category === item.value
                      ? "recipe-filter active"
                      : "recipe-filter"
                  }
                  onClick={() => handleCategoryChange(item.value)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          {loading ? (
            <section
              className="recipes-grid recipe-skeleton-grid"
              aria-busy="true"
              aria-label="Chargement des suggestions"
            >
              {[0, 1, 2].map((item) => (
                <article className="recipe-card recipe-skeleton" key={item}>
                  <div className="recipe-skeleton-visual" />
                  <div className="recipe-skeleton-body">
                    <span className="skeleton-line skeleton-line-title" />
                    <span className="skeleton-line" />
                    <span className="skeleton-line skeleton-line-short" />
                    <span className="skeleton-line skeleton-line-meta" />
                  </div>
                </article>
              ))}
            </section>
          ) : recipes.length === 0 ? (
            <div className="recipes-empty">
              Aucune recette ne correspond à votre inventaire et à votre
              profil pour le moment. Ajoutez des ingrédients ou assouplissez
              vos restrictions.
            </div>
          ) : (
            <section className="recipes-grid">
              {recipes.map((recipe) => {
                const requiredMissing =
                  recipe.required_missing_count ?? recipe.missing_count;

                return (
                <article className="recipe-card" key={recipe.id}>
                  <div className="recipe-card-visual">
                    <RecipeVisual recipe={recipe} />
                    <span className="recipe-category">
                      {recipe.category_label}
                    </span>
                    <span className="recipe-match">
                      <b>{recipe.match_score}%</b>
                      <small>Compatibilité</small>
                    </span>
                  </div>

                  <div className="recipe-card-body">
                    <h3>{recipe.title}</h3>
                    <p className="recipe-description">{recipe.description}</p>

                    <div className="recipe-meta">
                      <span>
                        <IconClock size={14} />
                        {recipe.total_time} min
                      </span>
                      <span>
                        <IconUser size={14} />
                        {recipe.servings} portion
                        {recipe.servings > 1 ? "s" : ""}
                      </span>
                      <span>
                        <IconNutrition size={14} />
                        {recipe.calories} kcal
                      </span>
                    </div>

                    <div className="recipe-availability">
                      <span className="availability-have">
                        <IconCheck size={13} />
                        {recipe.available.length} disponible
                        {recipe.available.length > 1 ? "s" : ""}
                      </span>
                      <span className="availability-missing">
                        + {requiredMissing} manquant
                        {requiredMissing > 1 ? "s" : ""}
                      </span>

                      <span className="availability-nutrition">
                        <IconLeaf size={13} />
                        {recipe.nutrition_fit}% apport cible
                      </span>
                    </div>

                    <button
                      type="button"
                      className="recipe-details-btn"
                      onClick={() => openRecipe(recipe.id)}
                    >
                      Voir la fiche recette <IconArrowRight size={15} />
                    </button>
                  </div>
                </article>
                );
              })}
            </section>
          )}

          {/* US-10 : recettes consultées */}
          <section className="recipes-history-panel">
            <div className="recipes-history-heading">
              <div>
                <p className="recipes-eyebrow">MES DERNIÈRES CONSULTATIONS</p>
                <h2>Recettes consultées</h2>
                <p>
                  Retrouvez les recettes que vous avez ouvertes récemment.
                </p>
              </div>
            </div>

            {history.length === 0 ? (
              <div className="recipes-empty">
                Aucune recette consultée pour l'instant.
              </div>
            ) : (
              <ul className="recipes-history-list">
                {history.map((entry) => (
                  <li key={entry.id} className="recipes-history-item">
                    <span className="history-emoji">
                      <RecipeVisual recipe={entry.recipe} />
                    </span>

                    <div className="history-copy">
                      <button
                        type="button"
                        className="history-title"
                        onClick={() => openRecipe(entry.recipe.id)}
                      >
                        {entry.recipe.title}
                      </button>

                      <span className="history-meta">
                        {entry.recipe.category_label} ·{" "}
                        {entry.recipe.total_time} min · consultée{" "}
                        {entry.times_consulted} fois ·{" "}
                        {new Date(entry.last_consulted_at).toLocaleString(
                          "fr-FR"
                        )}
                      </span>
                    </div>

                    <span className="history-score">
                      {entry.recipe.match_score}%
                    </span>

                    <button
                      type="button"
                      className="history-remove"
                      onClick={() => removeHistoryEntry(entry.id)}
                      aria-label={`Retirer ${entry.recipe.title} de l'historique`}
                      title="Retirer de l'historique"
                    >
                      ×
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </main>
      </div>

      {selectedId && (
        <div
          className="recipe-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeRecipe();
          }}
        >
          <section
            className="recipe-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="recipe-modal-title"
          >
            {detailLoading || !detail ? (
              <div className="recipe-modal-loading">
                Chargement de la fiche recette...
              </div>
            ) : (
              <>
                <div className="recipe-modal-header">
                  <div>
                    <p className="recipes-eyebrow">FICHE RECETTE</p>
                    <h2 id="recipe-modal-title">
                      {detail.title}
                    </h2>
                    <p>
                      {detail.category_label} · {detail.total_time} min ·{" "}
                      {detail.servings} portion
                      {detail.servings > 1 ? "s" : ""} · Score{" "}
                      {detail.match_score}% ·{" "}
                      {detail.score_source === "ml"
                        ? "classement par le modèle IA"
                        : "classement par les règles"}{" "}
                      ({detail.rule_score}% de compatibilité)
                    </p>
                  </div>

                  <button
                    type="button"
                    className="recipe-modal-close"
                    onClick={closeRecipe}
                    aria-label="Fermer"
                  >
                    ×
                  </button>
                </div>

                <div className="recipe-modal-content">
                  {detail.blocked_by?.length > 0 && (
                    <div className="recipe-warning">
                      <span>⚠</span>
                      <p>
                        Cette recette contient un ingrédient incompatible avec
                        votre profil : {detail.blocked_by.join(", ")}.
                      </p>
                    </div>
                  )}

                  {detail.respects_prep_time === false && (
                    <div className="recipe-warning soft">
                      <span>◷</span>
                      <p>
                        Le temps de préparation dépasse la limite de{" "}
                        {detail.total_time} min définie dans votre profil.
                      </p>
                    </div>
                  )}

                  <div className="recipe-detail-section">
                    <h3>
                      Ingrédients nécessaires ({detail.available.length}{" "}
                      disponible
                      {detail.available.length > 1 ? "s" : ""} ·{" "}
                      {missingIngredients.length} manquant
                      {missingIngredients.length > 1 ? "s" : ""})
                    </h3>

                    <div className="recipe-ingredient-list">
                      {detail.ingredients.map((ingredient) => (
                        <div
                          className="recipe-ingredient-row"
                          key={ingredient.id}
                        >
                          <span
                            className={
                              ingredient.available
                                ? "ingredient-status available"
                                : "ingredient-status missing"
                            }
                          >
                            {ingredient.available ? "✓" : "+"}
                          </span>

                          <span>
                            {ingredient.name}
                            {ingredient.optional ? " (facultatif)" : ""}
                          </span>

                          <strong>
                            {ingredient.quantity} {ingredient.unit}
                          </strong>

                          <small>
                            {ingredient.available
                              ? ingredient.is_staple
                                ? "Ingrédient de base"
                                : "Disponible"
                              : "Manquant"}
                          </small>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="recipe-detail-section">
                    <h3>Informations nutritionnelles par portion</h3>

                    <div className="recipe-nutrition-grid">
                      {detail.nutrition.map((item) => (
                        <div
                          className="recipe-nutrition-cell"
                          key={item.key}
                        >
                          <span>{item.label}</span>
                          <strong>
                            {item.value} <small>{item.unit}</small>
                          </strong>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="recipe-detail-two-columns">
                    <div className="recipe-detail-section">
                      <h3>Ustensiles</h3>
                      <ul className="recipe-simple-list">
                        {detail.utensils.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="recipe-detail-section">
                      <h3>Substitutions proposées</h3>

                      {substitutions.length === 0 ? (
                        <p className="recipe-substitution">
                          Tous les ingrédients principaux sont disponibles.
                        </p>
                      ) : (
                        substitutions.map((item) => (
                          <p
                            className="recipe-substitution"
                            key={item.from}
                          >
                            <strong>{item.from}</strong>
                            <span> peut être remplacé par </span>
                            <strong>{item.to}</strong>
                          </p>
                        ))
                      )}
                    </div>
                  </div>

                  <div className="recipe-detail-section">
                    <h3>Étapes de préparation</h3>
                    <ol className="recipe-steps">
                      {detail.steps.map((step) => (
                        <li key={step.order}>
                          <span>{step.order}</span>
                          {step.instruction}
                          {step.duration ? ` (${step.duration} min)` : ""}
                        </li>
                      ))}
                    </ol>
                  </div>
                </div>

                <div className="recipe-modal-footer">
                  <button
                    type="button"
                    className="recipe-secondary-btn"
                    onClick={closeRecipe}
                  >
                    Fermer
                  </button>

                  <button
                    type="button"
                    className="recipe-primary-btn"
                    onClick={addMissingToShoppingList}
                    disabled={
                      addingToCart || missingIngredients.length === 0
                    }
                  >
                    {addingToCart
                      ? "Ajout en cours..."
                      : missingIngredients.length === 0
                        ? "Aucun ingrédient manquant"
                        : `Ajouter les ${missingIngredients.length} ingrédient(s) manquant(s)`}
                  </button>
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

/* ---------- Visuel d'une recette ---------- */

// Teintes des logos monogrammes, pour les recettes sans photo connue.
const LOGO_TINTS = [
  ["#103528", "#20583f"],
  ["#0b2a1f", "#2a6a4a"],
  ["#163d2d", "#123a2b"],
];

/** Hash stable : une même recette garde toujours la même teinte de logo. */
function hashTitle(seed) {
  let hash = 0;

  for (let i = 0; i < seed.length; i += 1) {
    hash = (hash * 31 + seed.charCodeAt(i)) % 1000003;
  }

  return hash;
}

/** Visuel de carte : photo quand elle est fiable, sinon logo monogramme. */
function RecipeVisual({ recipe }) {
  const photo = recipePhoto(recipe);

  if (photo) {
    return (
      <img
        className="recipe-visual-img"
        src={photo}
        alt=""
        loading="lazy"
      />
    );
  }

  const title = String(recipe?.title ?? "").trim();
  const seed = normalizeTitle(title || String(recipe?.id ?? "friglab"));
  const tint = LOGO_TINTS[hashTitle(seed) % LOGO_TINTS.length];

  return (
    <div
      className="recipe-visual-logo"
      style={{ backgroundImage: `linear-gradient(145deg, ${tint[0]}, ${tint[1]})` }}
      aria-hidden="true"
    >
      <span>{(title[0] || "F").toUpperCase()}</span>
    </div>
  );
}

export default Recipes;
