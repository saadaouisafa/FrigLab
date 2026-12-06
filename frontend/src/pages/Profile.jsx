
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import api from "../services/api";
import "./Profile.css";

const DIET_OPTIONS = [
  { value: "omnivore", label: "Omnivore" },
  { value: "vegetarian", label: "Végétarien" },
  { value: "vegan", label: "Végan" },
  { value: "pescatarian", label: "Pescétarien" },
  { value: "halal", label: "Halal" },
  { value: "gluten_free", label: "Sans gluten" },
  { value: "lactose_free", label: "Sans lactose" },
];

const SEX_OPTIONS = [
  { value: "male", label: "Homme" },
  { value: "female", label: "Femme" },
];

const ACTIVITY_OPTIONS = [
  { value: "sedentary", label: "Sédentaire (peu ou pas de sport)" },
  { value: "light", label: "Légère (1-2 séances / semaine)" },
  { value: "moderate", label: "Modérée (3-4 séances / semaine)" },
  { value: "active", label: "Intense (5-6 séances / semaine)" },
  { value: "very_active", label: "Très intense (sport quotidien)" },
];

const GOAL_OPTIONS = [
  { value: "lose", label: "Perdre du poids" },
  { value: "maintain", label: "Maintenir mon poids" },
  { value: "gain", label: "Prendre du poids" },
];

const EMPTY_FOOD_PROFILE = {
  diet: "omnivore",
  allergies: [],
  restrictions: [],
  disliked_ingredients: [],
  max_prep_time: "",
  default_servings: 2,
  age: "",
  sex: "male",
  weight_kg: "",
  height_cm: "",
  activity_level: "moderate",
  goal: "maintain",
  bmr: null,
  tdee: null,
  daily_calorie_target: null,
  daily_protein_target: null,
  daily_carbs_target: null,
  daily_fat_target: null,
};

// Champ libre transformé en liste (allergies, restrictions, aliments exclus).
function TagInput({ id, label, values, onChange, placeholder, hint }) {
  const [draft, setDraft] = useState("");

  const addTag = () => {
    const value = draft.trim();

    if (!value) return;

    const alreadyExists = values.some(
      (item) => item.toLowerCase() === value.toLowerCase()
    );

    if (!alreadyExists) {
      onChange([...values, value]);
    }

    setDraft("");
  };

  return (
    <div className="profile-field tag-field">
      <label htmlFor={id}>{label}</label>

      <div className="tag-input-wrapper">
        <input
          id={id}
          type="text"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === ",") {
              event.preventDefault();
              addTag();
            }
          }}
          placeholder={placeholder}
        />

        <button type="button" onClick={addTag}>
          Ajouter
        </button>
      </div>

      {values.length > 0 && (
        <div className="tag-list">
          {values.map((value) => (
            <span className="tag-chip" key={value}>
              {value}

              <button
                type="button"
                onClick={() =>
                  onChange(values.filter((item) => item !== value))
                }
                aria-label={`Retirer ${value}`}
              >
                ×
              </button>
            </span>
          ))}
        </div>
      )}

      {hint && <small className="field-hint">{hint}</small>}
    </div>
  );
}

function Profile() {
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState("personal");

  const [profile, setProfile] = useState({
    username: "",
    first_name: "",
    last_name: "",
    email: "",
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const [passwordMessage, setPasswordMessage] = useState("");
  const [passwordError, setPasswordError] = useState("");

  const [passwords, setPasswords] = useState({
    current_password: "",
    new_password: "",
    confirm_new_password: "",
  });

  const [showPasswords, setShowPasswords] = useState({
    current_password: false,
    new_password: false,
    confirm_new_password: false,
    delete_password: false,
  });

  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteError, setDeleteError] = useState("");

  // Profil alimentaire (US-06)
  const [foodProfile, setFoodProfile] = useState(EMPTY_FOOD_PROFILE);
  const [foodLoading, setFoodLoading] = useState(true);
  const [savingFood, setSavingFood] = useState(false);
  const [foodMessage, setFoodMessage] = useState("");
  const [foodError, setFoodError] = useState("");

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const response = await api.get("accounts/profile/");
        setProfile(response.data);
      } catch (err) {
        console.error("Profile loading error:", err);
        setError("Impossible de charger votre profil.");
      } finally {
        setLoading(false);
      }
    };

    fetchProfile();
  }, []);

  // Chargement du profil alimentaire
  useEffect(() => {
    const fetchFoodProfile = async () => {
      try {
        const response = await api.get("accounts/food-profile/");
        const data = response.data || {};

        setFoodProfile({
          ...EMPTY_FOOD_PROFILE,
          ...data,
          allergies: data.allergies || [],
          restrictions: data.restrictions || [],
          disliked_ingredients: data.disliked_ingredients || [],
          max_prep_time: data.max_prep_time ?? "",
          age: data.age ?? "",
          weight_kg: data.weight_kg ?? "",
          height_cm: data.height_cm ?? "",
        });
      } catch (err) {
        console.error("Food profile loading error:", err);
        setFoodError("Impossible de charger votre profil alimentaire.");
      } finally {
        setFoodLoading(false);
      }
    };

    fetchFoodProfile();
  }, []);

  const handleFoodChange = (event) => {
    const { name, value } = event.target;

    setFoodProfile((prev) => ({ ...prev, [name]: value }));
  };

  const handleFoodListChange = (field, values) => {
    setFoodProfile((prev) => ({ ...prev, [field]: values }));
  };

  const handleFoodSubmit = async (event) => {
    event.preventDefault();

    setSavingFood(true);
    setFoodMessage("");
    setFoodError("");

    const asNumberOrNull = (value) =>
      value === "" || value === null ? null : Number(value);

    try {
      const response = await api.patch("accounts/food-profile/", {
        diet: foodProfile.diet,
        allergies: foodProfile.allergies,
        restrictions: foodProfile.restrictions,
        disliked_ingredients: foodProfile.disliked_ingredients,
        max_prep_time: asNumberOrNull(foodProfile.max_prep_time),
        default_servings: Number(foodProfile.default_servings) || 2,
        age: asNumberOrNull(foodProfile.age),
        sex: foodProfile.sex,
        weight_kg: asNumberOrNull(foodProfile.weight_kg),
        height_cm: asNumberOrNull(foodProfile.height_cm),
        activity_level: foodProfile.activity_level,
        goal: foodProfile.goal,
      });

      setFoodProfile((prev) => ({
        ...prev,
        ...response.data,
        max_prep_time: response.data.max_prep_time ?? "",
        age: response.data.age ?? "",
        weight_kg: response.data.weight_kg ?? "",
        height_cm: response.data.height_cm ?? "",
      }));

      setFoodMessage(
        "Votre profil alimentaire a été enregistré. Les suggestions de recettes sont désormais filtrées selon vos préférences."
      );
    } catch (err) {
      console.error("Food profile update error:", err);
      setFoodError(
        getErrorMessage(
          err,
          "Impossible d'enregistrer votre profil alimentaire."
        )
      );
    } finally {
      setSavingFood(false);
    }
  };

  const getErrorMessage = (err, fallback) => {
    const data = err.response?.data;

    if (data) {
      return Object.values(data)
        .flat()
        .join(" ");
    }

    return fallback;
  };

  const handleProfileChange = (e) => {
    const { name, value } = e.target;

    setProfile((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handleProfileSubmit = async (e) => {
    e.preventDefault();

    setSaving(true);
    setMessage("");
    setError("");

    try {
      const response = await api.patch("accounts/profile/", {
        username: profile.username,
        email: profile.email,
        first_name: profile.first_name,
        last_name: profile.last_name,
      });

      setProfile(response.data);
      setMessage("Votre profil a été mis à jour.");

      const storedUser = localStorage.getItem("user");

      if (storedUser) {
        try {
          localStorage.setItem(
            "user",
            JSON.stringify({
              ...JSON.parse(storedUser),
              ...response.data,
            })
          );
        } catch {
          localStorage.setItem(
            "user",
            JSON.stringify(response.data)
          );
        }
      }
    } catch (err) {
      console.error("Profile update error:", err);
      setError(
        getErrorMessage(
          err,
          "Une erreur est survenue lors de la mise à jour de votre profil."
        )
      );
    } finally {
      setSaving(false);
    }
  };

  const handlePasswordChange = (e) => {
    const { name, value } = e.target;

    setPasswords((prev) => ({
      ...prev,
      [name]: value,
    }));
  };

  const handlePasswordSubmit = async (e) => {
    e.preventDefault();

    setChangingPassword(true);
    setPasswordMessage("");
    setPasswordError("");

    if (passwords.new_password !== passwords.confirm_new_password) {
      setPasswordError("The new passwords do not match.");
      setChangingPassword(false);
      return;
    }

    try {
      const response = await api.post(
        "accounts/change-password/",
        passwords
      );

      setPasswordMessage(
        response.data.message || "Password changed successfully."
      );

      setPasswords({
        current_password: "",
        new_password: "",
        confirm_new_password: "",
      });
    } catch (err) {
      console.error("Password change error:", err);
      setPasswordError(
        getErrorMessage(
          err,
          "Une erreur est survenue lors du changement de mot de passe."
        )
      );
    } finally {
      setChangingPassword(false);
    }
  };

  const handleDeleteAccount = async (e) => {
    e.preventDefault();

    setDeleting(true);
    setDeleteError("");

    try {
      await api.post("accounts/delete-account/", {
        password: deletePassword,
      });

      localStorage.removeItem("access");
      localStorage.removeItem("refresh");
      localStorage.removeItem("user");
      localStorage.removeItem("isAuthenticated");

      navigate("/login", { replace: true });
      window.location.reload();
    } catch (err) {
      console.error("Account deletion error:", err);
      setDeleteError(
        getErrorMessage(
          err,
          "Impossible de supprimer votre compte."
        )
      );
    } finally {
      setDeleting(false);
    }
  };

  const togglePasswordVisibility = (field) => {
    setShowPasswords((prev) => ({
      ...prev,
      [field]: !prev[field],
    }));
  };

  const getInitials = () => {
    const first = profile.first_name?.charAt(0) || "";
    const last = profile.last_name?.charAt(0) || "";

    return (first + last).toUpperCase() || "U";
  };

  if (loading) {
    return <div className="profile-loading">Loading profile...</div>;
  }

  return (
    <div className="refrigerator-layout profile-page">
      <Sidebar />

      <div className="main-wrapper">
        <Navbar />

        <main className="main-content profile-content">
          <div className="profile-heading">
            <div>
              <h1>Paramètres du compte</h1>
              <p>Gérez vos informations personnelles et la sécurité de votre compte.</p>
            </div>
          </div>

          {error && (
            <div className="profile-error">{error}</div>
          )}

          <div className="profile-card">
            <div className="profile-cover"></div>

            <div className="profile-avatar-section">
              <div className="profile-avatar-large">{getInitials()}</div>

              <div className="profile-user-info">
                <h2>
                  {profile.first_name || profile.last_name
                    ? `${profile.first_name} ${profile.last_name}`.trim()
                    : profile.username}
                </h2>
                <p>@{profile.username}</p>
              </div>
            </div>

            <div className="profile-tabs">
              <button
                type="button"
                className={activeTab === "personal" ? "active" : ""}
                onClick={() => {
                  setActiveTab("personal");
                  setMessage("");
                  setError("");
                }}
              >
                <span>👤</span> Informations personnelles
              </button>

              <button
                type="button"
                className={activeTab === "food" ? "active" : ""}
                onClick={() => {
                  setActiveTab("food");
                  setFoodMessage("");
                  setFoodError("");
                }}
              >
                <span>🥗</span> Profil alimentaire
              </button>

              <button
                type="button"
                className={activeTab === "security" ? "active" : ""}
                onClick={() => {
                  setActiveTab("security");
                  setPasswordMessage("");
                  setPasswordError("");
                }}
              >
                <span>🔒</span> Mot de passe
              </button>
            </div>

            {activeTab === "personal" && (
              <form
                className="profile-form"
                onSubmit={handleProfileSubmit}
              >
                <div className="profile-section-title">
                  <h3>Informations personnelles</h3>
                  <p>Mettez à jour les informations de votre compte.</p>
                </div>

                {message && (
                  <div className="profile-success">{message}</div>
                )}

                {error && (
                  <div className="profile-error">{error}</div>
                )}

                <div className="profile-form-grid">
                  <div className="profile-field">
                    <label>Username</label>
                    <input
                      type="text"
                      name="username"
                      value={profile.username}
                      onChange={handleProfileChange}
                      placeholder="Votre identifiant"
                      required
                    />
                  </div>

                  <div className="profile-field">
                    <label>Email Address</label>
                    <input
                      type="email"
                      name="email"
                      value={profile.email}
                      onChange={handleProfileChange}
                      placeholder="Votre adresse e-mail"
                      required
                    />
                  </div>

                  <div className="profile-field">
                    <label>First Name</label>
                    <input
                      type="text"
                      name="first_name"
                      value={profile.first_name}
                      onChange={handleProfileChange}
                      placeholder="Votre prénom"
                    />
                  </div>

                  <div className="profile-field">
                    <label>Last Name</label>
                    <input
                      type="text"
                      name="last_name"
                      value={profile.last_name}
                      onChange={handleProfileChange}
                      placeholder="Votre nom"
                    />
                  </div>
                </div>

                <div className="profile-form-actions">
                  <button type="submit" disabled={saving}>
                    {saving ? "Enregistrement..." : "Enregistrer"}
                  </button>
                </div>
              </form>
            )}

            {activeTab === "food" && (
              <form className="profile-form" onSubmit={handleFoodSubmit}>
                <div className="profile-section-title">
                  <h3>Préférences et restrictions alimentaires</h3>
                  <p>
                    Ces informations filtrent et classent les recettes
                    proposées par Frig'Lab.
                  </p>
                </div>

                {foodMessage && (
                  <div className="profile-success">{foodMessage}</div>
                )}

                {foodError && (
                  <div className="profile-error">{foodError}</div>
                )}

                {foodLoading ? (
                  <div className="profile-loading-inline">
                    Chargement de votre profil alimentaire...
                  </div>
                ) : (
                  <>
                    <div className="profile-form-grid">
                      <div className="profile-field">
                        <label htmlFor="food-diet">
                          Régime alimentaire
                        </label>
                        <select
                          id="food-diet"
                          name="diet"
                          value={foodProfile.diet}
                          onChange={handleFoodChange}
                        >
                          {DIET_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-prep-time">
                          Temps de préparation maximum (minutes)
                        </label>
                        <input
                          id="food-prep-time"
                          type="number"
                          min="5"
                          max="300"
                          name="max_prep_time"
                          value={foodProfile.max_prep_time}
                          onChange={handleFoodChange}
                          placeholder="Ex. 30"
                        />
                        <small className="field-hint">
                          Laisser vide pour ne pas limiter le temps.
                        </small>
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-servings">
                          Portions par défaut
                        </label>
                        <input
                          id="food-servings"
                          type="number"
                          min="1"
                          max="12"
                          name="default_servings"
                          value={foodProfile.default_servings}
                          onChange={handleFoodChange}
                        />
                      </div>
                    </div>

                    <div className="profile-section-subtitle">
                      <h4>Allergies et exclusions</h4>
                      <p>
                        Les recettes contenant un ingrédient allergène ou
                        exclu sont automatiquement écartées des suggestions.
                      </p>
                    </div>

                    <div className="profile-form-grid tags-grid">
                      <TagInput
                        id="food-allergies"
                        label="Allergies"
                        values={foodProfile.allergies}
                        onChange={(values) =>
                          handleFoodListChange("allergies", values)
                        }
                        placeholder="Ex. arachides"
                        hint="Validez avec Entrée ou en cliquant sur Ajouter."
                      />

                      <TagInput
                        id="food-restrictions"
                        label="Restrictions / aliments à exclure"
                        values={foodProfile.restrictions}
                        onChange={(values) =>
                          handleFoodListChange("restrictions", values)
                        }
                        placeholder="Ex. porc"
                        hint="Exclusion stricte : la recette est retirée."
                      />

                      <TagInput
                        id="food-disliked"
                        label="Aliments non appréciés"
                        values={foodProfile.disliked_ingredients}
                        onChange={(values) =>
                          handleFoodListChange(
                            "disliked_ingredients",
                            values
                          )
                        }
                        placeholder="Ex. coriandre"
                        hint="Pénalise le score de compatibilité, sans exclure la recette."
                      />
                    </div>

                    <div className="profile-section-subtitle">
                      <h4>Données morphologiques</h4>
                      <p>
                        Elles permettent d'estimer automatiquement vos
                        besoins caloriques (équation de Mifflin-St Jeor).
                      </p>
                    </div>

                    <div className="profile-form-grid">
                      <div className="profile-field">
                        <label htmlFor="food-age">Âge</label>
                        <input
                          id="food-age"
                          type="number"
                          min="10"
                          max="100"
                          name="age"
                          value={foodProfile.age}
                          onChange={handleFoodChange}
                          placeholder="Ex. 22"
                        />
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-sex">Sexe</label>
                        <select
                          id="food-sex"
                          name="sex"
                          value={foodProfile.sex}
                          onChange={handleFoodChange}
                        >
                          {SEX_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-weight">Poids (kg)</label>
                        <input
                          id="food-weight"
                          type="number"
                          min="30"
                          max="300"
                          step="0.1"
                          name="weight_kg"
                          value={foodProfile.weight_kg}
                          onChange={handleFoodChange}
                          placeholder="Ex. 70"
                        />
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-height">Taille (cm)</label>
                        <input
                          id="food-height"
                          type="number"
                          min="100"
                          max="250"
                          name="height_cm"
                          value={foodProfile.height_cm}
                          onChange={handleFoodChange}
                          placeholder="Ex. 175"
                        />
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-activity">
                          Niveau d'activité
                        </label>
                        <select
                          id="food-activity"
                          name="activity_level"
                          value={foodProfile.activity_level}
                          onChange={handleFoodChange}
                        >
                          {ACTIVITY_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </div>

                      <div className="profile-field">
                        <label htmlFor="food-goal">Objectif</label>
                        <select
                          id="food-goal"
                          name="goal"
                          value={foodProfile.goal}
                          onChange={handleFoodChange}
                        >
                          {GOAL_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                              {option.label}
                            </option>
                          ))}
                        </select>
                      </div>
                    </div>

                    <div className="profile-section-subtitle">
                      <h4>Besoins nutritionnels estimés</h4>
                      <p>
                        Calculés automatiquement et utilisés pour évaluer
                        l'adéquation énergétique des recettes.
                      </p>
                    </div>

                    {foodProfile.daily_calorie_target ? (
                      <div className="nutrition-summary">
                        <div className="nutrition-summary-item">
                          <span>Métabolisme de base</span>
                          <strong>
                            {Math.round(foodProfile.bmr || 0)}
                            <small> kcal/j</small>
                          </strong>
                        </div>

                        <div className="nutrition-summary-item">
                          <span>Dépense totale</span>
                          <strong>
                            {Math.round(foodProfile.tdee || 0)}
                            <small> kcal/j</small>
                          </strong>
                        </div>

                        <div className="nutrition-summary-item highlighted">
                          <span>Apport conseillé</span>
                          <strong>
                            {foodProfile.daily_calorie_target}
                            <small> kcal/j</small>
                          </strong>
                        </div>

                        <div className="nutrition-summary-item">
                          <span>Protéines</span>
                          <strong>
                            {foodProfile.daily_protein_target}
                            <small> g</small>
                          </strong>
                        </div>

                        <div className="nutrition-summary-item">
                          <span>Glucides</span>
                          <strong>
                            {foodProfile.daily_carbs_target}
                            <small> g</small>
                          </strong>
                        </div>

                        <div className="nutrition-summary-item">
                          <span>Lipides</span>
                          <strong>
                            {foodProfile.daily_fat_target}
                            <small> g</small>
                          </strong>
                        </div>
                      </div>
                    ) : (
                      <div className="nutrition-summary-empty">
                        Renseignez votre âge, votre sexe, votre poids et
                        votre taille pour obtenir une estimation.
                      </div>
                    )}

                    <div className="profile-form-actions">
                      <button type="submit" disabled={savingFood}>
                        {savingFood
                          ? "Enregistrement..."
                          : "Enregistrer mes préférences"}
                      </button>
                    </div>
                  </>
                )}
              </form>
            )}

            {activeTab === "security" && (
              <div className="profile-form">
                <div className="profile-section-title">
                  <h3>Changer le mot de passe</h3>
                  <p>
                    Saisissez votre mot de passe actuel puis choisissez-en un nouveau.
                  </p>
                </div>

                {passwordMessage && (
                  <div className="profile-success">
                    {passwordMessage}
                  </div>
                )}

                {passwordError && (
                  <div className="profile-error">
                    {passwordError}
                  </div>
                )}

                <form onSubmit={handlePasswordSubmit}>
                  <div className="profile-password-fields">
                    <div className="profile-field">
                      <label>Mot de passe actuel</label>
                      <div className="password-input-wrapper">
                        <input
                          type={
                            showPasswords.current_password
                              ? "text"
                              : "password"
                          }
                          name="current_password"
                          value={passwords.current_password}
                          onChange={handlePasswordChange}
                          placeholder="Mot de passe actuel"
                          autoComplete="current-password"
                          required
                        />
                        <button
                          type="button"
                          className="password-toggle"
                          onClick={() =>
                            togglePasswordVisibility("current_password")
                          }
                          aria-label="Afficher ou masquer le mot de passe actuel"
                        >
                          {showPasswords.current_password ? "Hide" : "Show"}
                        </button>
                      </div>
                    </div>

                    <div className="profile-field">
                      <label>New Password</label>
                      <div className="password-input-wrapper">
                        <input
                          type={
                            showPasswords.new_password
                              ? "text"
                              : "password"
                          }
                          name="new_password"
                          value={passwords.new_password}
                          onChange={handlePasswordChange}
                          placeholder="Nouveau mot de passe"
                          autoComplete="new-password"
                          required
                        />
                        <button
                          type="button"
                          className="password-toggle"
                          onClick={() =>
                            togglePasswordVisibility("new_password")
                          }
                          aria-label="Afficher ou masquer le nouveau mot de passe"
                        >
                          {showPasswords.new_password ? "Hide" : "Show"}
                        </button>
                      </div>
                    </div>

                    <div className="profile-field">
                      <label>Confirm New Password</label>
                      <div className="password-input-wrapper">
                        <input
                          type={
                            showPasswords.confirm_new_password
                              ? "text"
                              : "password"
                          }
                          name="confirm_new_password"
                          value={passwords.confirm_new_password}
                          onChange={handlePasswordChange}
                          placeholder="Confirmer le mot de passe"
                          autoComplete="new-password"
                          required
                        />
                        <button
                          type="button"
                          className="password-toggle"
                          onClick={() =>
                            togglePasswordVisibility("confirm_new_password")
                          }
                          aria-label="Afficher ou masquer la confirmation"
                        >
                          {showPasswords.confirm_new_password ? "Hide" : "Show"}
                        </button>
                      </div>
                    </div>
                  </div>

                  <div className="profile-form-actions">
                    <button type="submit" disabled={changingPassword}>
                      {changingPassword
                        ? "Updating..."
                        : "Mettre à jour le mot de passe"}
                    </button>
                  </div>
                </form>

                <div className="danger-zone">
                  <div>
                    <h3>Delete Account</h3>
                    <p>
                      Supprimez définitivement votre compte. Cette action est irréversible.
                    </p>
                  </div>

                  <button
                    type="button"
                    className="delete-account-button"
                    onClick={() => {
                      setDeletePassword("");
                      setDeleteError("");
                      setShowDeleteModal(true);
                    }}
                  >
                    Supprimer mon compte
                  </button>
                </div>
              </div>
            )}
          </div>
        </main>
      </div>

      {showDeleteModal && (
        <div className="delete-modal-overlay">
          <div className="delete-modal">
            <div className="delete-modal-icon">!</div>

            <h2>Delete your account?</h2>

            <p>
              Cette action est définitive. Saisissez votre mot de passe actuel pour confirmer la suppression de votre compte.
            </p>

            {deleteError && (
              <div className="profile-error">{deleteError}</div>
            )}

            <form onSubmit={handleDeleteAccount}>
              <div className="profile-field">
                <label>Mot de passe actuel</label>

                <div className="password-input-wrapper">
                  <input
                    type={
                      showPasswords.delete_password ? "text" : "password"
                    }
                    value={deletePassword}
                    onChange={(e) => setDeletePassword(e.target.value)}
                    placeholder="Enter your password"
                    autoComplete="current-password"
                    required
                  />

                  <button
                    type="button"
                    className="password-toggle"
                    onClick={() =>
                      togglePasswordVisibility("delete_password")
                    }
                  >
                    {showPasswords.delete_password ? "Hide" : "Show"}
                  </button>
                </div>
              </div>

              <div className="delete-modal-actions">
                <button
                  type="button"
                  className="cancel-delete-button"
                  onClick={() => setShowDeleteModal(false)}
                  disabled={deleting}
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="confirm-delete-button"
                  disabled={deleting}
                >
                  {deleting ? "Deleting..." : "Confirm Delete"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default Profile;

