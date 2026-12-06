
import { useCallback, useEffect, useMemo, useState } from "react";
import Navbar from "../components/Navbar";
import Sidebar from "../components/Sidebar";
import FoodThumb from "../components/FoodThumb";
import api from "../services/api";
import "./ShoppingList.css";

const EMPTY_FORM = {
  name: "",
  quantity: "1",
  unit: "pièce",
  estimated_price: ""
};

function ShoppingList() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);

  // Charger les produits
  const getItems = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("shopping-items/");
      const data = response.data;

      setItems(
        Array.isArray(data)
          ? data
          : data.results || data.items || []
      );
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        "Impossible de charger la liste. Vérifiez que l'API Django est démarrée."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    getItems();
  }, [getItems]);

  // Ouvrir le formulaire d'ajout
  const openAddModal = () => {
    setEditingItem(null);
    setForm(EMPTY_FORM);
    setError("");
    setModalOpen(true);
  };

  // Ouvrir le formulaire de modification
  const openEditModal = (item) => {
    setEditingItem(item);

    setForm({
      name: item.name || "",
      quantity: String(item.quantity ?? 1),
      unit: item.unit || "pièce",
      estimated_price: item.estimated_price ?? ""
    });

    setError("");
    setModalOpen(true);
  };

  // Fermer la fenêtre
  const closeModal = () => {
    if (saving) return;

    setModalOpen(false);
    setEditingItem(null);
    setForm(EMPTY_FORM);
  };

  // Modifier les champs
  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value
    }));
  };

  // Ajouter ou modifier un produit
  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!form.name.trim()) {
      setError("Veuillez saisir le nom du produit.");
      return;
    }

    if (
      !Number.isFinite(Number(form.quantity)) ||
      Number(form.quantity) <= 0
    ) {
      setError("La quantité doit être supérieure à zéro.");
      return;
    }

    if (
      form.estimated_price !== "" &&
      (
        !Number.isFinite(Number(form.estimated_price)) ||
        Number(form.estimated_price) < 0
      )
    ) {
      setError("Le prix estimé doit être un nombre positif ou nul.");
      return;
    }

    const payload = {
      name: form.name.trim(),
      quantity: Number(form.quantity),
      unit: form.unit.trim(),
      estimated_price:
        form.estimated_price === ""
          ? null
          : Number(form.estimated_price)
    };

    setSaving(true);
    setError("");

    try {
      if (editingItem) {
        await api.patch(
          `shopping-items/${editingItem.id}/`,
          payload
        );

        setNotice("Produit modifié avec succès.");
      } else {
        await api.post("shopping-items/", payload);

        setNotice("Produit ajouté à votre liste.");
      }

      setModalOpen(false);
      setEditingItem(null);
      setForm(EMPTY_FORM);

      await getItems();

      window.setTimeout(() => setNotice(""), 3000);

    } catch (err) {
      const data = err.response?.data;

      setError(
        typeof data === "object"
          ? Object.values(data).flat().join(" ")
          : "Une erreur est survenue lors de l'enregistrement."
      );
    } finally {
      setSaving(false);
    }
  };

  // Cocher / décocher un produit acheté
  const togglePurchased = async (item) => {
    try {
      const response = await api.patch(
        `shopping-items/${item.id}/`,
        {
          is_purchased: !item.is_purchased
        }
      );

      setItems((current) =>
        current.map((entry) =>
          entry.id === item.id ? response.data : entry
        )
      );

    } catch {
      setError("Impossible de mettre à jour le statut du produit.");
    }
  };

  // Supprimer un produit
  const deleteItem = async (item) => {
    if (
      !window.confirm(
        `Supprimer « ${item.name} » de la liste ?`
      )
    ) {
      return;
    }

    try {
      await api.delete(`shopping-items/${item.id}/`);

      setItems((current) =>
        current.filter((entry) => entry.id !== item.id)
      );

      setNotice("Produit supprimé.");

      window.setTimeout(() => setNotice(""), 3000);

    } catch {
      setError("Impossible de supprimer ce produit.");
    }
  };

  // Recherche et filtrage
  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      const matchesFilter =
        filter === "all" ||
        (filter === "pending" && !item.is_purchased) ||
        (filter === "purchased" && item.is_purchased);

      const matchesSearch = item.name
        .toLowerCase()
        .includes(search.toLowerCase());

      return matchesFilter && matchesSearch;
    });
  }, [items, filter, search]);

  // Statistiques
  const pendingCount = items.filter(
    (item) => !item.is_purchased
  ).length;

  const purchasedCount = items.length - pendingCount;

  const totalBudget = items.reduce(
    (sum, item) =>
      sum +
      (Number(item.estimated_price) || 0) *
      (Number(item.quantity) || 0),
    0
  );

  const currency = (value) =>
    new Intl.NumberFormat("fr-FR", {
      style: "currency",
      currency: "TND",
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    }).format(value);

  return (
    <div className="shopping-layout">

      <Sidebar />

      <div className="shopping-main">

        <Navbar />

        <main className="shopping-content">

          {/* Header */}
          <div className="shopping-heading">

            <div>
              <span className="shopping-eyebrow">
                ORGANISATION QUOTIDIENNE
              </span>

              <h1>Liste de courses</h1>

              <p>
                Préparez vos achats et suivez les produits déjà achetés.
              </p>
            </div>

            <button
              className="shopping-primary-btn"
              onClick={openAddModal}
            >
              <span>＋</span>
              Ajouter un produit
            </button>

          </div>

          {notice && (
            <div className="shopping-notice">
              {notice}
            </div>
          )}

          {error && !modalOpen && (
            <div className="shopping-error">
              {error}
            </div>
          )}

          {/* Statistiques */}
          <section className="shopping-stats">

            <article className="shopping-stat-card">
              <span className="shopping-stat-icon green">
                🛒
              </span>

              <div>
                <span className="shopping-stat-label">
                  Total des produits
                </span>

                <strong>{items.length}</strong>
              </div>
            </article>

            <article className="shopping-stat-card">
              <span className="shopping-stat-icon orange">
                ◷
              </span>

              <div>
                <span className="shopping-stat-label">
                  À acheter
                </span>

                <strong>{pendingCount}</strong>
              </div>
            </article>

            <article className="shopping-stat-card">
              <span className="shopping-stat-icon blue">
                ✓
              </span>

              <div>
                <span className="shopping-stat-label">
                  Déjà achetés
                </span>

                <strong>{purchasedCount}</strong>
              </div>
            </article>

            <article className="shopping-stat-card">
              <span className="shopping-stat-icon purple">
                ₮
              </span>

              <div>
                <span className="shopping-stat-label">
                  Budget estimé
                </span>

                <strong>{currency(totalBudget)}</strong>
              </div>
            </article>

          </section>

          {/* Liste des produits */}
          <section className="shopping-list-panel">

            <div className="shopping-panel-top">

              <div>
                <h2>Ma liste</h2>

                <p>
                  {pendingCount} produit
                  {pendingCount !== 1 ? "s" : ""}
                  {" "}restant
                  {pendingCount !== 1 ? "s" : ""}
                  {" "}à acheter
                </p>
              </div>

              <div className="shopping-search">

                <span>⌕</span>

                <input
                  type="search"
                  placeholder="Rechercher un produit..."
                  value={search}
                  onChange={(event) =>
                    setSearch(event.target.value)
                  }
                />

              </div>

            </div>

            {/* Filtres */}
            <div
              className="shopping-filters"
              role="tablist"
              aria-label="Filtrer les produits"
            >

              <button
                className={filter === "all" ? "active" : ""}
                onClick={() => setFilter("all")}
              >
                Tous <span>{items.length}</span>
              </button>

              <button
                className={filter === "pending" ? "active" : ""}
                onClick={() => setFilter("pending")}
              >
                À acheter <span>{pendingCount}</span>
              </button>

              <button
                className={filter === "purchased" ? "active" : ""}
                onClick={() => setFilter("purchased")}
              >
                Achetés <span>{purchasedCount}</span>
              </button>

            </div>

            {/* Contenu */}
            {loading ? (

              <div className="shopping-empty">
                <div className="shopping-loader" />
                Chargement de votre liste...
              </div>

            ) : filteredItems.length === 0 ? (

              <div className="shopping-empty">

                <div className="shopping-empty-icon">
                  🧺
                </div>

                <h3>
                  {search
                    ? "Aucun résultat"
                    : "Votre liste est vide"}
                </h3>

                <p>
                  {search
                    ? "Essayez avec un autre nom de produit."
                    : "Ajoutez votre premier produit pour organiser vos courses."}
                </p>

                {!search && (
                  <button
                    className="shopping-primary-btn"
                    onClick={openAddModal}
                  >
                    Ajouter un produit
                  </button>
                )}

              </div>

            ) : (

              <div className="shopping-table-wrap">

                <table className="shopping-table">

                  <thead>
                    <tr>
                      <th>Produit</th>
                      <th>Quantité</th>
                      <th>Prix unitaire estimé</th>
                      <th>Statut</th>
                      <th>Actions</th>
                    </tr>
                  </thead>

                  <tbody>

                    {filteredItems.map((item) => (

                      <tr
                        key={item.id}
                        className={
                          item.is_purchased
                            ? "is-purchased"
                            : ""
                        }
                      >

                        <td>
                          <label className="shopping-product-cell">

                            <input
                              type="checkbox"
                              checked={Boolean(item.is_purchased)}
                              onChange={() =>
                                togglePurchased(item)
                              }
                            />

                            <span className="shopping-check-custom" />

                            <FoodThumb name={item.name} />

                            <span className="shopping-product-name">
                              {item.name}
                            </span>

                          </label>
                        </td>

                        <td>
                          {item.quantity} {item.unit}
                        </td>

                        <td>
                          {item.estimated_price == null
                            ? "—"
                            : currency(Number(item.estimated_price))}
                        </td>

                        <td>
                          <span
                            className={`shopping-status ${
                              item.is_purchased ? "done" : "todo"
                            }`}
                          >
                            {item.is_purchased
                              ? "Acheté"
                              : "À acheter"}
                          </span>
                        </td>

                        <td>

                          <div className="shopping-actions">

                            <button
                              title="Modifier"
                              aria-label={`Modifier ${item.name}`}
                              onClick={() => openEditModal(item)}
                            >
                              ✎
                            </button>

                            <button
                              title="Supprimer"
                              aria-label={`Supprimer ${item.name}`}
                              className="delete"
                              onClick={() => deleteItem(item)}
                            >
                              ⌫
                            </button>

                          </div>

                        </td>

                      </tr>

                    ))}

                  </tbody>

                </table>

              </div>

            )}

            <div className="shopping-panel-footer">

              <span>
                {items.length} produit
                {items.length !== 1 ? "s" : ""}
                {" "}dans la liste
              </span>

              <strong>
                Budget estimé : {currency(totalBudget)}
              </strong>

            </div>

          </section>

        </main>

      </div>

      {/* Popup ajout / modification */}
      {modalOpen && (

        <div
          className="shopping-modal-overlay"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              closeModal();
            }
          }}
        >

          <section
            className="shopping-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="shopping-modal-title"
          >

            <div className="shopping-modal-header">

              <div>

                <span className="shopping-modal-kicker">
                  VOTRE LISTE DE COURSES
                </span>

                <h2 id="shopping-modal-title">
                  {editingItem
                    ? "Modifier le produit"
                    : "Ajouter un produit"}
                </h2>

                <p>
                  Renseignez les informations de votre produit.
                </p>

              </div>

              <button
                className="shopping-modal-close"
                onClick={closeModal}
                aria-label="Fermer"
              >
                ×
              </button>

            </div>

            <form onSubmit={handleSubmit}>

              <label className="shopping-field">
                Nom du produit

                <input
                  name="name"
                  value={form.name}
                  onChange={handleChange}
                  placeholder="Ex. Tomates"
                  autoFocus
                  required
                />
              </label>

              <div className="shopping-form-row">

                <label className="shopping-field">
                  Quantité

                  <input
                    name="quantity"
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={form.quantity}
                    onChange={handleChange}
                    required
                  />
                </label>

                <label className="shopping-field">
                  Unité

                  <select
                    name="unit"
                    value={form.unit}
                    onChange={handleChange}
                  >
                    <option value="pièce">Pièce(s)</option>
                    <option value="kg">Kilogramme(s)</option>
                    <option value="g">Gramme(s)</option>
                    <option value="L">Litre(s)</option>
                    <option value="ml">Millilitre(s)</option>
                    <option value="paquet">Paquet(s)</option>
                    <option value="boîte">Boîte(s)</option>
                  </select>
                </label>

              </div>

              <label className="shopping-field">
                Prix unitaire estimé (TND)

                <input
                  name="estimated_price"
                  type="number"
                  min="0"
                  step="0.001"
                  value={form.estimated_price}
                  onChange={handleChange}
                  placeholder="Ex. 3.500"
                />
              </label>

              <p className="shopping-field-hint">
                Le prix est facultatif. Il sert à calculer le budget estimé.
              </p>

              {error && (
                <div className="shopping-error">
                  {error}
                </div>
              )}

              <div className="shopping-modal-actions">

                <button
                  type="button"
                  className="shopping-cancel-btn"
                  onClick={closeModal}
                  disabled={saving}
                >
                  Annuler
                </button>

                <button
                  type="submit"
                  className="shopping-primary-btn"
                  disabled={saving}
                >
                  {saving
                    ? "Enregistrement..."
                    : editingItem
                      ? "Enregistrer les modifications"
                      : "Ajouter à la liste"}
                </button>

              </div>

            </form>

          </section>

        </div>

      )}

    </div>
  );
}

export default ShoppingList;
