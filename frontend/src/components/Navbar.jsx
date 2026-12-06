import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import api from "../services/api";
import { IconBell } from "./Icons";
import "./Navbar.css";

const SECTIONS = {
  "/dashboard": "Tableau de bord",
  "/ingredients": "Ingrédients",
  "/recipes": "Recettes",
  "/shopping-list": "Liste de courses",
  "/profile": "Profil",
};

/** Utilisateur mémorisé à la connexion, ou null si absent / corrompu. */
function readStoredUser() {
  try {
    const raw = localStorage.getItem("user");

    if (!raw || raw === "undefined" || raw === "null") {
      return null;
    }

    const parsed = JSON.parse(raw);

    return parsed && typeof parsed === "object" ? parsed : null;
  } catch {
    return null;
  }
}

/** Nom complet : « Prénom Nom », sinon identifiant, sinon e-mail. */
function displayName(user) {
  if (!user) return "Mon compte";

  const full = [user.first_name, user.last_name]
    .filter((part) => typeof part === "string" && part.trim())
    .join(" ")
    .trim();

  if (full) return full;

  const username = user.username?.trim();
  if (username) return username;

  const email = user.email?.split("@")[0]?.trim();
  if (email) return email;

  return "Mon compte";
}

/** Prénom seul, pour la salutation de la barre supérieure. */
function firstName(user) {
  const name = displayName(user);

  if (!name || name === "Mon compte") return "";

  return name.split(/\s+/)[0];
}

/** Initiales pour l'avatar, calculées à partir du nom affiché. */
function initials(user) {
  const name = displayName(user);

  if (!name || name === "Mon compte") return "FL";

  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
}

function todayLabel() {
  return new Date().toLocaleDateString("fr-FR", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
}

function Navbar() {
  const location = useLocation();
  const [user, setUser] = useState(readStoredUser);

  // Filet de sécurité : si le stockage local est vide ou invalide,
  // on récupère le profil depuis l'API.
  useEffect(() => {
    if (user) return;

    let active = true;

    api
      .get("accounts/profile/")
      .then((response) => {
        if (!active || !response.data) return;

        setUser(response.data);
        localStorage.setItem("user", JSON.stringify(response.data));
      })
      .catch(() => {
        /* silencieux : la barre affiche le libellé par défaut */
      });

    return () => {
      active = false;
    };
  }, [user]);

  const section = SECTIONS[location.pathname];
  const name = firstName(user);

  return (
    <header className="navbar">
      <div className="navbar-left">
        <p className="navbar-eyebrow">{section || "FrigLab"}</p>
        <p className="navbar-greeting">
          Bonjour{name ? `, ${name}` : ""}
        </p>
      </div>

      <div className="navbar-right">
        <p className="navbar-date">{todayLabel()}</p>

        <button
          type="button"
          className="notification-btn"
          title="Notifications"
          aria-label="Notifications"
        >
          <IconBell size={18} />
        </button>

        <div className="navbar-profile">
          <div className="profile-avatar" aria-hidden="true">
            {initials(user)}
          </div>
          <div className="profile-info">
            <strong>{displayName(user)}</strong>
            <span>{user?.email || "Mon compte"}</span>
          </div>
        </div>
      </div>
    </header>
  );
}

export default Navbar;
