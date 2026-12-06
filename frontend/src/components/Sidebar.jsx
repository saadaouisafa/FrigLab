import { Link, useLocation, useNavigate } from "react-router-dom";

import Brand from "./Brand";
import {
  IconBook,
  IconCart,
  IconDashboard,
  IconLeaf,
  IconLogOut,
  IconNutrition,
  IconUser,
} from "./Icons";
import "./Sidebar.css";

const LINKS = [
  { name: "Tableau de bord", Icon: IconDashboard, path: "/dashboard" },
  { name: "Ingrédients", Icon: IconLeaf, path: "/ingredients" },
  { name: "Recettes", Icon: IconBook, path: "/recipes" },
  { name: "Nutrition", Icon: IconNutrition, path: "/nutrition" },
  { name: "Liste de courses", Icon: IconCart, path: "/shopping-list" },
  { name: "Profil", Icon: IconUser, path: "/profile" },
];

function Sidebar() {
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("user");
    localStorage.removeItem("isAuthenticated");

    navigate("/login", { replace: true });

    // L'état de connexion vit dans App : un rechargement garantit que les
    // routes protégées repartent d'un état vierge.
    window.location.reload();
  };

  return (
    <aside className="sidebar">
      <Link className="sidebar-logo" to="/dashboard" aria-label="FrigLab — accueil">
        <Brand tone="dark" size={36} />
      </Link>

      <nav className="sidebar-menu" aria-label="Navigation principale">
        <p className="menu-title">Menu principal</p>

        {LINKS.map(({ name, Icon, path }) => {
          const isActive = location.pathname === path;

          return (
            <Link
              key={path}
              to={path}
              className={`sidebar-link${isActive ? " active" : ""}`}
              aria-label={name}
              aria-current={isActive ? "page" : undefined}
            >
              <span className="sidebar-icon">
                <Icon size={18} />
              </span>
              <span className="sidebar-label">{name}</span>
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-bottom">
        <button
          type="button"
          onClick={handleLogout}
          className="logout-link"
          aria-label="Déconnexion"
        >
          <span className="sidebar-icon">
            <IconLogOut size={18} />
          </span>
          <span className="sidebar-label">Déconnexion</span>
        </button>
      </div>
    </aside>
  );
}

export default Sidebar;
