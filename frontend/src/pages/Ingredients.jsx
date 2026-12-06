
import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api";
import { getFoodPhoto } from "../utils/foodPhotos";
import { IconAlert, IconClock, IconLeaf } from "../components/Icons";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import "./Ingredients.css";

// En dessous de ce score, la détection est signalée « à vérifier ».
const UNSURE_CONFIDENCE = 50;

const CATEGORY_LABELS = {
  fruits: "Fruits",
  vegetables: "Légumes",
  dairy: "Produits laitiers",
  meat: "Viandes",
  fish: "Poissons",
  grains: "Céréales",
  other: "Autres",
};

const FRESHNESS_LABELS = {
  fresh: "Fraîche",
  medium: "Moyenne",
  poor: "Faible",
};

const ACTION_LABELS = {
  created: "Ingrédient ajouté",
  updated: "Ingrédient modifié",
  deleted: "Ingrédient supprimé",
};

// Unités : abréviation affichée et accord singulier / pluriel.
// Les unités absentes de cette table sont affichées telles quelles.
const UNIT_LABELS = {
  pieces: ["pièce", "pièces"],
  piece: ["pièce", "pièces"],
  unite: ["unité", "unités"],
  unite_s: ["unité", "unités"],
  gramme: ["g", "g"],
  grammes: ["g", "g"],
  g: ["g", "g"],
  kg: ["kg", "kg"],
  kilogramme: ["kg", "kg"],
  mg: ["mg", "mg"],
  ml: ["ml", "ml"],
  millilitre: ["ml", "ml"],
  litre: ["L", "L"],
  litres: ["L", "L"],
  l: ["L", "L"],
  cl: ["cl", "cl"],
  boite: ["boîte", "boîtes"],
  boites: ["boîte", "boîtes"],
  botte: ["botte", "bottes"],
  botte_s: ["botte", "bottes"],
  paquet: ["paquet", "paquets"],
  paquets: ["paquet", "paquets"],
  sachet: ["sachet", "sachets"],
  sachets: ["sachet", "sachets"],
  tranche: ["tranche", "tranches"],
  tranches: ["tranche", "tranches"],
  cuillere: ["c. à s.", "c. à s."],
  cuillere_s: ["c. à s.", "c. à s."],
  verre: ["verre", "verres"],
  verres: ["verre", "verres"],
  bouquet: ["bouquet", "bouquets"],
  pincee: ["pincée", "pincées"],
};

function formatUnit(unit, quantity) {
  if (!unit) return "—";

  const key = String(unit).trim().toLowerCase();
  const labels = UNIT_LABELS[key];

  if (!labels) return unit;

  const [one, many] = labels;
  if (one === many) return one;

  const value = Number(quantity);
  return Number.isFinite(value) && Math.abs(value) <= 1 ? one : many;
}

function getIngredientEmoji(name = "") {
  const value = name.toLowerCase();

  const emojis = {
    tomato: "🍅", tomate: "🍅",
    carrot: "🥕", carotte: "🥕",
    milk: "🥛", lait: "🥛",
    cheese: "🧀", fromage: "🧀",
    apple: "🍎", pomme: "🍎",
    banana: "🍌", banane: "🍌",
    potato: "🥔", onion: "🧅", oignon: "🧅",
    lettuce: "🥬", salade: "🥬",
    broccoli: "🥦", chicken: "🍗", poulet: "🍗",
    fish: "🐟", poisson: "🐟", egg: "🥚", oeuf: "🥚",
    bread: "🍞", pain: "🍞", rice: "🍚", riz: "🍚",
    orange: "🍊", lemon: "🍋", citron: "🍋",
    pepper: "🫑", poivron: "🫑",
    garlic: "🧄", ail: "🧄",
    cucumber: "🥒", concombre: "🥒",
    strawberry: "🍓", fraise: "🍓",
    avocado: "🥑", avocat: "🥑",
    meat: "🥩", viande: "🥩",
  };

  const match = Object.keys(emojis).find((key) =>
    value.includes(key)
  );

  return match ? emojis[match] : "🥗";
}

/** Miniature d'un aliment : photo quand elle existe, emoji sinon. */
function IngredientThumb({ name, className = "table-food-icon" }) {
  const photo = getFoodPhoto(name);

  return (
    <span className={className}>
      {photo ? (
        <img className="table-food-img" src={photo} alt="" loading="lazy" />
      ) : (
        getIngredientEmoji(name)
      )}
    </span>
  );
}

function getExpiryDate(item) {
  return (
    item.expiration_date ||
    item.expiry_date ||
    item.date_expiration ||
    null
  );
}

function getFreshness(item) {
  return (
    item.freshness ||
    item.freshness_status ||
    item.fraicheur ||
    null
  );
}

// Proposition automatique de catégorie à partir du nom détecté
function getIngredientCategory(name = "") {
  const value = name.toLowerCase().trim();

  const categories = {
    fruits: [
      "apple", "grapes", "banana", "lemon", "lime",
      "mango", "orange", "peach", "pear", "pineapple",
      "plum", "strawberries", "watermelon",
    ],
    vegetables: [
      "asparagus", "avocado", "bellpepper", "broccoli",
      "cabbage", "carrot", "cauliflower", "celery",
      "chilipepper", "corn", "cucumber", "eggplant",
      "garlic", "ginger", "greenonion", "leek",
      "lettuce", "mushrooms", "onion", "parsley",
      "peas", "potato", "raddish", "spinach",
      "sweetpotato", "tomato", "turnip",
    ],
    dairy: [
      "butter", "cheese", "cream", "milk", "yogurt",
    ],
    meat: [
      "beef", "chicken", "chickenbreast", "sausage",
    ],
    fish: ["fish", "salmon", "shrimp"],
    grains: [
      "bread", "flour", "pasta", "rice", "spaghetti",
      "quinoa", "tortillas",
    ],
  };

  for (const [category, names] of Object.entries(categories)) {
    if (names.includes(value)) return category;
  }

  return "other";
}

function Ingredients() {
  const navigate = useNavigate();

  // Données
  const [ingredients, setIngredients] = useState([]);
  const [historyItems, setHistoryItems] = useState([]);

  // Formulaire
  const [name, setName] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [unit, setUnit] = useState("");
  const [category, setCategory] = useState("other");
  const [expirationDate, setExpirationDate] = useState("");
  const [freshness, setFreshness] = useState("");
  const [editingId, setEditingId] = useState(null);

  // Interface et filtres
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [sortBy, setSortBy] = useState("name");

  const [loading, setLoading] = useState(false);
  const [pageLoading, setPageLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("success");

  // Scanner photo
  const [selectedPhoto, setSelectedPhoto] = useState(null);
  const [photoPreview, setPhotoPreview] = useState("");
  const fileInputRef = useRef(null);

  // Détection IA
  const [detectedIngredients, setDetectedIngredients] = useState([]);
  const [engines, setEngines] = useState([]);
  const [engine, setEngine] = useState("");
  const [engineUsed, setEngineUsed] = useState("");
  const [detailMode, setDetailMode] = useState(true);
  const [detailUsed, setDetailUsed] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [confirming, setConfirming] = useState(false);

  // Authentification
  const getAuthConfig = useCallback(() => {
    const token = localStorage.getItem("access");

    if (!token) {
      navigate("/login", { replace: true });
      return null;
    }

    return {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    };
  }, [navigate]);

  const handleUnauthorized = useCallback(() => {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("user");

    navigate("/login", { replace: true });
  }, [navigate]);

  // Notifications
  const showNotice = (text, type = "success") => {
    setMessage(text);
    setMessageType(type);
  };

  // Chargement des ingrédients
  const getIngredients = useCallback(async () => {
    try {
      const config = getAuthConfig();
      if (!config) return;

      const response = await api.get("ingredients/", config);
      const data = response.data;

      setIngredients(
        Array.isArray(data)
          ? data
          : data?.ingredients || data?.results || []
      );
    } catch (error) {
      console.error(
        "INGREDIENTS ERROR:",
        error.response?.data || error.message
      );

      if (error.response?.status === 401) {
        handleUnauthorized();
      } else {
        showNotice(
          "Impossible de charger les ingrédients. Veuillez réessayer.",
          "error"
        );
      }
    } finally {
      setPageLoading(false);
    }
  }, [getAuthConfig, handleUnauthorized]);

  // Chargement de l'historique
  const getHistory = useCallback(async () => {
    try {
      const config = getAuthConfig();
      if (!config) return;

      const response = await api.get(
        "ingredients/history/",
        config
      );

      const data = response.data;

      setHistoryItems(
        Array.isArray(data)
          ? data
          : data?.results || []
      );
    } catch (error) {
      console.error(
        "HISTORY ERROR:",
        error.response?.data || error.message
      );

      if (error.response?.status === 401) {
        handleUnauthorized();
      }
    }
  }, [getAuthConfig, handleUnauthorized]);

  useEffect(() => {
    getIngredients();
    getHistory();
  }, [getIngredients, getHistory]);

  // Moteurs de détection disponibles : le sélecteur n'apparaît que s'il y a
  // une alternative configurée au modèle local.
  useEffect(() => {
    let active = true;

    api
      .get("ingredients/engines/")
      .then((response) => {
        if (!active) return;

        const available = (response.data?.engines || []).filter(
          (item) => item.available
        );

        setEngines(available);
        setEngine(
          available.some((item) => item.name === response.data?.default)
            ? response.data.default
            : available[0]?.name || "local"
        );
      })
      .catch(() => {
        /* silencieux : le moteur par défaut du serveur s'applique */
      });

    return () => {
      active = false;
    };
  }, []);

  // Réinitialisation du formulaire
  const resetForm = () => {
    setName("");
    setQuantity("1");
    setUnit("");
    setCategory("other");
    setExpirationDate("");
    setFreshness("");
    setEditingId(null);
    setShowForm(false);
  };

  const openAddForm = () => {
    setName("");
    setQuantity("1");
    setUnit("");
    setCategory("other");
    setExpirationDate("");
    setFreshness("");
    setEditingId(null);
    setMessage("");
    setShowForm(true);
  };

  // Modification
  const handleEdit = (ingredient) => {
    setEditingId(ingredient.id);
    setName(ingredient.name || "");
    setQuantity(String(ingredient.quantity ?? 1));
    setUnit(ingredient.unit || "");
    setCategory(ingredient.category || "other");
    setExpirationDate(getExpiryDate(ingredient) || "");
    setFreshness(getFreshness(ingredient) || "");
    setMessage("");
    setShowForm(true);
  };

  // Ajout et modification
  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!name.trim()) {
      showNotice(
        "Veuillez saisir le nom de l'ingrédient.",
        "error"
      );
      return;
    }

    if (
      !Number.isFinite(Number(quantity)) ||
      Number(quantity) <= 0
    ) {
      showNotice(
        "La quantité doit être supérieure à zéro.",
        "error"
      );
      return;
    }

    const config = getAuthConfig();
    if (!config) return;

    const isEditing = editingId !== null;

    setLoading(true);
    setMessage("");

    try {
      const payload = {
        name: name.trim(),
        category,
        quantity: Number(quantity),
        unit,
        expiration_date: expirationDate || null,
        freshness: freshness || null,
      };

      if (isEditing) {
        await api.patch(
          `ingredients/${editingId}/`,
          payload,
          config
        );
      } else {
        await api.post("ingredients/", payload, config);
      }

      await Promise.all([
        getIngredients(),
        getHistory(),
      ]);

      resetForm();

      showNotice(
        isEditing
          ? "L'ingrédient a été modifié avec succès."
          : "L'ingrédient a été ajouté à votre inventaire."
      );
    } catch (error) {
      console.error(
        "SAVE ERROR:",
        error.response?.data || error.message
      );

      if (error.response?.status === 401) {
        handleUnauthorized();
      } else {
        const details = error.response?.data;

        const detailMessage =
          details && typeof details === "object"
            ? Object.entries(details)
                .map(([key, value]) => {
                  const errorMessage = Array.isArray(value)
                    ? value.join(", ")
                    : typeof value === "object"
                      ? JSON.stringify(value)
                      : value;

                  return `${key}: ${errorMessage}`;
                })
                .join(" · ")
            : "Impossible d'enregistrer cet ingrédient.";

        showNotice(detailMessage, "error");
      }
    } finally {
      setLoading(false);
    }
  };

  // Suppression
  const handleDelete = async (id) => {
    const confirmed = window.confirm(
      "Voulez-vous vraiment supprimer cet ingrédient ?"
    );

    if (!confirmed) return;

    const config = getAuthConfig();
    if (!config) return;

    try {
      await api.delete(`ingredients/${id}/`, config);

      if (editingId === id) resetForm();

      await Promise.all([
        getIngredients(),
        getHistory(),
      ]);

      showNotice(
        "L'ingrédient a été supprimé de votre inventaire."
      );
    } catch (error) {
      console.error(
        "DELETE ERROR:",
        error.response?.data || error.message
      );

      if (error.response?.status === 401) {
        handleUnauthorized();
      } else {
        showNotice(
          "Impossible de supprimer cet ingrédient.",
          "error"
        );
      }
    }
  };

  // Sélection de la photo
  const handlePhotoChange = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!file.type.startsWith("image/")) {
      showNotice(
        "Veuillez sélectionner une image valide.",
        "error"
      );
      return;
    }

    if (photoPreview) URL.revokeObjectURL(photoPreview);

    setSelectedPhoto(file);
    setPhotoPreview(URL.createObjectURL(file));
    setDetectedIngredients([]);
    setMessage("");
  };

  const clearPhoto = () => {
    if (photoPreview) URL.revokeObjectURL(photoPreview);

    setSelectedPhoto(null);
    setPhotoPreview("");
    setDetectedIngredients([]);

    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  // Détection des ingrédients avec l'IA
  const handlePhotoAnalyze = async () => {
    if (!selectedPhoto) {
      showNotice("Veuillez sélectionner une photo.", "error");
      return;
    }

    const config = getAuthConfig();
    if (!config) return;

    const formData = new FormData();
    formData.append("image", selectedPhoto);

    setAnalyzing(true);
    setDetectedIngredients([]);
    setMessage("");

    try {
      const search = new URLSearchParams();

      if (engine) search.set("engine", engine);
      search.set("detail", detailMode ? "1" : "0");

      const response = await api.post(
        `ingredients/detect/?${search.toString()}`,
        formData,
        {
          ...config,
          headers: {
            ...config.headers,
            "Content-Type": "multipart/form-data",
          },
        }
      );

      const detections = response.data?.detections || [];

      setEngineUsed(
        response.data?.engine_label || response.data?.engine || ""
      );
      setDetailUsed(response.data?.detail ?? null);

      // Un aliment photographié plusieurs fois donne plusieurs boîtes : on
      // regroupe par nom pour obtenir « 6 pommes » au lieu de six lignes.
      const grouped = new Map();

      detections.forEach((item) => {
        const name = (item.name || "").trim();

        if (!name) return;

        const score = item.confidence_score ?? null;
        const existing = grouped.get(name);

        if (existing) {
          existing.quantity += 1;

          if (
            score !== null &&
            (existing.confidence_score === null ||
              score > existing.confidence_score)
          ) {
            existing.confidence_score = score;
          }

          return;
        }

        grouped.set(name, {
          localId: `${Date.now()}-${grouped.size}`,
          name,
          category: getIngredientCategory(name),
          quantity: 1,
          unit: "pieces",
          confidence_score: score,
        });
      });

      const formattedDetections = [...grouped.values()];

      setDetectedIngredients(formattedDetections);

      if (formattedDetections.length === 0) {
        showNotice(
          "Aucun ingrédient détecté. Essayez une autre photo.",
          "error"
        );
      } else {
        showNotice(
          `${formattedDetections.length} aliment(s) différent(s) détecté(s) sur ${detections.length} boîtes. Vérifiez les résultats avant de les enregistrer.`
        );
      }
    } catch (error) {
      console.error(
        "AI DETECTION ERROR:",
        error.response?.data || error.message
      );

      if (error.response?.status === 401) {
        handleUnauthorized();
      } else {
        showNotice(
          error.response?.data?.error ||
          "Une erreur est survenue pendant la détection.",
          "error"
        );
      }
    } finally {
      setAnalyzing(false);
    }
  };

  // Modifier un ingrédient détecté
  const updateDetectedIngredient = (index, field, value) => {
    setDetectedIngredients((previous) =>
      previous.map((item, i) =>
        i === index
          ? {
              ...item,
              [field]: value,
              ...(field === "name" && {
                category: getIngredientCategory(value),
              }),
            }
          : item
      )
    );
  };

  // Supprimer un résultat détecté
  const removeDetectedIngredient = (index) => {
    setDetectedIngredients((previous) =>
      previous.filter((_, i) => i !== index)
    );
  };

  // Ajouter manuellement un résultat
  const addDetectedIngredient = () => {
    setDetectedIngredients((previous) => [
      ...previous,
      {
        localId: `${Date.now()}-${previous.length}`,
        name: "",
        category: "other",
        quantity: 1,
        unit: "pieces",
        confidence_score: null,
      },
    ]);
  };

  // Confirmer et sauvegarder les ingrédients détectés.
  // `redirectToRecipes` enchaîne directement sur les suggestions de recettes.
  const handleConfirmDetections = async (redirectToRecipes = false) => {
    if (detectedIngredients.length === 0) {
      showNotice("Aucun ingrédient à enregistrer.", "error");
      return;
    }

    const invalidIngredient = detectedIngredients.some(
      (item) =>
        !item.name.trim() ||
        !Number.isFinite(Number(item.quantity)) ||
        Number(item.quantity) <= 0
    );

    if (invalidIngredient) {
      showNotice(
        "Vérifiez les noms et les quantités des ingrédients.",
        "error"
      );
      return;
    }

    const config = getAuthConfig();
    if (!config) return;

    const payload = {
      ingredients: detectedIngredients.map((item) => ({
        name: item.name.trim(),
        category: item.category,
        quantity: Number(item.quantity),
        unit: item.unit,
        confidence_score: item.confidence_score,
      })),
    };

    setConfirming(true);

    try {
      const response = await api.post(
        "ingredients/confirm-detections/",
        payload,
        config
      );

      await Promise.all([
        getIngredients(),
        getHistory(),
      ]);

      const savedCount = detectedIngredients.length;

      setDetectedIngredients([]);

      // Enchaînement direct vers les recettes (bouton « Voir les recettes »)
      if (redirectToRecipes) {
        navigate("/recipes", {
          state: { fromDetection: savedCount },
        });
        return;
      }

      showNotice(
        response.data?.message ||
        "Les ingrédients ont été enregistrés avec succès."
      );
    } catch (error) {
      console.error(
        "CONFIRM DETECTIONS ERROR:",
        error.response?.data || error.message
      );

      if (error.response?.status === 401) {
        handleUnauthorized();
      } else {
        const details = error.response?.data;
        const detailMessage =
          details && typeof details === "object"
            ? Object.entries(details)
                .map(([key, value]) =>
                  `${key}: ${
                    Array.isArray(value)
                      ? value.join(", ")
                      : String(value)
                  }`
                )
                .join(" · ")
            : "Impossible d'enregistrer les ingrédients détectés.";

        showNotice(detailMessage, "error");
      }
    } finally {
      setConfirming(false);
    }
  };

  // Gestion des dates de péremption
  const getDaysUntilExpiry = (item) => {
    const date = getExpiryDate(item);
    if (!date) return null;

    const expiration = new Date(`${date}T00:00:00`);
    if (Number.isNaN(expiration.getTime())) return null;

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    return Math.ceil(
      (expiration.getTime() - today.getTime()) / 86400000
    );
  };

  const isExpired = (item) => {
    const days = getDaysUntilExpiry(item);
    return days !== null && days < 0;
  };

  const isNearExpiry = (item) => {
    const days = getDaysUntilExpiry(item);
    return days !== null && days >= 0 && days <= 3;
  };

  const expiredCount = ingredients.filter(isExpired).length;
  const nearExpiryCount = ingredients.filter(isNearExpiry).length;

  const expiryAvailable = ingredients.some(
    (item) => getExpiryDate(item)
  );

  // Recherche, catégorie et tri
  const filteredIngredients = [...ingredients]
    .filter((item) => {
      const matchesSearch = item.name
        ?.toLowerCase()
        .includes(search.toLowerCase().trim());

      const matchesCategory =
        categoryFilter === "all" ||
        item.category === categoryFilter;

      return matchesSearch && matchesCategory;
    })
    .sort((a, b) => {
      if (sortBy === "name") {
        return (a.name || "").localeCompare(b.name || "");
      }

      if (sortBy === "quantity") {
        return Number(b.quantity) - Number(a.quantity);
      }

      if (sortBy === "expiration") {
        const dateA = getExpiryDate(a) || "9999-12-31";
        const dateB = getExpiryDate(b) || "9999-12-31";
        return dateA.localeCompare(dateB);
      }

      return 0;
    });

  const clearFilters = () => {
    setSearch("");
    setCategoryFilter("all");
    setSortBy("name");
  };

  // Nettoyage des URLs temporaires
  useEffect(() => {
    return () => {
      if (photoPreview) URL.revokeObjectURL(photoPreview);
    };
  }, [photoPreview]);

  if (pageLoading) {
    return (
      <div className="ingredients-loading">
        <span className="loading-spinner" />
        <p>Chargement de votre inventaire...</p>
      </div>
    );
  }

  return (
    <div className="refrigerator-layout ingredients-page">
      <Sidebar />

      <div className="main-wrapper">
        <Navbar />

        <main className="main-content ingredients-content">

          {/* En-tête */}
          <header className="ingredients-page-header">
            <div>
              <div className="ingredients-breadcrumb">
                <span>FRIGLAB</span>
                <span className="breadcrumb-divider">/</span>
                <span>GESTION DE LA CUISINE</span>
              </div>

              <h1>Mes ingrédients</h1>

              <p>
                Suivez les produits de votre réfrigérateur et gardez
                votre inventaire à jour.
              </p>
            </div>

            <button
              type="button"
              className="primary-header-button"
              onClick={openAddForm}
            >
              <span className="button-plus">＋</span>
              Ajouter un ingrédient
            </button>
          </header>

          {/* Présentation */}
          <section className="ingredients-welcome">
            <div className="welcome-copy">
              <span className="welcome-eyebrow">
                <span className="eyebrow-dot" />
                VOTRE CUISINE, MIEUX ORGANISÉE
              </span>

              <h2>
                Gardez le contrôle sur <em>vos ingrédients.</em>
              </h2>

              <p>
                Suivez vos quantités, mettez à jour votre stock et
                retrouvez rapidement ce dont vous avez besoin.
              </p>

              <button
                type="button"
                className="welcome-action"
                onClick={openAddForm}
              >
                Ajouter au stock <span>→</span>
              </button>
            </div>

            <div className="welcome-art" aria-hidden="true">
              <div className="art-orbit orbit-one" />
              <div className="art-orbit orbit-two" />
              <img
                className="art-main-icon"
                src="/images/auth-fridge.jpg"
                alt=""
                loading="lazy"
              />
              <img
                className="art-food art-food-one"
                src="/images/thumb-carrot.jpg"
                alt=""
                loading="lazy"
              />
              <img
                className="art-food art-food-two"
                src="/images/thumb-tomato.jpg"
                alt=""
                loading="lazy"
              />
              <img
                className="art-food art-food-three"
                src="/images/thumb-lettuce.jpg"
                alt=""
                loading="lazy"
              />
            </div>

            <span className="welcome-watermark">FRIGLAB</span>
          </section>

          {/* Statistiques */}
          <section className="ingredients-stats" aria-label="Statistiques">
            <article className="stat-card">
              <div className="stat-icon stat-icon-green">
                <IconLeaf size={21} />
              </div>
              <div className="stat-copy">
                <span className="stat-label">Total des ingrédients</span>
                <strong>{ingredients.length}</strong>
                <small>Produits enregistrés</small>
              </div>
              <span className="stat-card-index">01</span>
            </article>

            <article className="stat-card">
              <div className="stat-icon stat-icon-amber">
                <IconClock size={21} />
              </div>
              <div className="stat-copy">
                <span className="stat-label">Bientôt périmés</span>
                <strong>{expiryAvailable ? nearExpiryCount : "—"}</strong>
                <small>
                  {expiryAvailable
                    ? "Dans les 3 prochains jours"
                    : "Date non renseignée"}
                </small>
              </div>
              <span className="stat-card-index">02</span>
            </article>

            <article className="stat-card">
              <div className="stat-icon stat-icon-blue">
                <IconAlert size={21} />
              </div>
              <div className="stat-copy">
                <span className="stat-label">Produits périmés</span>
                <strong>{expiredCount}</strong>
                <small>À vérifier dans votre stock</small>
              </div>
              <span className="stat-card-index">03</span>
            </article>
          </section>

          {/* Scanner photo */}
          <section className="fridge-scanner" id="fridge-scanner">
            <div className="scanner-copy">
              <span className="section-kicker">
                ANALYSE INTELLIGENTE
              </span>

              <h2>
                <span className="scanner-heading-icon">📷</span>
                Scanner mon réfrigérateur
              </h2>

              <p>
                Ajoutez une photo de votre réfrigérateur. Les ingrédients
                détectés pourront ensuite être vérifiés et ajoutés à votre
                inventaire.
              </p>

              <ul className="scanner-steps">
                <li><span>1</span> Choisir une photo</li>
                <li><span>2</span> Analyser l'image avec l'IA</li>
                <li><span>3</span> Vérifier les ingrédients détectés</li>
              </ul>

              <input
                ref={fileInputRef}
                className="photo-input-hidden"
                type="file"
                accept="image/*"
                capture="environment"
                onChange={handlePhotoChange}
              />

              <div className="scanner-actions">
                <button
                  type="button"
                  className="scanner-select-button"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={analyzing || confirming}
                >
                  {selectedPhoto
                    ? "Changer la photo"
                    : "＋ Choisir une photo"}
                </button>

                {selectedPhoto && (
                  <button
                    type="button"
                    className="scanner-analyze-button"
                    onClick={handlePhotoAnalyze}
                    disabled={analyzing || confirming}
                  >
                    {analyzing
                      ? "Analyse en cours..."
                      : "Analyser la photo"}
                  </button>
                )}
              </div>

              {engines.length > 1 && (
                <label className="scanner-engine">
                  <span>Moteur d'analyse</span>
                  <select
                    value={engine}
                    onChange={(event) => setEngine(event.target.value)}
                    disabled={analyzing || confirming}
                  >
                    {engines.map((item) => (
                      <option key={item.name} value={item.name}>
                        {item.label}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              <label className="scanner-detail">
                <input
                  type="checkbox"
                  checked={detailMode}
                  onChange={(event) => setDetailMode(event.target.checked)}
                  disabled={analyzing || confirming}
                />

                <span>
                  <strong>Analyse détaillée</strong>
                  <small>
                    Découpe la photo pour repérer les petits produits.
                    Recommandée pour un réfrigérateur complet.
                  </small>
                </span>
              </label>

              <small className="scanner-hint">
                Formats image acceptés · JPG, PNG, WEBP
              </small>
            </div>

            <div
              className={`scanner-preview ${
                photoPreview ? "has-photo" : ""
              }`}
            >
              {photoPreview ? (
                <>
                  <img
                    src={photoPreview}
                    alt="Aperçu du réfrigérateur sélectionné"
                  />

                  <button
                    type="button"
                    className="remove-photo-button"
                    onClick={clearPhoto}
                    aria-label="Retirer la photo"
                    disabled={analyzing || confirming}
                  >
                    ×
                  </button>

                  <span className="photo-name">
                    {selectedPhoto?.name}
                  </span>
                </>
              ) : (
                <button
                  type="button"
                  className="scanner-upload-placeholder"
                  onClick={() => fileInputRef.current?.click()}
                >
                  <span className="upload-camera">📸</span>
                  <strong>Votre réfrigérateur</strong>
                  <span>
                    Choisissez une image pour afficher son aperçu
                  </span>
                </button>
              )}
            </div>
          </section>

          {/* Notifications */}
          {message && (
            <div
              className={`ingredients-notice ${messageType}`}
              role="status"
            >
              <span className="notice-symbol">
                {messageType === "error" ? "!" : "✓"}
              </span>

              <p>{message}</p>

              <button
                type="button"
                onClick={() => setMessage("")}
                aria-label="Fermer le message"
              >
                ×
              </button>
            </div>
          )}

          {/* Résultats de détection IA */}
          {detectedIngredients.length > 0 && (
            <section className="inventory-panel ai-results-panel">
              <div className="inventory-heading">
                <div>
                  <span className="section-kicker">
                    RÉSULTATS DE L'INTELLIGENCE ARTIFICIELLE
                  </span>

                  <h2>
                    Ingrédients détectés{" "}
                    <span className="inventory-count">
                      {detectedIngredients.length}
                    </span>
                  </h2>

                  <p>
                    Vérifiez et corrigez les résultats avant de les
                    enregistrer dans votre inventaire.
                  </p>

                  {engineUsed && (
                    <span className="ai-engine-badge">
                      Moteur : {engineUsed}
                      {detailUsed ? " · analyse détaillée" : ""}
                    </span>
                  )}
                </div>
              </div>

              <div className="ai-detection-list">
                {detectedIngredients.map((item, index) => (
                  <article
                    className="ai-detection-item"
                    key={item.localId}
                  >
                    <IngredientThumb name={item.name} />

                    <div className="ai-detection-fields">
                      <div className="ingredient-field">
                        <label>Nom</label>
                        <input
                          type="text"
                          value={item.name}
                          onChange={(event) =>
                            updateDetectedIngredient(
                              index,
                              "name",
                              event.target.value
                            )
                          }
                          placeholder="Nom de l'ingrédient"
                        />
                      </div>

                      <div className="ingredient-field">
                        <label>Catégorie</label>
                        <select
                          value={item.category}
                          onChange={(event) =>
                            updateDetectedIngredient(
                              index,
                              "category",
                              event.target.value
                            )
                          }
                        >
                          {Object.entries(CATEGORY_LABELS).map(
                            ([value, label]) => (
                              <option key={value} value={value}>
                                {label}
                              </option>
                            )
                          )}
                        </select>
                      </div>

                      <div className="ingredient-field">
                        <label>Quantité</label>
                        <input
                          type="number"
                          min="0.1"
                          step="0.1"
                          value={item.quantity}
                          onChange={(event) =>
                            updateDetectedIngredient(
                              index,
                              "quantity",
                              event.target.value
                            )
                          }
                        />
                      </div>

                      <div className="ingredient-field">
                        <label>Unité</label>
                        <select
                          value={item.unit}
                          onChange={(event) =>
                            updateDetectedIngredient(
                              index,
                              "unit",
                              event.target.value
                            )
                          }
                        >
                          <option value="pieces">Pièce(s)</option>
                          <option value="kg">Kilogramme (kg)</option>
                          <option value="g">Gramme (g)</option>
                          <option value="L">Litre (L)</option>
                          <option value="ml">Millilitre (ml)</option>
                          <option value="pack">Paquet</option>
                        </select>
                      </div>
                    </div>

                    <div
                      className={`ai-confidence ${
                        item.confidence_score !== null &&
                        item.confidence_score < UNSURE_CONFIDENCE
                          ? "is-unsure"
                          : ""
                      }`}
                    >
                      <span>Confiance IA</span>
                      <strong>
                        {item.confidence_score !== null
                          ? `${item.confidence_score}%`
                          : "Ajout manuel"}
                      </strong>

                      {item.confidence_score !== null &&
                        item.confidence_score < UNSURE_CONFIDENCE && (
                          <small>À vérifier</small>
                        )}
                    </div>

                    <button
                      type="button"
                      className="delete-action"
                      onClick={() => removeDetectedIngredient(index)}
                      aria-label={`Supprimer ${item.name}`}
                      title="Supprimer"
                    >
                      ×
                    </button>
                  </article>
                ))}
              </div>

              <div className="ai-results-actions">
                <button
                  type="button"
                  className="scanner-select-button"
                  onClick={addDetectedIngredient}
                  disabled={confirming}
                >
                  ＋ Ajouter un ingrédient
                </button>

                <button
                  type="button"
                  className="save-ingredient-button"
                  onClick={() => handleConfirmDetections()}
                  disabled={confirming || detectedIngredients.length === 0}
                >
                  {confirming
                    ? "Enregistrement..."
                    : "Confirmer et ajouter à mon inventaire"}
                </button>

                <button
                  type="button"
                  className="ai-recipes-button"
                  onClick={() => handleConfirmDetections(true)}
                  disabled={confirming || detectedIngredients.length === 0}
                  title="Enregistre les ingrédients et ouvre directement les recettes suggérées"
                >
                  {confirming ? (
                    "Enregistrement..."
                  ) : (
                    <>
                      Voir les recettes
                      <span aria-hidden="true">→</span>
                    </>
                  )}
                </button>
              </div>
            </section>
          )}

          {/* Formulaire modal */}
          {showForm && (
            <div
              className="ingredient-modal-backdrop"
              onMouseDown={(event) => {
                if (
                  event.target === event.currentTarget &&
                  !loading
                ) {
                  resetForm();
                  setMessage("");
                }
              }}
            >
              <section
                className="ingredient-form-card ingredient-modal"
                role="dialog"
                aria-modal="true"
                aria-labelledby="ingredient-modal-title"
              >
                <div className="form-card-header">
                  <div className="form-heading">
                    <span className="form-heading-icon">＋</span>

                    <div>
                      <span className="section-kicker">
                        {editingId !== null
                          ? "MISE À JOUR DU STOCK"
                          : "NOUVEAU PRODUIT"}
                      </span>

                      <h2 id="ingredient-modal-title">
                        {editingId !== null
                          ? "Modifier l'ingrédient"
                          : "Ajouter un ingrédient"}
                      </h2>

                      <p>Complétez les informations ci-dessous.</p>
                    </div>
                  </div>

                  <button
                    type="button"
                    className="form-close"
                    onClick={() => {
                      resetForm();
                      setMessage("");
                    }}
                    aria-label="Fermer le formulaire"
                    disabled={loading}
                  >
                    ×
                  </button>
                </div>

                <form
                  className="ingredients-form"
                  onSubmit={handleSubmit}
                >
                  <div className="ingredient-field field-name">
                    <label htmlFor="ingredient-name">
                      Nom du produit
                    </label>
                    <input
                      id="ingredient-name"
                      type="text"
                      placeholder="Ex. : Tomates, lait, farine..."
                      value={name}
                      onChange={(event) => setName(event.target.value)}
                      required
                    />
                  </div>

                  <div className="ingredient-field">
                    <label htmlFor="ingredient-quantity">Quantité</label>
                    <input
                      id="ingredient-quantity"
                      type="number"
                      min="0.1"
                      step="0.1"
                      value={quantity}
                      onChange={(event) =>
                        setQuantity(event.target.value)
                      }
                      required
                    />
                  </div>

                  <div className="ingredient-field">
                    <label htmlFor="ingredient-unit">
                      Unité de mesure
                    </label>
                    <select
                      id="ingredient-unit"
                      value={unit}
                      onChange={(event) => setUnit(event.target.value)}
                    >
                      <option value="">Sélectionner une unité</option>
                      <option value="kg">Kilogramme (kg)</option>
                      <option value="g">Gramme (g)</option>
                      <option value="L">Litre (L)</option>
                      <option value="ml">Millilitre (ml)</option>
                      <option value="pieces">Pièce(s)</option>
                      <option value="pack">Paquet</option>
                    </select>
                  </div>

                  <div className="ingredient-field">
                    <label htmlFor="ingredient-category">Catégorie</label>
                    <select
                      id="ingredient-category"
                      value={category}
                      onChange={(event) =>
                        setCategory(event.target.value)
                      }
                    >
                      {Object.entries(CATEGORY_LABELS).map(
                        ([value, label]) => (
                          <option key={value} value={value}>
                            {label}
                          </option>
                        )
                      )}
                    </select>
                  </div>

                  <div className="ingredient-field">
                    <label htmlFor="ingredient-expiration">
                      Date de péremption
                    </label>
                    <input
                      id="ingredient-expiration"
                      type="date"
                      value={expirationDate}
                      onChange={(event) =>
                        setExpirationDate(event.target.value)
                      }
                    />
                  </div>

                  <div className="ingredient-field">
                    <label htmlFor="ingredient-freshness">Fraîcheur</label>
                    <select
                      id="ingredient-freshness"
                      value={freshness}
                      onChange={(event) =>
                        setFreshness(event.target.value)
                      }
                    >
                      <option value="">Non évaluée</option>
                      <option value="fresh">Fraîche</option>
                      <option value="medium">Moyenne</option>
                      <option value="poor">Faible</option>
                    </select>
                  </div>

                  <div className="ingredients-form-actions">
                    <button
                      type="submit"
                      className="save-ingredient-button"
                      disabled={loading}
                    >
                      {loading
                        ? "Enregistrement..."
                        : editingId !== null
                          ? "Enregistrer les modifications"
                          : "Ajouter à mon inventaire"}
                    </button>

                    <button
                      type="button"
                      className="cancel-ingredient-button"
                      onClick={() => {
                        resetForm();
                        setMessage("");
                      }}
                      disabled={loading}
                    >
                      Annuler
                    </button>
                  </div>
                </form>
              </section>
            </div>
          )}

          {/* Inventaire */}
          <section className="inventory-panel">
            <div className="inventory-heading">
              <div>
                <span className="section-kicker">GESTION DU STOCK</span>

                <h2>
                  Votre inventaire{" "}
                  <span className="inventory-count">
                    {ingredients.length}
                  </span>
                </h2>

                <p>
                  Consultez, recherchez et gérez les produits enregistrés.
                </p>
              </div>

              <div className="inventory-controls">
                <label className="inventory-search">
                  <span className="search-symbol">⌕</span>

                  <input
                    type="search"
                    placeholder="Rechercher un produit..."
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    aria-label="Rechercher un ingrédient"
                  />

                  {search && (
                    <button
                      type="button"
                      onClick={() => setSearch("")}
                      aria-label="Effacer la recherche"
                    >
                      ×
                    </button>
                  )}
                </label>

                <div className="inventory-filters">
                  <select
                    value={categoryFilter}
                    onChange={(event) =>
                      setCategoryFilter(event.target.value)
                    }
                    aria-label="Filtrer par catégorie"
                  >
                    <option value="all">Toutes les catégories</option>
                    {Object.entries(CATEGORY_LABELS).map(
                      ([value, label]) => (
                        <option key={value} value={value}>
                          {label}
                        </option>
                      )
                    )}
                  </select>

                  <select
                    value={sortBy}
                    onChange={(event) => setSortBy(event.target.value)}
                    aria-label="Trier les ingrédients"
                  >
                    <option value="name">Trier par nom</option>
                    <option value="quantity">Trier par quantité</option>
                    <option value="expiration">
                      Trier par péremption
                    </option>
                  </select>
                </div>
              </div>
            </div>

            <div className="inventory-table-meta">
              <span>
                {filteredIngredients.length} résultat(s)
                {search ? ` pour « ${search} »` : ""}
                {categoryFilter !== "all"
                  ? ` · ${CATEGORY_LABELS[categoryFilter]}`
                  : ""}
              </span>

              <button
                type="button"
                onClick={clearFilters}
                className="clear-filters-button"
              >
                Réinitialiser les filtres
              </button>

              <span>INVENTAIRE PERSONNEL</span>
            </div>

            {filteredIngredients.length === 0 ? (
              <div className="ingredients-empty">
                <div className="empty-illustration">
                  {ingredients.length === 0 ? "🧺" : "⌕"}
                </div>

                <h3>
                  {ingredients.length === 0
                    ? "Votre inventaire est encore vide"
                    : "Aucun résultat trouvé"}
                </h3>

                <p>
                  {ingredients.length === 0
                    ? "Ajoutez vos premiers ingrédients pour commencer à suivre votre stock."
                    : "Essayez une autre recherche ou modifiez vos filtres."}
                </p>

                {ingredients.length === 0 ? (
                  <button
                    type="button"
                    className="empty-action"
                    onClick={openAddForm}
                  >
                    Ajouter un ingrédient <span>＋</span>
                  </button>
                ) : (
                  <button
                    type="button"
                    className="empty-action"
                    onClick={clearFilters}
                  >
                    Réinitialiser les filtres
                  </button>
                )}
              </div>
            ) : (
              <div className="ingredients-table-wrapper">
                <table className="ingredients-table">
                  <thead>
                    <tr>
                      <th>PRODUIT</th>
                      <th>CATÉGORIE</th>
                      <th>QUANTITÉ</th>
                      <th>FRAÎCHEUR</th>
                      <th>PÉREMPTION</th>
                      <th className="actions-heading">ACTIONS</th>
                    </tr>
                  </thead>

                  <tbody>
                    {filteredIngredients.map((ingredient) => {
                      const ingredientFreshness =
                        getFreshness(ingredient);
                      const expiryDate = getExpiryDate(ingredient);
                      const expired = isExpired(ingredient);
                      const nearExpiry = isNearExpiry(ingredient);

                      return (
                        <tr key={ingredient.id}>
                          <td>
                            <div className="table-ingredient">
                              <IngredientThumb name={ingredient.name} />
                              <span className="table-product-name">
                                {ingredient.name}
                              </span>
                            </div>
                          </td>

                          <td>
                            <span className="ingredient-category">
                              {CATEGORY_LABELS[ingredient.category] || "Autres"}
                            </span>
                          </td>

                          <td>
                            <div className="table-quantity">
                              <strong>{ingredient.quantity}</strong>
                              <span>{formatUnit(ingredient.unit, ingredient.quantity)}</span>
                            </div>
                          </td>

                          <td>
                            {ingredientFreshness ? (
                              <span className="freshness-status">
                                {FRESHNESS_LABELS[ingredientFreshness] ||
                                  ingredientFreshness}
                              </span>
                            ) : (
                              <span className="data-not-provided">
                                Non évaluée
                              </span>
                            )}
                          </td>

                          <td>
                            {expiryDate ? (
                              <span
                                className={`expiry-status ${
                                  expired
                                    ? "expiry-expired"
                                    : nearExpiry
                                      ? "expiry-soon"
                                      : "expiry-normal"
                                }`}
                              >
                                {expired
                                  ? "Périmé · "
                                  : nearExpiry
                                    ? "Bientôt · "
                                    : ""}
                                {new Date(
                                  `${expiryDate}T00:00:00`
                                ).toLocaleDateString("fr-FR")}
                              </span>
                            ) : (
                              <span className="data-not-provided">
                                Non renseignée
                              </span>
                            )}
                          </td>

                          <td>
                            <div className="table-actions">
                              <button
                                type="button"
                                className="edit-action"
                                onClick={() => handleEdit(ingredient)}
                                title="Modifier"
                                aria-label={`Modifier ${ingredient.name}`}
                              >
                                ✎
                              </button>

                              <button
                                type="button"
                                className="delete-action"
                                onClick={() => handleDelete(ingredient.id)}
                                title="Supprimer"
                                aria-label={`Supprimer ${ingredient.name}`}
                              >
                                ×
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}

            <div className="inventory-footer">
              <span>
                <i /> Données synchronisées avec votre espace FrigLab
              </span>
              <span>{ingredients.length} produit(s) au total</span>
            </div>
          </section>

          {/* Historique */}
          <section className="inventory-panel history-panel">
            <div className="inventory-heading">
              <div>
                <span className="section-kicker">
                  SUIVI DE VOTRE STOCK
                </span>

                <h2>Historique de l'inventaire</h2>

                <p>
                  Retrouvez les dernières activités enregistrées pour
                  vos ingrédients.
                </p>
              </div>
            </div>

            {historyItems.length > 0 ? (
              <div className="history-list">
                {historyItems.map((item) => (
                  <article
                    className="history-item"
                    key={item.id}
                  >
                    <IngredientThumb
                      name={item.ingredient_name}
                      className="history-icon"
                    />

                    <div>
                      <strong>{item.ingredient_name}</strong>
                      <p>
                        {ACTION_LABELS[item.action] || item.action}
                      </p>

                      {item.description && (
                        <p>{item.description}</p>
                      )}
                    </div>

                    <time dateTime={item.created_at}>
                      {new Date(item.created_at).toLocaleString("fr-FR")}
                    </time>
                  </article>
                ))}
              </div>
            ) : (
              <div className="history-empty">
                <span>🕘</span>
                <h3>Aucune activité enregistrée</h3>
                <p>
                  Les ajouts, modifications et suppressions
                  apparaîtront ici.
                </p>
              </div>
            )}
          </section>

          {/* Pied de page */}
          <footer className="ingredients-footer">
            <span>© 2026 FrigLab. Tous droits réservés.</span>
            <span>Une cuisine plus intelligente, chaque jour.</span>
          </footer>
        </main>
      </div>
    </div>
  );
}

export default Ingredients;











