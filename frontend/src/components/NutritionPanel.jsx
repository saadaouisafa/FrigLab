import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";

import api from "../services/api";
import "./NutritionPanel.css";

/* ---------- Utilitaires ---------- */

const MEAL_ICONS = {
  breakfast: "☕",
  lunch: "🍽️",
  dinner: "🌙",
  snack: "🍎",
};

const MEAL_PLACEHOLDERS = {
  breakfast: "Ex. Flocons d'avoine et banane",
  lunch: "Ex. Riz au poulet",
  dinner: "Ex. Soupe de légumes",
  snack: "Ex. Yaourt nature",
};

const MACRO_META = [
  { key: "protein", label: "Protéines", color: "protein" },
  { key: "carbs", label: "Glucides", color: "carbs" },
  { key: "fat", label: "Lipides", color: "fat" },
];

function todayIso() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;

  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

function shiftIso(iso, days) {
  const date = new Date(`${iso}T12:00:00`);
  date.setDate(date.getDate() + days);

  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 10);
}

function formatDayLabel(iso) {
  const date = new Date(`${iso}T12:00:00`);

  if (iso === todayIso()) return "Aujourd'hui";
  if (iso === shiftIso(todayIso(), -1)) return "Hier";

  return date.toLocaleDateString("fr-FR", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

function formatNumber(value, digits = 0) {
  if (value === null || value === undefined) return "—";

  return Number(value).toLocaleString("fr-FR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

/* ---------- Anneau des calories ---------- */

function CalorieRing({ consumed, target, remaining }) {
  const radius = 78;
  const circumference = 2 * Math.PI * radius;

  const ratio = target ? Math.min(consumed / target, 1) : 0;
  const overflow = target ? consumed > target : false;
  const dash = circumference * ratio;

  const central = target
    ? overflow
      ? { value: formatNumber(Math.abs(remaining)), label: "kcal au-dessus", tone: "over" }
      : { value: formatNumber(remaining), label: "kcal restantes", tone: "under" }
    : { value: formatNumber(consumed), label: "kcal consommées", tone: "neutral" };

  return (
    <div className={`nutrition-ring is-${central.tone}`}>
      <svg viewBox="0 0 180 180" role="img" aria-label={`${central.value} ${central.label}`}>
        <circle className="nutrition-ring-track" cx="90" cy="90" r={radius} />
        <circle
          className={`nutrition-ring-fill${overflow ? " is-over" : ""}`}
          cx="90"
          cy="90"
          r={radius}
          strokeDasharray={`${dash} ${circumference}`}
        />
      </svg>

      <div className="nutrition-ring-center">
        <strong>{central.value}</strong>
        <span>{central.label}</span>
        {target && (
          <small>
            {formatNumber(consumed)} / {formatNumber(target)} kcal
          </small>
        )}
      </div>
    </div>
  );
}

/* ---------- Sélecteur de date ---------- */

function DateNav({ date, onChange }) {
  return (
    <div className="nutrition-date-nav">
      <button type="button" onClick={() => onChange(shiftIso(date, -1))} aria-label="Jour précédent">
        ‹
      </button>
      <span>{formatDayLabel(date)}</span>
      <button
        type="button"
        onClick={() => onChange(shiftIso(date, 1))}
        aria-label="Jour suivant"
        disabled={date >= todayIso()}
      >
        ›
      </button>
    </div>
  );
}

/* ---------- Panneau de suivi ---------- */

/**
 * Contenu du suivi nutritionnel, partagé par la page `/nutrition` et par la
 * fenêtre modale du tableau de bord.
 *
 * `variant` : "page" (en-tête de page) ou "modal" (en-tête compact + fermeture).
 */
const NutritionPanel = ({
  variant = "page",
  onClose,
  onDayChange,
  initialDate,
}) => {
  const [date, setDate] = useState(initialDate || todayIso());
  const [day, setDay] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeMeal, setActiveMeal] = useState(null);
  const [form, setForm] = useState({ name: "", calories: "", protein: "", carbs: "", fat: "" });
  const [saving, setSaving] = useState(false);

  const nameInputRef = useRef(null);

  const loadDay = useCallback(async (target) => {
    setLoading(true);
    setError("");
    setDay(null);

    try {
      const response = await api.get("nutrition/day/", { params: { date: target } });
      setDay(response.data);
      onDayChange?.(response.data);
    } catch (requestError) {
      console.error("NUTRITION DAY ERROR:", requestError.response?.data || requestError.message);

      setError(
        requestError.response?.status === 401
          ? "Votre session a expiré. Reconnectez-vous pour continuer."
          : "Impossible de charger le suivi nutritionnel."
      );
    } finally {
      setLoading(false);
    }
  }, [onDayChange]);

  useEffect(() => {
    loadDay(date);
  }, [date, loadDay]);

  useEffect(() => {
    if (activeMeal) nameInputRef.current?.focus();
  }, [activeMeal]);

  const targets = day?.targets || {};
  const consumed = day?.consumed || {};
  const remaining = day?.remaining || {};
  const macros = day?.macros || {};
  const meals = day?.meals || [];
  const series = day?.series || [];

  const maxSeries = useMemo(
    () => Math.max(1, ...series.map((point) => point.calories), targets.calories || 0),
    [series, targets.calories]
  );

  const resetForm = () => {
    setForm({ name: "", calories: "", protein: "", carbs: "", fat: "" });
  };

  const startAdding = (mealType) => {
    setActiveMeal(mealType);
    resetForm();
  };

  const handleAdd = async (event) => {
    event.preventDefault();

    if (!form.name.trim()) return;

    setSaving(true);

    try {
      const response = await api.post("nutrition/meals/", {
        date,
        meal_type: activeMeal,
        name: form.name.trim(),
        calories: Number(form.calories) || 0,
        protein: Number(form.protein) || 0,
        carbs: Number(form.carbs) || 0,
        fat: Number(form.fat) || 0,
      });

      setDay(response.data.day);
      onDayChange?.(response.data.day);
      resetForm();
      setActiveMeal(null);
    } catch (requestError) {
      console.error("NUTRITION ADD ERROR:", requestError.response?.data || requestError.message);
      setError(
        requestError.response?.status === 401
          ? "Votre session a expiré : l'aliment n'a pas été enregistré."
          : "L'aliment n'a pas pu être enregistré."
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (entryId) => {
    setSaving(true);

    try {
      const response = await api.delete(`nutrition/meals/${entryId}/`);
      setDay(response.data.day);
      onDayChange?.(response.data.day);
    } catch (requestError) {
      console.error("NUTRITION DELETE ERROR:", requestError.response?.data || requestError.message);
      setError(
        requestError.response?.status === 401
          ? "Votre session a expiré : la suppression n'a pas été appliquée."
          : "La suppression a échoué."
      );
    } finally {
      setSaving(false);
    }
  };

  const isModal = variant === "modal";

  return (
    <>
      {isModal ? (
        <header className="nutrition-window-head">
          <div>
            <p className="nutrition-kicker">Suivi quotidien</p>
            <h2 id="nutrition-window-title">Suivi nutritionnel</h2>
          </div>

          <div className="nutrition-head-actions">
            <DateNav date={date} onChange={setDate} />

            <button
              type="button"
              className="nutrition-close"
              onClick={onClose}
              aria-label="Fermer le suivi nutritionnel"
            >
              ×
            </button>
          </div>
        </header>
      ) : (
        <header className="nutrition-page-head">
          <div>
            <p className="nutrition-kicker">Suivi quotidien</p>
            <h1 className="nutrition-page-title">
              Suivi <span>nutritionnel</span>
            </h1>
            <p className="nutrition-page-sub">
              Vos apports du jour comparés à l'objectif de votre profil, avec le
              détail de chaque repas et le reste à consommer.
            </p>
          </div>

          <DateNav date={date} onChange={setDate} />
        </header>
      )}

      <div className={isModal ? "nutrition-window-body" : "nutrition-page-body"}>
        {loading && !day && (
          <div className="nutrition-loading">
            <span className="loading-spinner" />
            <p>Chargement de votre journée…</p>
          </div>
        )}

        {error && (
          <p className="nutrition-error" role="alert">
            {error}
          </p>
        )}

        {day && (
          <>
            {/* OBJECTIF + ANNEAU */}
            <section className="nutrition-hero">
              <CalorieRing
                consumed={consumed.calories || 0}
                target={targets.calories}
                remaining={remaining.calories || 0}
              />

              <div className="nutrition-hero-copy">
                <span className={`nutrition-goal-chip is-${day.goal}`}>
                  {day.goal_label}
                </span>

                <h3>
                  {targets.calories
                    ? `Objectif de ${formatNumber(targets.calories)} kcal par jour`
                    : "Objectifs non calculés"}
                </h3>

                <p>{day.goal_summary || day.insight}</p>

                <dl className="nutrition-profile-grid">
                  <div>
                    <dt>Métabolisme de base</dt>
                    <dd>{day.profile.bmr ? `${formatNumber(day.profile.bmr)} kcal` : "—"}</dd>
                  </div>
                  <div>
                    <dt>Dépense estimée</dt>
                    <dd>{day.profile.tdee ? `${formatNumber(day.profile.tdee)} kcal` : "—"}</dd>
                  </div>
                  <div>
                    <dt>IMC</dt>
                    <dd>{day.profile.bmi ?? "—"}</dd>
                  </div>
                  <div>
                    <dt>Aliments saisis</dt>
                    <dd>{day.entry_count}</dd>
                  </div>
                </dl>
              </div>
            </section>

            {/* RESTES PAR MACRO */}
            <section className="nutrition-macros" aria-label="Macronutriments">
              {MACRO_META.map((macro) => {
                const state = macros[macro.key] || {};
                const percent = state.percent ?? 0;

                return (
                  <article className={`nutrition-macro is-${macro.color}`} key={macro.key}>
                    <header>
                      <span>{macro.label}</span>
                      <strong className={(state.remaining ?? 0) < 0 ? "is-over" : ""}>
                        {!state.target ? (
                          "—"
                        ) : (state.remaining ?? 0) < 0 ? (
                          <>
                            +{formatNumber(Math.abs(state.remaining), 0)}
                            <em> g au-dessus</em>
                          </>
                        ) : (
                          <>
                            {formatNumber(state.remaining, 0)}
                            <em> g restants</em>
                          </>
                        )}
                      </strong>
                    </header>

                    <div className="nutrition-track">
                      <div
                        className={`nutrition-fill is-${state.status || "unknown"}`}
                        style={{ width: `${Math.min(percent, 100)}%` }}
                      />
                    </div>

                    <p>
                      {formatNumber(state.consumed ?? 0)} /{" "}
                      {state.target ? `${formatNumber(state.target)} g` : "objectif inconnu"}
                      {state.percent !== null && <span>{percent} %</span>}
                    </p>
                  </article>
                );
              })}
            </section>

            {/* REPAS DU JOUR */}
            <section className="nutrition-meals" aria-label="Repas de la journée">
              {meals.map((meal) => {
                const percent = meal.target_calories
                  ? Math.min(100, Math.round((meal.calories / meal.target_calories) * 100))
                  : 0;

                return (
                  <article className="nutrition-meal" key={meal.type}>
                    <header className="nutrition-meal-head">
                      <span className="nutrition-meal-icon" aria-hidden="true">
                        {MEAL_ICONS[meal.type]}
                      </span>

                      <div className="nutrition-meal-title">
                        <strong>{meal.label}</strong>
                        <small>
                          {formatNumber(meal.calories)} kcal
                          {meal.target_calories
                            ? ` · repère ${formatNumber(meal.target_calories)} kcal`
                            : ""}
                        </small>
                      </div>

                      <button
                        type="button"
                        className="nutrition-add-button"
                        onClick={() =>
                          activeMeal === meal.type ? setActiveMeal(null) : startAdding(meal.type)
                        }
                        aria-label={`Ajouter un aliment — ${meal.label}`}
                        aria-expanded={activeMeal === meal.type}
                      >
                        {activeMeal === meal.type ? "×" : "＋"}
                      </button>
                    </header>

                    <div className="nutrition-meal-track">
                      <div className="nutrition-meal-fill" style={{ width: `${percent}%` }} />
                    </div>

                    {meal.entries.length > 0 && (
                      <ul className="nutrition-entry-list">
                        {meal.entries.map((entry) => (
                          <li className="nutrition-entry" key={entry.id}>
                            <div className="nutrition-entry-copy">
                              <strong>{entry.name}</strong>
                              <small>
                                {entry.portion ? `${entry.portion} · ` : ""}
                                {formatNumber(entry.calories)} kcal · P{" "}
                                {formatNumber(entry.protein)} g · G{" "}
                                {formatNumber(entry.carbs)} g · L{" "}
                                {formatNumber(entry.fat)} g
                              </small>
                            </div>

                            <button
                              type="button"
                              className="nutrition-entry-remove"
                              onClick={() => handleDelete(entry.id)}
                              disabled={saving}
                              aria-label={`Supprimer ${entry.name}`}
                            >
                              ×
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}

                    {activeMeal === meal.type && (
                      <form className="nutrition-form" onSubmit={handleAdd}>
                        <input
                          ref={nameInputRef}
                          type="text"
                          placeholder={MEAL_PLACEHOLDERS[meal.type]}
                          aria-label={`Nom de l'aliment ajouté — ${meal.label}`}
                          value={form.name}
                          onChange={(event) => setForm({ ...form, name: event.target.value })}
                          required
                        />

                        <div className="nutrition-form-row">
                          <label>
                            <span>kcal</span>
                            <input
                              type="number"
                              min="0"
                              step="1"
                              aria-label="Calories de l'aliment"
                              value={form.calories}
                              onChange={(event) => setForm({ ...form, calories: event.target.value })}
                              placeholder="0"
                            />
                          </label>
                          <label>
                            <span>Protéines</span>
                            <input
                              type="number"
                              min="0"
                              step="0.1"
                              aria-label="Protéines en grammes"
                              value={form.protein}
                              onChange={(event) => setForm({ ...form, protein: event.target.value })}
                              placeholder="g"
                            />
                          </label>
                          <label>
                            <span>Glucides</span>
                            <input
                              type="number"
                              min="0"
                              step="0.1"
                              aria-label="Glucides en grammes"
                              value={form.carbs}
                              onChange={(event) => setForm({ ...form, carbs: event.target.value })}
                              placeholder="g"
                            />
                          </label>
                          <label>
                            <span>Lipides</span>
                            <input
                              type="number"
                              min="0"
                              step="0.1"
                              aria-label="Lipides en grammes"
                              value={form.fat}
                              onChange={(event) => setForm({ ...form, fat: event.target.value })}
                              placeholder="g"
                            />
                          </label>
                        </div>

                        <button
                          type="submit"
                          className="nutrition-form-submit"
                          disabled={saving || !form.name.trim()}
                        >
                          {saving ? "Enregistrement…" : "Ajouter au repas"}
                        </button>
                      </form>
                    )}

                    {meal.entries.length === 0 && activeMeal !== meal.type && (
                      <p className="nutrition-meal-empty">Aucun aliment enregistré.</p>
                    )}
                  </article>
                );
              })}
            </section>

            {/* CONSEIL + TENDANCE */}
            <section className="nutrition-footer-grid">
              <article className="nutrition-insight">
                <p className="nutrition-kicker">Conseil personnalisé</p>
                <p>{day.insight}</p>
                {!day.profile.has_morphology && (
                  <Link className="nutrition-insight-link" to="/profile" onClick={onClose}>
                    Compléter mon profil alimentaire →
                  </Link>
                )}
              </article>

              <article className="nutrition-trend">
                <p className="nutrition-kicker">7 derniers jours</p>

                <div className="nutrition-bars">
                  {series.map((point) => {
                    const height = Math.max(6, (point.calories / maxSeries) * 100);

                    return (
                      <div className="nutrition-bar" key={point.date}>
                        <span
                          className={`nutrition-bar-fill${
                            point.date === day.date ? " is-current" : ""
                          }${point.logged ? "" : " is-empty"}`}
                          style={{ height: `${height}%` }}
                          title={`${formatNumber(point.calories)} kcal`}
                        />
                        <small>
                          {new Date(`${point.date}T12:00:00`).toLocaleDateString("fr-FR", {
                            weekday: "narrow",
                          })}
                        </small>
                      </div>
                    );
                  })}
                </div>

                {targets.calories && (
                  <p className="nutrition-trend-note">
                    Objectif quotidien : {formatNumber(targets.calories)} kcal
                  </p>
                )}
              </article>
            </section>
          </>
        )}
      </div>
    </>
  );
};

export default NutritionPanel;
