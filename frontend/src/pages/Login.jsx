import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import api from "../services/api";
import AuthLayout from "../components/AuthLayout";
import {
  IconAlert,
  IconArrowRight,
  IconEye,
  IconEyeOff,
  IconLock,
  IconUser,
} from "../components/Icons";

const FEATURES = [
  "Un inventaire toujours à jour",
  "Des recettes adaptées à vos ingrédients",
  "Moins de gaspillage, plus d'économies",
];

function Login({ onLogin }) {
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogin = async (event) => {
    event.preventDefault();
    setLoading(true);
    setError("");

    try {
      const response = await api.post("accounts/login/", {
        username: username.trim(),
        password,
      });

      localStorage.setItem("access", response.data.access);
      localStorage.setItem("refresh", response.data.refresh);

      // Ne jamais stocker la chaîne "undefined" : la barre de navigation
      // l'afficherait telle quelle au lieu du nom de l'utilisateur.
      if (response.data.user) {
        localStorage.setItem("user", JSON.stringify(response.data.user));
      } else {
        localStorage.removeItem("user");
      }

      localStorage.setItem("isAuthenticated", "true");

      if (onLogin) {
        onLogin();
      }

      navigate("/ingredients", { replace: true });
    } catch (requestError) {
      console.error(
        "LOGIN ERROR:",
        requestError.response?.data || requestError.message
      );

      setError(
        requestError.response?.data?.detail ||
          requestError.response?.data?.message ||
          "Identifiant ou mot de passe incorrect. Veuillez réessayer."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout
      tag="Cuisine intelligente"
      headline={
        <>
          Votre cuisine,
          <br />
          <em>plus simple à gérer.</em>
        </>
      }
      description="Gérez vos ingrédients, trouvez des recettes adaptées à votre inventaire et réduisez le gaspillage alimentaire."
      features={FEATURES}
      eyebrow="Content de vous revoir"
      title="Connexion à votre compte"
      subtitle="Saisissez vos identifiants pour retrouver votre cuisine."
    >
      <form className="auth-form" onSubmit={handleLogin}>
        <div className="auth-field">
          <label className="auth-label" htmlFor="login-username">
            Identifiant
          </label>
          <div className="auth-control">
            <IconUser size={17} />
            <input
              id="login-username"
              name="username"
              type="text"
              placeholder="Votre identifiant"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              required
              autoFocus
            />
          </div>
        </div>

        <div className="auth-field">
          <label className="auth-label" htmlFor="login-password">
            Mot de passe
          </label>
          <div className="auth-control">
            <IconLock size={17} />
            <input
              id="login-password"
              name="password"
              type={showPassword ? "text" : "password"}
              placeholder="Votre mot de passe"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              required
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
        </div>

        {error && (
          <p className="auth-alert auth-alert--error" role="alert">
            <IconAlert size={16} />
            <span>{error}</span>
          </p>
        )}

        <button type="submit" className="auth-submit" disabled={loading}>
          {loading ? "Connexion…" : "Se connecter"}
          {!loading && <IconArrowRight size={17} />}
        </button>
      </form>

      <p className="auth-switch">
        Pas encore de compte ? <Link to="/register">Créer un compte</Link>
      </p>
    </AuthLayout>
  );
}

export default Login;
