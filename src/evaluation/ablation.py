"""
Ablation study runner — measures impact of removing pipeline components.
"""
from typing import Any, Callable, Dict, List, Optional

import numpy as np
from sklearn.model_selection import KFold

from src.evaluation.metrics import RegressionMetrics, ClassificationMetrics
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class AblationStudy:
    """
    Systematic ablation: disable one component at a time and measure delta metric.

    Ablation variants for biomass modeling:
        1. Full model (all features + species)
        2. No species info (species-agnostic)
        3. No NDVI/spectral features (geometry only)
        4. No crown geometry (spectral only)
        5. No uncertainty propagation
    """

    def __init__(self, metric_fn: Callable = None, higher_is_better: bool = True):
        self.metric_fn = metric_fn or (lambda yt, yp: RegressionMetrics.compute_all(yt, yp)["r2"])
        self.higher_is_better = higher_is_better
        self.results: Dict[str, float] = {}

    def run(
        self,
        X_full: np.ndarray,
        y: np.ndarray,
        feature_names: List[str],
        model_class,
        ablations: Optional[Dict[str, List[str]]] = None,
        cv: int = 5,
    ) -> Dict[str, float]:
        """
        Run ablation for each feature group removal.

        Args:
            X_full:        full feature matrix (N, D)
            y:             targets
            feature_names: column names for X_full
            model_class:   class with fit(X, y) and predict(X) methods
            ablations:     dict {ablation_name: [feature_prefixes_to_drop]}
            cv:            number of CV folds

        Returns:
            dict of {ablation_name: metric_value}
        """
        if ablations is None:
            ablations = {
                "full_model": [],
                "no_species": ["species_"],
                "no_spectral": ["ndvi_", "evi_", "exg_", "vari_", "gli_"],
                "no_geometry": ["area_", "diameter_", "perimeter_", "circularity",
                                "compactness", "elongation", "bbox_", "aspect_"],
            }

        kf = KFold(n_splits=cv, shuffle=True, random_state=42)

        for ablation_name, drop_prefixes in ablations.items():
            if drop_prefixes:
                keep_cols = [
                    i for i, name in enumerate(feature_names)
                    if not any(name.startswith(pfx) for pfx in drop_prefixes)
                ]
            else:
                keep_cols = list(range(X_full.shape[1]))

            X_abl = X_full[:, keep_cols]
            scores = []

            for train_idx, val_idx in kf.split(X_abl):
                model = model_class()
                model.fit(X_abl[train_idx], y[train_idx])
                y_pred = model.predict(X_abl[val_idx])
                scores.append(self.metric_fn(y[val_idx], y_pred))

            self.results[ablation_name] = float(np.mean(scores))
            logger.info(
                f"Ablation [{ablation_name}]: {self.metric_fn.__name__ if hasattr(self.metric_fn, '__name__') else 'metric'} = {self.results[ablation_name]:.4f}"
            )

        return self.results

    def delta_table(self, baseline_key: str = "full_model") -> Dict[str, float]:
        """Compute delta (full - ablated) for each variant."""
        baseline = self.results.get(baseline_key, 0.0)
        return {
            k: round(baseline - v, 4) if self.higher_is_better else round(v - baseline, 4)
            for k, v in self.results.items()
            if k != baseline_key
        }

    def report(self, baseline_key: str = "full_model") -> str:
        """Human-readable ablation report."""
        baseline = self.results.get(baseline_key, 0.0)
        lines = [
            "=== Ablation Study Results ===",
            f"Baseline ({baseline_key}): {baseline:.4f}",
            "",
            f"{'Ablation':<30} {'Score':>10} {'Δ from baseline':>18}",
            "-" * 62,
        ]
        for k, v in self.results.items():
            if k == baseline_key:
                continue
            delta = baseline - v if self.higher_is_better else v - baseline
            lines.append(f"{k:<30} {v:>10.4f} {delta:>+18.4f}")
        return "\n".join(lines)
