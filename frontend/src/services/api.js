import axios from "axios";

const BASE_URL = "http://127.0.0.1:8000/api/";

const api = axios.create({
  baseURL: BASE_URL,
});

/* ---------- Session expirée ---------- */

// Réutilisé par toutes les requêtes en attente pour ne lancer qu'un seul
// rafraîchissement à la fois.
let refreshRequest = null;

function clearSession() {
  localStorage.removeItem("access");
  localStorage.removeItem("refresh");
  localStorage.removeItem("user");
  localStorage.removeItem("isAuthenticated");
}

function redirectToLogin() {
  if (window.location.pathname === "/login") return;

  window.location.assign("/login");
}

/**
 * Échange le jeton de rafraîchissement contre un nouveau jeton d'accès.
 * Instance axios « nue » : elle ne repasse pas par les intercepteurs, ce qui
 * évite toute boucle en cas d'échec.
 */
function refreshAccessToken() {
  const refresh = localStorage.getItem("refresh");

  if (!refresh) return Promise.reject(new Error("Aucun jeton de rafraîchissement"));

  if (!refreshRequest) {
    refreshRequest = axios
      .post(`${BASE_URL}accounts/token/refresh/`, { refresh })
      .then((response) => {
        localStorage.setItem("access", response.data.access);
        return response.data.access;
      })
      .finally(() => {
        refreshRequest = null;
      });
  }

  return refreshRequest;
}

/* ---------- Intercepteurs ---------- */

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access");

  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }

  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const { response, config } = error;

    const isExpired =
      response?.status === 401 &&
      config &&
      !config._retried &&
      !String(config.url || "").includes("accounts/login") &&
      !String(config.url || "").includes("accounts/token/refresh");

    if (!isExpired) {
      return Promise.reject(error);
    }

    config._retried = true;

    try {
      const access = await refreshAccessToken();

      config.headers = { ...config.headers, Authorization: `Bearer ${access}` };

      return api(config);
    } catch (refreshError) {
      clearSession();
      redirectToLogin();

      return Promise.reject(refreshError);
    }
  }
);

export default api;
