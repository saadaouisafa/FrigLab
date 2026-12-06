from datetime import datetime, timezone

import numpy as np

from django.core.management.base import BaseCommand, CommandError

from recipes.ml.dataset import generate_dataset
from recipes.ml.features import FEATURE_NAMES, feature_vector
from recipes.ml.ranker import save_model


class Command(BaseCommand):
    help = (
        "Génère le dataset synthétique et entraîne le modèle de classement "
        "des recettes (second modèle de Frig'Lab)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--samples",
            type=int,
            default=20000,
            help="Nombre de lignes du dataset synthétique (défaut : 20000)."
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=42,
            help="Graine aléatoire du dataset (défaut : 42)."
        )

    def handle(self, *args, **options):
        from sklearn.ensemble import HistGradientBoostingRegressor
        from sklearn.metrics import mean_absolute_error, r2_score
        from sklearn.model_selection import train_test_split

        samples = options["samples"]
        seed = options["seed"]

        if samples < 200:
            raise CommandError("--samples doit être supérieur ou égal à 200.")

        self.stdout.write("Génération du dataset synthétique...")

        features_rows, labels = generate_dataset(samples=samples, seed=seed)

        matrix = np.array(
            [feature_vector(row) for row in features_rows],
            dtype=float
        )
        targets = np.array(labels, dtype=float)

        x_train, x_test, y_train, y_test = train_test_split(
            matrix,
            targets,
            test_size=0.2,
            random_state=seed
        )

        self.stdout.write(f"Entraînement sur {len(x_train)} lignes...")

        model = HistGradientBoostingRegressor(
            max_iter=300,
            learning_rate=0.08,
            max_depth=6,
            l2_regularization=0.2,
            random_state=seed
        )

        model.fit(x_train, y_train)

        predictions = model.predict(x_test)
        mae = float(mean_absolute_error(y_test, predictions))
        r2 = float(r2_score(y_test, predictions))

        train_predictions = model.predict(x_train)
        train_mae = float(mean_absolute_error(y_train, train_predictions))

        baseline = float(np.mean(np.abs(y_test - np.mean(y_train))))

        metadata = {
            "model": "HistGradientBoostingRegressor",
            "target": "relevance_score_0_100",
            "samples": samples,
            "train_samples": int(len(x_train)),
            "test_samples": int(len(x_test)),
            "seed": seed,
            "mae": round(mae, 3),
            "train_mae": round(train_mae, 3),
            "baseline_mae": round(baseline, 3),
            "r2": round(r2, 4),
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "feature_importance": self._permutation_importance(
                model, x_test, y_test
            ),
        }

        model_path, metadata_path = save_model(model, metadata)

        self.stdout.write(self.style.SUCCESS(
            f"Modèle entraîné : MAE {mae:.2f} (baseline {baseline:.2f}), "
            f"R2 {r2:.3f}."
        ))
        self.stdout.write(f"Artefact : {model_path}")
        self.stdout.write(f"Métadonnées : {metadata_path}")

    def _permutation_importance(self, model, x_test, y_test):
        """
        Importance par permutation, limitée aux variables les plus utiles.
        Coût maîtrisé : 3 permutations par variable sur un échantillon.
        """
        import random

        rng = random.Random(0)
        subset_size = min(500, len(x_test))
        indices = rng.sample(range(len(x_test)), subset_size)

        x_subset = x_test[indices]
        y_subset = y_test[indices]
        base_error = float(np.mean(np.abs(y_subset - model.predict(x_subset))))

        importances = {}

        for position, name in enumerate(FEATURE_NAMES):
            shuffled = x_subset.copy()
            values = shuffled[:, position]
            rng.shuffle(values)
            shuffled[:, position] = values

            error = float(np.mean(np.abs(y_subset - model.predict(shuffled))))
            importances[name] = round(error - base_error, 4)

        ordered = sorted(
            importances.items(),
            key=lambda item: item[1],
            reverse=True
        )

        return [
            {"feature": name, "importance": value}
            for name, value in ordered[:10]
        ]
