import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";

import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import NutritionWindow from "../components/NutritionWindow";
import api from "../services/api";
import { IconArrowRight, IconLeaf } from "../components/Icons";
import "./Dashboard.css";

const weeklyConsumption = [
  { day: "Lun", value: 62 },
  { day: "Mar", value: 78 },
  { day: "Mer", value: 48 },
  { day: "Jeu", value: 88 },
  { day: "Ven", value: 66 },
  { day: "Sam", value: 95 },
  { day: "Dim", value: 55 },
];

// Données de démonstration : elles seront remplacées par les données de l'API.
const stats = [
  { value: "18", label: "Ingrédients suivis", note: "+2 cette semaine" },
  { value: "3", label: "À consommer vite", note: "Sous 3 jours", alert: true },
  { value: "3", label: "Recettes prêtes", note: "Avec votre inventaire" },
  { value: "24,50 €", label: "Économies", note: "Ce mois-ci" },
];

const nutrition = [
  { label: "Énergie", current: 1450, target: 2000, unit: "kcal" },
  { label: "Protéines", current: 72, target: 100, unit: "g" },
  { label: "Glucides", current: 165, target: 250, unit: "g" },
  { label: "Lipides", current: 48, target: 70, unit: "g" },
];

/** Lignes du panneau « Nutrition aujourd'hui » à partir de l'API. */
function buildNutritionRows(day) {
  if (!day) return null;

  const { consumed, targets } = day;

  return [
    { label: "Énergie", current: consumed.calories, target: targets.calories, unit: "kcal" },
    { label: "Protéines", current: consumed.protein, target: targets.protein, unit: "g" },
    { label: "Glucides", current: consumed.carbs, target: targets.carbs, unit: "g" },
    { label: "Lipides", current: consumed.fat, target: targets.fat, unit: "g" },
  ];
}

const expiring = [
  {
    image: "/images/thumb-milk.jpg",
    name: "Lait",
    quantity: "1 L",
    when: "Aujourd'hui",
    level: "urgent",
  },
  {
    image: "/images/thumb-lettuce.jpg",
    name: "Salade",
    quantity: "1 pièce",
    when: "Demain",
    level: "soon",
  },
  {
    image: "/images/thumb-tomatoes.jpg",
    name: "Tomates",
    quantity: "500 g",
    when: "Dans 2 jours",
    level: "soon",
  },
  {
    image: "/images/thumb-milk.jpg",
    name: "Yaourt nature",
    quantity: "2 pots",
    when: "Dans 3 jours",
    level: "soon",
  },
];

/* ---------- Courbe d'activité ---------- */

const CHART = { width: 640, height: 190, floor: 14 };

function buildCurve(values) {
  const step = CHART.width / (values.length - 1);
  const usable = CHART.height - CHART.floor;

  const points = values.map((value, index) => ({
    x: index * step,
    y: CHART.height - (value / 100) * usable,
  }));

  let line = `M ${points[0].x} ${points[0].y}`;

  for (let i = 1; i < points.length; i += 1) {
    const previous = points[i - 1];
    const current = points[i];
    const middle = (previous.x + current.x) / 2;

    line += ` C ${middle} ${previous.y} ${middle} ${current.y} ${current.x} ${current.y}`;
  }

  const area = `${line} L ${points[points.length - 1].x} ${CHART.height} L 0 ${CHART.height} Z`;

  return { points, line, area };
}

const curve = buildCurve(weeklyConsumption.map((item) => item.value));

const Dashboard = () => {
  const [nutritionDay, setNutritionDay] = useState(null);
  const [trackerOpen, setTrackerOpen] = useState(false);

  const loadNutrition = useCallback(async () => {
    try {
      const response = await api.get("nutrition/day/");
      setNutritionDay(response.data);
    } catch (error) {
      console.error(
        "DASHBOARD NUTRITION ERROR:",
        error.response?.data || error.message
      );
    }
  }, []);

  useEffect(() => {
    loadNutrition();
  }, [loadNutrition]);

  const nutritionRows = buildNutritionRows(nutritionDay) || nutrition;

  return (
    <div className="refrigerator-layout">
      <Sidebar />

      <div className="main-wrapper">
        <Navbar />

        <main className="main-content dashboard-page">
          {/* OUVERTURE */}
          <section className="dash-hero">
            <div className="dash-hero-copy">
              <p className="dash-eyebrow dash-eyebrow--light">
                Cuisine · aujourd'hui
              </p>
              <h1>
                Tout votre frigo,
                <br />
                <span>en un regard.</span>
              </h1>
              <p className="dash-hero-sub">
                18 ingrédients suivis, 3 à consommer rapidement et des recettes
                prêtes à cuisiner avec ce que vous avez déjà.
              </p>

              <div className="dash-hero-actions">
                <Link className="dash-btn dash-btn--primary" to="/ingredients">
                  Scanner mes ingrédients
                  <IconArrowRight size={16} />
                </Link>
                <Link className="dash-text-link" to="/recipes">
                  Voir les recettes
                  <IconArrowRight size={15} />
                </Link>
              </div>
            </div>

            <div className="dash-score">
              <p className="dash-score-value">
                86<span>%</span>
              </p>
              <p className="dash-score-label">Objectif anti-gaspi</p>
              <p className="dash-score-note">2,4 kg évités ce mois-ci</p>
              <div className="dash-score-track">
                <div className="dash-score-fill" />
              </div>
            </div>
          </section>

          {/* BANDE DE STATISTIQUES */}
          <section className="dash-strip" aria-label="Résumé de votre cuisine">
            {stats.map((stat) => (
              <article
                className={`dash-strip-item${stat.alert ? " is-alert" : ""}`}
                key={stat.label}
              >
                <p className="dash-strip-value">{stat.value}</p>
                <p className="dash-strip-label">{stat.label}</p>
                <p className="dash-strip-note">{stat.note}</p>
              </article>
            ))}
          </section>

          {/* ACTIVITÉ + IMPACT */}
          <section className="dash-grid dash-grid--wide">
            <article className="dash-panel">
              <header className="dash-panel-head">
                <div>
                  <p className="dash-eyebrow">Votre activité</p>
                  <h2 className="dash-panel-title">Consommation sur 7 jours</h2>
                </div>
                <p className="dash-panel-meta">
                  Moyenne <strong>70</strong> · pic <strong>95</strong>
                </p>
              </header>

              <svg
                className="dash-curve"
                viewBox={`0 0 ${CHART.width} ${CHART.height}`}
                role="img"
                aria-label="Consommation illustrée sur les sept derniers jours"
              >
                <defs>
                  <linearGradient id="dashCurveFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2e7d52" stopOpacity="0.26" />
                    <stop offset="100%" stopColor="#2e7d52" stopOpacity="0" />
                  </linearGradient>
                </defs>

                {[0.25, 0.5, 0.75].map((ratio) => (
                  <line
                    key={ratio}
                    x1="0"
                    x2={CHART.width}
                    y1={CHART.height * ratio}
                    y2={CHART.height * ratio}
                    className="dash-curve-grid"
                  />
                ))}

                <path d={curve.area} fill="url(#dashCurveFill)" />
                <path d={curve.line} className="dash-curve-line" />

                {curve.points.map((point, index) => (
                  <circle
                    key={point.x}
                    cx={point.x}
                    cy={point.y}
                    r={index === curve.points.length - 1 ? 5 : 3.5}
                    className={
                      index === curve.points.length - 1
                        ? "dash-curve-dot is-last"
                        : "dash-curve-dot"
                    }
                  />
                ))}
              </svg>

              <div className="dash-curve-axis">
                {weeklyConsumption.map((item) => (
                  <span key={item.day}>{item.day}</span>
                ))}
              </div>
            </article>

            <article className="dash-impact">
              <p className="dash-eyebrow dash-eyebrow--light">Votre impact</p>
              <h2>Chaque ingrédient compte.</h2>
              <p className="dash-impact-text">
                Moins de gaspillage, plus d'économies : gardez votre
                réfrigérateur sous contrôle et cuisinez ce que vous avez déjà.
              </p>

              <dl className="dash-impact-metrics">
                <div>
                  <dt>Déchets évités*</dt>
                  <dd>2,4 kg</dd>
                </div>
                <div>
                  <dt>Économies*</dt>
                  <dd>24,50 €</dd>
                </div>
              </dl>

              <Link className="dash-btn dash-btn--lime" to="/shopping-list">
                Voir ma liste de courses
                <IconArrowRight size={16} />
              </Link>
            </article>
          </section>

          {/* PÉREMPTIONS + NUTRITION */}
          <section className="dash-grid">
            <article className="dash-panel">
              <header className="dash-panel-head">
                <div>
                  <p className="dash-eyebrow">À surveiller</p>
                  <h2 className="dash-panel-title">Dates de péremption</h2>
                </div>
                <Link className="dash-panel-link" to="/ingredients">
                  Tout voir
                </Link>
              </header>

              <ul className="dash-expiry">
                {expiring.map((item) => (
                  <li className="dash-expiry-item" key={item.name}>
                    <img
                      className="dash-expiry-img"
                      src={item.image}
                      alt=""
                      loading="lazy"
                    />
                    <span className="dash-expiry-copy">
                      <strong>{item.name}</strong>
                      <small>{item.quantity}</small>
                    </span>
                    <span className={`dash-expiry-when is-${item.level}`}>
                      <span className="dash-dot" />
                      {item.when}
                    </span>
                  </li>
                ))}
              </ul>
            </article>

            <article className="dash-panel">
              <header className="dash-panel-head">
                <div>
                  <p className="dash-eyebrow">Suivi quotidien</p>
                  <h2 className="dash-panel-title">Nutrition aujourd'hui</h2>
                </div>
                <IconLeaf size={18} className="dash-panel-icon" />
              </header>

              {nutritionDay && (
                <div className="dash-nutrition-summary">
                  <span className={`dash-goal-chip is-${nutritionDay.goal}`}>
                    {nutritionDay.goal_label}
                  </span>

                  <p>
                    <strong>
                      {Math.abs(nutritionDay.remaining.calories ?? 0).toLocaleString(
                        "fr-FR"
                      )}
                    </strong>{" "}
                    {(nutritionDay.remaining.calories ?? 0) < 0
                      ? "kcal au-dessus de votre objectif"
                      : "kcal restantes aujourd'hui"}
                  </p>
                </div>
              )}

              <div className="dash-nutrition">
                {nutritionRows.map((item) => {
                  const percent = item.target
                    ? Math.min(100, Math.round((item.current / item.target) * 100))
                    : 0;

                  return (
                    <div className="dash-nutrition-row" key={item.label}>
                      <div className="dash-nutrition-top">
                        <span>{item.label}</span>
                        <strong>
                          {Math.round(item.current).toLocaleString("fr-FR")}
                          <em>
                            {" "}
                            / {item.target ? item.target : "—"} {item.unit}
                          </em>
                        </strong>
                      </div>
                      <div className="dash-track">
                        <div
                          className="dash-fill"
                          style={{ width: `${percent}%` }}
                        />
                      </div>
                      <span className="dash-nutrition-percent">
                        {item.target ? `${percent}%` : "—"}
                      </span>
                    </div>
                  );
                })}
              </div>

              <button
                type="button"
                className="dash-nutrition-open"
                onClick={() => setTrackerOpen(true)}
              >
                Ouvrir le suivi nutritionnel
                <IconArrowRight size={16} />
              </button>

              <p className="dash-note">
                {nutritionDay?.profile?.tdee
                  ? `Objectifs calculés à partir de votre profil : ${Math.round(
                      nutritionDay.profile.tdee
                    ).toLocaleString("fr-FR")} kcal de dépense estimée.`
                  : "Complétez votre profil alimentaire pour obtenir des objectifs personnalisés."}
              </p>
            </article>
          </section>

          <p className="dash-footer">
            * Les objectifs nutritionnels sont estimés à partir de votre profil
            (équation de Mifflin-St Jeor) et de votre niveau d'activité.
          </p>
        </main>
      </div>

      <NutritionWindow
        open={trackerOpen}
        onClose={() => setTrackerOpen(false)}
        onDayChange={setNutritionDay}
      />
    </div>
  );
};

export default Dashboard;
