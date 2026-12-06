import Brand from "./Brand";
import { IconCheck, IconLock } from "./Icons";
import "./AuthLayout.css";

/**
 * Coquille commune aux pages d'authentification : colonne éditoriale à gauche,
 * formulaire à droite. Évite de maintenir deux mises en page dupliquées.
 */
function AuthLayout({
  tag,
  headline,
  description,
  features = [],
  eyebrow,
  title,
  subtitle,
  children,
}) {
  return (
    <div className="auth-page">
      <aside className="auth-aside">
        <Brand tone="dark" size={38} className="auth-brand" />

        <div className="auth-pitch">
          <p className="auth-tag">{tag}</p>
          <h2 className="auth-title">{headline}</h2>
          <p className="auth-description">{description}</p>

          {features.length > 0 && (
            <ul className="auth-features">
              {features.map((feature) => (
                <li className="auth-feature" key={feature}>
                  <span className="auth-feature-icon">
                    <IconCheck size={13} />
                  </span>
                  {feature}
                </li>
              ))}
            </ul>
          )}
        </div>

        <p className="auth-legal">© 2026 FrigLab — Tous droits réservés.</p>
      </aside>

      <main className="auth-main">
        <div className="auth-card">
          <Brand tone="light" size={34} className="auth-mobile-brand" />

          <header className="auth-heading">
            <p className="auth-eyebrow">{eyebrow}</p>
            <h1>{title}</h1>
            <p className="auth-subtitle">{subtitle}</p>
          </header>

          {children}

          <div className="auth-divider" aria-hidden="true">
            <span>Votre cuisine intelligente commence ici</span>
          </div>

          <p className="auth-security">
            <IconLock size={14} />
            Vos informations sont protégées.
          </p>
        </div>
      </main>
    </div>
  );
}

export default AuthLayout;
