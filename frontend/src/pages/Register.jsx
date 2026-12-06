import { useState } from "react";
import { Link } from "react-router-dom";

import api from "../services/api";
import AuthLayout from "../components/AuthLayout";
import {
  IconAlert,
  IconArrowRight,
  IconCheck,
  IconEye,
  IconEyeOff,
  IconLock,
  IconMail,
  IconUser,
} from "../components/Icons";

const FEATURES = [
  "Un réfrigérateur toujours organisé",
  "Des recettes avec ce que vous avez déjà",
  "Une cuisine plus simple au quotidien",
];

// Libellés français pour les erreurs renvoyées par l'API.
const FIELD_LABELS = {
  username: "Identifiant",
  email: "Adresse e-mail",
  password: "Mot de passe",
};

function formatApiError(data) {
  if (!data) {
    return "Impossible de créer le compte. Veuillez vérifier vos informations.";
  }

  if (typeof data === "string") {
    return data;
  }

  if (Array.isArray(data)) {
    return data.join(" | ");
  }

  const details = Object.entries(data)
    .map(([key, value]) => {
      const message = Array.isArray(value)
        ? value.join(", ")
        : typeof value === "object" && value !== null
          ? JSON.stringify(value)
          : String(value);

      const label = FIELD_LABELS[key];
      return label ? `${label} : ${message}` : message;
    })
    .filter(Boolean);

  return details.length > 0
    ? details.join(" · ")
    : "Impossible de créer le compte. Veuillez vérifier vos informations.";
}

function Register() {
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleRegister = async (event) => {
    event.preventDefault();

    setLoading(true);
    setError("");
    setSuccess("");

    try {
      await api.post("accounts/register/", {
        username: username.trim(),
        email: email.trim(),
        password,
      });

      setSuccess(
        "Votre compte a bien été créé. Vous pouvez maintenant vous connecter."
      );

      setUsername("");
      setEmail("");
      setPassword("");
    } catch (requestError) {
      console.error(
        "REGISTER ERROR:",
        requestError.response?.data || requestError.message
      );

      if (requestError.request && !requestError.response) {
        setError(
          "Connexion au serveur impossible. Vérifiez votre réseau puis réessayez."
        );
      } else {
        setError(formatApiError(requestError.response?.data));
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      tag="Rejoignez FrigLab"
      headline={
        <>
          Une façon plus simple
          <br />
          de <em>gérer votre cuisine.</em>
        </>
      }
      description="Créez votre compte pour organiser vos ingrédients, trouver des recettes et cuisiner sans rien laisser perdre."
      features={FEATURES}
      eyebrow="Premiers pas"
      title="Créer votre compte"
      subtitle="Quelques secondes suffisent pour commencer."
    >
      <form className="auth-form" onSubmit={handleRegister}>
        <div className="auth-field">
          <label className="auth-label" htmlFor="register-username">
            Identifiant
          </label>
          <div className="auth-control">
            <IconUser size={17} />
            <input
              id="register-username"
              name="username"
              type="text"
              placeholder="Choisissez un identifiant"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
            />
          </div>
        </div>

        <div className="auth-field">
          <label className="auth-label" htmlFor="register-email">
            Adresse e-mail
          </label>
          <div className="auth-control">
            <IconMail size={17} />
            <input
              id="register-email"
              name="email"
              type="email"
              placeholder="vous@exemple.fr"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              required
            />
          </div>
        </div>

        <div className="auth-field">
          <label className="auth-label" htmlFor="register-password">
            Mot de passe
          </label>
          <div className="auth-control">
            <IconLock size={17} />
            <input
              id="register-password"
              name="password"
              type={showPassword ? "text" : "password"}
              placeholder="Créez un mot de passe"
              autoComplete="new-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
              minLength={8}
              aria-describedby="register-password-hint"
            />
            <button
              type="button"
              className="auth-toggle"
              onClick={() => setShowPassword((visible) => !visible)}
              aria-label={
                showPassword
                  ? "Masquer le mot de passe"
                  : "Afficher le mot de passe"
              }
              aria-pressed={showPassword}
            >
              {showPassword ? <IconEyeOff size={17} /> : <IconEye size={17} />}
            </button>
          </div>
          <p className="auth-hint" id="register-password-hint">
            Au moins 8 caractères.
          </p>
        </div>

        {error && (
          <p className="auth-alert auth-alert--error" role="alert">
            <IconAlert size={16} />
            <span>{error}</span>
          </p>
        )}

        {success && (
          <p className="auth-alert auth-alert--success" role="status">
            <IconCheck size={16} />
            <span>{success}</span>
          </p>
        )}

        <button type="submit" className="auth-submit" disabled={loading}>
          {loading ? "Création…" : "Créer mon compte"}
          {!loading && <IconArrowRight size={17} />}
        </button>
      </form>

      <p className="auth-switch">
        Vous avez déjà un compte ? <Link to="/login">Se connecter</Link>
      </p>
    </AuthLayout>
  );
}

export default Register;
