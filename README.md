\# FrigLab



Application web intelligente permettant de détecter des ingrédients alimentaires à partir d'images et de faciliter la gestion des recettes et des listes de courses.



\## Technologies utilisées



\- \*\*Backend :\*\* Python, Django, Django REST Framework

\- \*\*Frontend :\*\* React, Vite, Axios

\- \*\*Base de données :\*\* PostgreSQL

\- \*\*Intelligence artificielle :\*\* YOLO11 (Ultralytics)

\- \*\*Authentification :\*\* JWT



\## Prérequis



Avant de commencer, installer :



\- Python

\- Node.js et npm

\- PostgreSQL

\- Git



\## Installation et configuration



\### 1. Cloner le projet



```bash

git clone https://github.com/balsem16/FrigLab.git

cd FrigLab

```



\### 2. Configurer le Backend



Créer un environnement virtuel :



```bash

python -m venv venv

```



Activer l'environnement sous Windows :



```powershell

venv\\Scripts\\activate

```



Installer les dépendances :



```bash

pip install -r requirements.txt

```



\### 3. Configurer la base de données PostgreSQL



1\. Ouvrir PostgreSQL avec pgAdmin.

2\. Créer une base de données nommée `friglab\_db`.

3\. Copier le fichier `.env.example` et le renommer en `.env`.

4\. Modifier les informations de connexion selon votre configuration PostgreSQL.



\### 4. Configurer le fichier `.env`



Exemple :



```env

SECRET\_KEY=generate\_your\_own\_secret\_key

DB\_NAME=friglab\_db

DB\_USER=postgres

DB\_PASSWORD=your\_postgresql\_password

DB\_HOST=localhost

DB\_PORT=5432

```



\*\*Important :\*\* Chaque développeur doit utiliser ses propres identifiants PostgreSQL et générer sa propre clé secrète Django. Ne jamais publier le fichier `.env` sur GitHub.



\### 5. Appliquer les migrations



À la racine du projet :



```bash

python manage.py migrate

```



\### 6. Lancer le Backend



```bash

python manage.py runserver

```



Le Backend sera accessible à :



http://127.0.0.1:8000/



\### 7. Configurer le Frontend



Ouvrir un deuxième terminal :



```bash

cd frontend

npm install

```



\### 8. Lancer le Frontend



```bash

npm run dev

```



Le Frontend sera accessible à :



http://localhost:5173/



\## Modèle d'intelligence artificielle



Le modèle YOLO utilisé pour la détection des ingrédients est situé dans :



```text

ingredients/ai/weights/best.pt

```



Ce fichier est inclus dans le dépôt GitHub.



\## Structure du projet



```text

FrigLab/

├── accounts/

├── config/

├── ingredients/

│   └── ai/

│       └── weights/

│           └── best.pt

├── recipes/

├── shopping/

├── frontend/

├── ml\_training/

├── manage.py

├── requirements.txt

├── .env.example

└── README.md

```



\## Remarques



\- Vérifier que PostgreSQL est démarré avant de lancer Django.

\- Lancer le Backend et le Frontend dans deux terminaux différents.

\- Ne jamais partager le fichier `.env`.

\- Chaque développeur doit créer son propre fichier `.env` localement.


## Couverture du Product Backlog

| ID | User Story | État | Implémentation |
| --- | --- | --- | --- |
| US-01 | Créer un compte et se connecter | Fait | `accounts` (JWT), pages `Login` / `Register` |
| US-02 | Ajouter, modifier, supprimer des ingrédients | Fait | `ingredients` (CRUD + historique), page `Ingredients` |
| US-03 | Prendre ou importer une photo du réfrigérateur | Fait | `POST /api/ingredients/detect/` (YOLO11), scanner photo |
| US-04 | Saisir manuellement une liste d'ingrédients | Fait | `POST /api/ingredients/`, formulaire d'ajout |
| US-05 | Vérifier et corriger les ingrédients détectés | Fait | `POST /api/ingredients/confirm-detections/`, panneau de vérification |
| US-06 | Renseigner ses préférences et restrictions | Fait | modèle `FoodProfile`, `GET/PATCH /api/accounts/food-profile/`, onglet « Profil alimentaire » |
| US-07 | Obtenir trois suggestions de recettes | Fait | `GET /api/recipes/suggestions/?limit=3` (moteur de scoring) |
| US-08 | Consulter les étapes et les informations nutritionnelles | Fait | `GET /api/recipes/<id>/` (étapes + nutrition par portion), fiche recette |
| US-09 | Consulter les ingrédients manquants | Fait | champ `missing` de la fiche recette + `POST /api/recipes/<id>/shopping-list/` |
| US-10 | Retrouver les recettes consultées | Fait | modèle `RecipeHistory`, `GET /api/recipes/history/`, section « Recettes consultées » |

## API des recettes et du profil alimentaire

| Méthode | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/accounts/food-profile/` | Profil alimentaire de l'utilisateur (créé à la demande) |
| PATCH | `/api/accounts/food-profile/` | Mise à jour du régime, des allergies, restrictions et objectifs |
| GET | `/api/recipes/` | Toutes les recettes classées par compatibilité |
| GET | `/api/recipes/suggestions/?limit=3&category=dinner` | Suggestions personnalisées (US-07) |
| GET | `/api/recipes/<id>/` | Fiche recette complète et enregistrement de la consultation |
| POST | `/api/recipes/<id>/shopping-list/` | Ajoute les ingrédients manquants à la liste de courses |
| GET | `/api/recipes/history/` | Recettes consultées |
| DELETE | `/api/recipes/history/<id>/` | Retire une recette de l'historique |

### Adresses servies par le backend

| URL | Contenu |
| --- | --- |
| `/` | Page d'accueil Django : état du serveur, points d'entrée de l'API et lien vers l'interface React |
| `/favicon.ico` et `/favicon.png` | Icône du site servie par le backend (évite le 404 automatique des navigateurs) |
| `/admin/` | Administration Django |
| `/api/...` | API REST |

L'interface React reste servie par Vite (`npm run dev`, port 5173). Le backend ne
sert donc pas le frontend : ouvrir `http://127.0.0.1:8000/` affiche la page
d'accueil de l'API, pas l'application.

### Charger le catalogue de recettes

```bash
python manage.py seed_recipes
```

La commande est idempotente : elle crée les 15 recettes livrées ou met à jour
celles qui existent déjà. L'option `--reset` supprime les recettes qui ne font
pas partie du catalogue.

### Mode de développement sans PostgreSQL

Le fichier `.env` accepte `DB_ENGINE` :

```env
DB_ENGINE=sqlite
```

Avec cette valeur, la base `db.sqlite3` est utilisée et le projet démarre sans
PostgreSQL. Sans cette variable, la configuration PostgreSQL du `.env`
(`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`) est utilisée.

### Compte de démonstration

Le script `create_test_account.py` crée (ou réinitialise) un compte prêt à
tester : profil alimentaire renseigné, objectifs nutritionnels calculés et six
ingrédients dans l'inventaire.

```bash
python manage.py shell -c "exec(open('create_test_account.py', encoding='utf-8').read())"
```

| Identifiant | Mot de passe |
| --- | --- |
| `test` | `FrigLab2026!` |

Le script est idempotent : le relancer remet le mot de passe et l'inventaire du
compte à leur état initial.

### Fonctionnement du moteur de recommandation

1. Les ingrédients de l'inventaire sont normalisés (accents, pluriels) et
   ramenés à une même clé, ce qui permet de relier les noms anglais du modèle
   YOLO (`tomato`) aux noms français des recettes (`Tomate`).
2. Les recettes incompatibles avec le régime, le temps de préparation maximum,
   les allergies ou les restrictions sont écartées.
3. Chaque recette restante reçoit un score de compatibilité : pourcentage
   d'ingrédients requis présents dans l'inventaire (les produits de base comme
   le sel ou l'huile sont considérés comme disponibles), avec un bonus pour les
   ingrédients facultatifs et une pénalité pour les aliments non appréciés.
4. Les trois meilleures recettes sont retournées avec leurs ingrédients
   disponibles et manquants.

### Tests

```bash
python manage.py test accounts recipes
```

Pour lancer la détection sur une image locale (script manuel, hors suite de tests) :

```bash
python run_detector.py test_fridge.jpg
```

## Architecture IA : deux modèles

Frig'Lab s'appuie sur deux modèles distincts, complémentaires.

### 1. Modèle de détection d'objets (US-03 / US-05)

| Élément | Valeur |
| --- | --- |
| Type | Détection d'objets (YOLO11, Ultralytics) |
| Poids | `ingredients/ai/weights/best.pt` (5,3 Mo) |
| Classes | 84 ingrédients (`ml_training/dataset/data.yaml`) |
| Entraînement | `ml_training/train.py`, dataset Roboflow « Whats in my fridge » |
| Service | `ingredients/ai/detector.py` |
| Endpoint | `POST /api/ingredients/detect/` |
| Sortie | nom, score de confiance, boîte englobante |

Le modèle est chargé paresseusement : l'application Django démarre même si
`ultralytics` n'est pas installé, et l'endpoint renvoie alors un message clair.

#### Réglages d'inférence mesurés

`ingredients/ai/detector.py` expose `DEFAULT_CONF`, `DEFAULT_IMGSZ` et
`DEFAULT_AUGMENT`. Ces valeurs sont issues de `bench_detector.py`, qui compare
plusieurs configurations sur un échantillon du jeu de test (précision / rappel
au niveau des boîtes, IoU ≥ 0,5) :

```bash
python bench_detector.py 40
```

Mesure finale sur 100 images (seuil IoU ≥ 0,5) :

| Configuration | Précision | Rappel | F1 |
| --- | --- | --- | --- |
| 640 / conf 0,25 / sans TTA (ancien réglage) | 0,683 | 0,808 | 0,740 |
| 640 / conf 0,45 / avec TTA | 0,729 | 0,800 | 0,763 |
| **640 / conf 0,55 / avec TTA (retenu)** | **0,786** | **0,780** | **0,783** |

Le réglage retenu supprime **43 % des fausses détections** (92 → 52) au prix de
7 détections correctes perdues (47 → 54 manquées). Comme l'utilisateur valide la
liste avant enregistrement, moins de lignes parasites est plus utile qu'un
rappel marginal. Coût mesuré sur CPU : 0,08 s → 0,16 s par image.

Deuxième enseignement : **augmenter la résolution d'inférence dégrade les
résultats**, parce que le modèle a été entraîné en 640 px (en 1280, F1 tombe à
0,588). Le plafond reste les poids eux-mêmes (YOLO11 nano, 50 époques, mAP50
0,673) : seul un réentraînement plus long, avec un modèle plus gros, peut aller
au-delà.

Deux réglages restent modifiables sans toucher au code, via l'API :

```text
POST /api/ingredients/detect/?conf=0.35&imgsz=640
```

Les détections redondantes (même classe, même objet, IoU ≥ 0,55) sont fusionnées
en conservant la plus sûre, et le résultat est trié par confiance décroissante.
La réponse contient `count` (boîtes), `distinct_count` (aliments distincts) et
les `settings` réellement appliqués.

#### Enchaînement détection → recettes

Dans le panneau « Ingrédients détectés » de la page Ingrédients, le bouton
**« Voir les recettes »** enregistre les détections puis ouvre directement la
page Recettes, qui recalcule les suggestions à partir du nouvel inventaire et
affiche un message de confirmation. Plus besoin de passer par le menu.

#### Analyse détaillée : les photos de réfrigérateur complet

Le modèle est entraîné sur des photos où chaque aliment occupe une grande
part de l'image. Sur une photo de réfrigérateur ouvert, plusieurs dizaines de
produits se partagent 1 000 px : ramenés à 640 px, ils tombent à quelques
dizaines de pixels et passent sous le seuil de détection. Une photo de test
(1 000 × 1 000, épicerie complète) ne rendait que **deux aliments** : banane et
mayonnaise.

Le diagnostic est net : chaque objet, isolé et agrandi, est reconnu.

| Objet isolé et agrandi | Détection |
| --- | --- |
| Pastèque | `watermelon` 78 % |
| Boîte d'œufs | `egg` 48 % |
| Bouteilles de lait | `milk` 53 % |
| Oranges | `orange` 54 % |

Le problème est donc l'échelle, pas les classes. L'analyse détaillée
(`ingredients/ai/slicing.py`) ajoute une passe globale en 1 280 px puis découpe
la photo en tuiles de 385 px agrandies à 640 px, avec 25 % de recouvrement.
Les détections des fenêtres qui se recouvrent sont fusionnées : boîte moyenne
pondérée par le score, et score combiné en « ou » probabiliste
(1 − (1−s₁)(1−s₂)…), si bien qu'un aliment vu dans deux tuiles remonte
au-dessus du seuil alors qu'une hallucination isolée y reste.

Résultat sur la même photo :

| Réglage | Boîtes | Aliments distincts | Temps |
| --- | --- | --- | --- |
| Passe globale (avant) | 2 | 2 | 1,5 s |
| Analyse détaillée | 35 | 11 | 4,1 s |

L'analyse détaillée est **automatique au-delà de 960 px** (1,5 × la taille
d'entrée du modèle) et peut être forcée ou désactivée par la case « Analyse
détaillée » du panneau de scan, ou par `?detail=1` / `?detail=0` sur l'API.
Sous 960 px, elle est sans effet : `plan_tiles` renvoie une seule tuile et le
moteur retombe sur la passe globale.

Ce garde-fou n'est pas décoratif. Découper une image de 640 px en tuiles de
320 px revient à agrandir 2× des objets déjà bien cadrés, et le modèle se met à
halluciner : sur 40 images du jeu de test, le découpage forcé tombe à
P 0,18 / R 0,64 / F1 0,28 contre P 0,78 / R 0,75 / F1 0,76. Mesuré par
`bench_detail.py`.

**Compter juste, pas seulement voir.** La fusion par recouvrement laissait
passer les doublons : deux fenêtres qui encadrent différemment la même pomme
donnent deux boîtes à faible IoU. Un second passage regroupe les boîtes de même
classe dont les centres sont distants de moins de 55 % de leur diagonale
(`CENTER_DEDUPE_FACTOR`). Sur la photo de test :

| Classe | Avant | Après | Objets réels |
| --- | --- | --- | --- |
| `apple` | 11 | 6 | 6 |
| `orange` | 6 | 4 | 4 |
| `banana` | 3 | 1 | 1 |
| `egg` | 2 | 1 | 1 |

Côté interface, les boîtes sont ensuite regroupées par nom : la liste affiche
« 6 pommes », pas six lignes. Les détections sous 50 % de confiance portent la
mention **À vérifier**, pour distinguer d'un coup d'œil ce qui est sûr de ce qui
demande un contrôle.

Limite assumée : l'analyse détaillée augmente le rappel mais laisse des
confusions sémantiques que le seuil ne peut pas trancher — les tiroirs du bas
sont lus `bakingsoda`, les bouteilles de bière `redwine`, les pots `mayonaise`.
Ces classes sont fiables sur le jeu d'entraînement (`almond` : précision 1,0 sur
11 instances) : l'erreur vient du type d'image, pas du réglage. Les services de
vision par API restent la seule voie vers une lecture sémantiquement juste.

#### Changer de moteur de détection

Le plafond du modèle local est atteint : YOLO11 nano, 50 époques, mAP50 0,673.
Sur cette machine (PyTorch CPU, pas de CUDA), un réentraînement n'est pas
envisageable. Deux pistes ont donc été mesurées, puis une seule retenue.

**Fusion de deux points de contrôle (WBF)** — `bench_ensemble.py` fusionne les
boîtes de `friglab_food_detector-3` et de `friglab_food_detector_bbox` sur
100 images du jeu de test :

| Configuration | Précision | Rappel | F1 |
| --- | --- | --- | --- |
| Modèle A seul (0,55 + TTA) | 0,786 | 0,780 | **0,783** |
| Modèle B seul (0,55 + TTA) | 0,738 | 0,665 | 0,700 |
| Fusion A+B (0,45) | 0,689 | 0,788 | 0,735 |
| Fusion A+B (0,55) | 0,772 | 0,747 | 0,759 |
| Fusion A+B (0,65) | 0,790 | 0,678 | 0,730 |

Aucune fusion ne dépasse le modèle A seul : la seconde passe ajoute surtout du
bruit. **La fusion n'est donc pas utilisée.**

**Services de vision par API** — c'est la seule voie qui apporte réellement des
ingrédients que le modèle local ne connaît pas. Trois moteurs sont pris en
charge dans `ingredients/ai/providers.py`, tous avec un palier gratuit :

| Moteur | Clé à renseigner | Remarque |
| --- | --- | --- |
| `gemini` | `GEMINI_API_KEY` | Recommandé : analyse l'image entière, JSON imposé par schéma |
| `groq` | `GROQ_API_KEY` | Llama 4 Scout vision, réponse rapide |
| `openrouter` | `OPENROUTER_API_KEY` + `OPENROUTER_VISION_MODEL` | Plusieurs modèles gratuits au choix |

```bash
# 1. Créer une clé gratuite sur https://aistudio.google.com/api-keys
# 2. La déposer dans .env
echo "DETECTION_ENGINE=gemini" >> .env
echo "GEMINI_API_KEY=AIza..." >> .env

# 3. Vérifier la configuration puis analyser une photo
python check_engine.py --engine liste
python check_engine.py ma_photo.jpg --engine gemini
```

L'interface expose le choix du moteur dès qu'un service est configuré : un
sélecteur apparaît dans le panneau « Scanner mon réfrigérateur », et le moteur
employé est rappelé dans les résultats. Sans clé, seul le modèle local est
proposé et rien ne change pour l'utilisateur.

Points de conception :

- les services externes renvoient des **noms**, pas des coordonnées : la
  réponse contient donc `bounding_box: null` pour ces moteurs ;
- les étiquettes anglaises (`tomato`) ou françaises (`tomate`) sont ramenées aux
  84 classes du modèle local via `recipes.services.recommender`, pour que
  l'inventaire et les recommandations restent cohérents ;
- les pannes (clé invalide, quota, réseau) remontent en **HTTP 502** avec un
  message explicite, sans jamais bloquer l'application ;
- aucune clé n'est journalisée : elle part en paramètre d'URL côté Google, et
  dans l'en-tête `Authorization` côté services compatibles OpenAI.

### 2. Modèle de classement des recettes (US-07 / US-09)

| Élément | Valeur |
| --- | --- |
| Type | Régression supervisée (`HistGradientBoostingRegressor`, scikit-learn) |
| Cible | score de pertinence 0-100 d'une recette pour un utilisateur |
| Variables | 20 variables (`recipes/ml/features.py`) : couverture des ingrédients, adéquation calorique, densité protéique, fibres, sel, temps, régime… |
| Dataset | généré par `recipes/ml/dataset.py` à partir du catalogue de recettes |
| Artefact | `recipes/ml/artifacts/recipe_ranker.pkl` + `recipe_ranker.json` |
| Service | `recipes/ml/ranker.py`, intégré dans `recipes/services/recommender.py` |
| Endpoint | `GET /api/recipes/model/` (métriques et variables) |

**Approche hybride** : les règles filtrent les candidates (régime, allergies,
restrictions, temps de préparation maximum, ingrédients interdits), puis le
modèle ordonne les recettes restantes. Si l'artefact est absent, le moteur
retombe automatiquement sur le score à règles — l'API reste fonctionnelle et
indique `score_source: "rules"`.

#### Entraîner ou réentraîner le modèle

```bash
python manage.py train_recipe_model --samples 20000 --seed 42
```

La commande génère le dataset synthétique (contextes aléatoires d'inventaire,
de profil et d'objectif calorique), entraîne le modèle, mesure la qualité sur
un jeu de test (20 %) et affiche l'importance des variables.

Exemple de run de référence (20 000 lignes, seed 42) :

```text
Entraînement sur 16000 lignes...
Modèle entraîné : MAE 1.94 (baseline 24.47), R2 0.993.
```

Ces valeurs mesurent la fidélité du modèle au barème de pertinence synthétique
(`recipes/ml/dataset.py`) : elles ne constituent pas une évaluation sur des
utilisateurs réels. Avec un historique d'interactions réel, seules les
étiquettes changeraient, le reste de la chaîne (variables, entraînement,
service) restant identique.

## Exécuter les modèles

### Détection d'ingrédients (YOLO11)

Prérequis : `pip install -r requirements.txt` (installe `ultralytics` + `torch`).

```bash
# Script manuel, affiche les détections d'une image
python run_detector.py chemin/vers/photo.jpg

# Ou via l'API, avec le frontend
# POST /api/ingredients/detect/  (multipart, champ "image")
```

Réentraîner (nécessite un GPU CUDA) :

```bash
python ml_training/train.py
```

### Classement des recettes

```bash
# Vérifier l'artefact et lire les métriques
python manage.py shell -c "from recipes.ml.ranker import is_available, metadata; print(is_available(), metadata())"

# Réentraîner
python manage.py train_recipe_model --samples 20000 --seed 42
```

Le modèle est appelé automatiquement par `GET /api/recipes/suggestions/`.
`score_source` vaut `ml` quand la prédiction est utilisée, `rules` en repli.

### Chaîne complète photo → recettes

`demo_pipeline.py` enchaîne les deux modèles sur une image, sans écrire en base :

```bash
python manage.py shell -c "exec(open('demo_pipeline.py', encoding='utf-8').read())"
```

Modifier `IMAGE_PATH` et `USERNAME` en haut du fichier.

## Profil nutritionnel calculé automatiquement

Le module `accounts/services/nutrition.py` estime les besoins à partir des
données morphologiques du profil (âge, sexe, poids, taille, activité, objectif) :

1. métabolisme de base par l'équation de **Mifflin-St Jeor** ;
2. dépense énergétique totale (TDEE) via le facteur d'activité (1,2 → 1,9) ;
3. apport calorique cible ajusté selon l'objectif (−15 % / 0 % / +10 %) ;
4. répartition des macros : protéines 1,6 à 2,0 g/kg, lipides 25 % des
   calories, glucides sur le reste.

Les objectifs sont recalculés automatiquement à chaque modification des
données morphologiques (`PATCH /api/accounts/food-profile/`), exposés en
lecture seule et utilisés par le modèle de classement pour juger de
l'adéquation énergétique d'une recette (`nutrition_fit`).

## Suivi nutritionnel quotidien

Le suivi est accessible de deux façons : par la page **`/nutrition`** du menu
principal (comme Ingrédients, Recettes ou Profil) et par la fenêtre **« Suivi
nutritionnel »**, ouverte depuis le panneau *Nutrition aujourd'hui* du tableau de
bord. Les deux vues partagent le même composant (`NutritionPanel`) : mêmes
données, mêmes interactions. Elles confrontent les repas réellement enregistrés
aux objectifs du profil alimentaire.

| Élément | Contenu |
| --- | --- |
| Anneau central | calories restantes (ou dépassement) par rapport à l'objectif du jour |
| Objectif | pastille *Perte de poids* / *Maintien du poids* / *Prise de poids* et explication associée |
| Profil | métabolisme de base, dépense estimée (TDEE), IMC, nombre d'aliments saisis |
| Macros | protéines, glucides et lipides : grammes restants, consommé / objectif, pourcentage |
| Repas | petit-déjeuner, déjeuner, dîner et collations, avec repère calorique par repas |
| Conseil | message adapté à l'objectif, au reste à consommer et à l'heure de la journée |
| Tendance | histogramme des sept derniers jours et objectif quotidien |

Chaque objectif produit des cibles différentes : par exemple, pour un profil de
65 kg / 168 cm / 30 ans modérément actif, la cible passe de **1 830 kcal**
(perte) à **2 153 kcal** (maintien) puis **2 368 kcal** (prise), avec un apport
protéique de 130 / 104 / 117 g.

### API du suivi nutritionnel

| Méthode | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/nutrition/day/?date=AAAA-MM-JJ` | État complet d'une journée (objectifs, consommé, restes, repas, série 7 jours, conseil) |
| GET | `/api/nutrition/meals/?date=AAAA-MM-JJ` | Repas enregistrés pour une date |
| POST | `/api/nutrition/meals/` | Ajouter un aliment consommé (renvoie la journée recalculée) |
| PATCH | `/api/nutrition/meals/<id>/` | Modifier un aliment enregistré |
| DELETE | `/api/nutrition/meals/<id>/` | Supprimer un aliment (renvoie la journée recalculée) |
| POST | `/api/nutrition/meals/from-recipe/` | Ajouter une recette du catalogue comme repas (`recipe_id`, `meal_type`, `servings`) |

Les repas sont rattachés à leur propriétaire : un utilisateur ne peut ni lire ni
modifier ceux d'un autre compte (filtrage systématique par `user`).
