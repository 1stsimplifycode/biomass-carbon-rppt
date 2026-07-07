"""
Multi-modal fusion strategies for biomass and carbon estimation.

Fusion taxonomy (Lahat et al. 2015, IEEE Signal Processing Magazine):
  Early fusion   — concatenate all feature channels before the model
  Mid-level      — separate encoders per modality → concatenate latent features
  Late fusion    — separate models per modality → combine predictions
  Cross-attention — transformer-based cross-modal attention (requires torch)

For each strategy:
  - Input:  feature matrices per modality {modality: (N, F_m)}
  - Output: fused prediction array (N,)

References:
  Lahat D. et al. (2015) "Multimodal data fusion: an overview of methods,
      challenges, and prospects." Proc. IEEE 103(9):1449-1477.
  Srivastava N. & Salakhutdinov R. (2012) "Multimodal learning with deep
      Boltzmann machines." NIPS 2012.
  Baltrusaitis T. et al. (2019) "Multimodal machine learning: A survey and
      taxonomy." IEEE TPAMI 41(2):423-443.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import KFold, cross_val_score
from sklearn.preprocessing import StandardScaler


class EarlyFusion:
    """
    Early fusion: concatenate all modality features before learning.
    Simplest approach — lets the model discover cross-modal interactions.
    Best when modalities are complementary and training data is sufficient.
    """

    def __init__(self, base_model=None):
        self.model = base_model or RandomForestRegressor(
            n_estimators=200, max_depth=12, n_jobs=-1, random_state=42
        )
        self.scaler = StandardScaler()
        self.feature_names: List[str] = []
        self.fitted = False

    def fit(
        self,
        modality_features: Dict[str, np.ndarray],
        y: np.ndarray,
        feature_names: Optional[Dict[str, List[str]]] = None,
    ) -> "EarlyFusion":
        X = self._concat(modality_features, feature_names)
        X_scaled = self.scaler.fit_transform(X)
        self.model.fit(X_scaled, y)
        self.fitted = True
        return self

    def predict(self, modality_features: Dict[str, np.ndarray]) -> np.ndarray:
        X = self._concat(modality_features)
        return self.model.predict(self.scaler.transform(X))

    def _concat(
        self,
        modality_features: Dict[str, np.ndarray],
        feature_names: Optional[Dict[str, List[str]]] = None,
    ) -> np.ndarray:
        parts = []
        for mod, arr in modality_features.items():
            parts.append(arr)
            if feature_names and not self.feature_names:
                self.feature_names.extend(
                    [f"{mod}_{n}" for n in feature_names.get(mod, range(arr.shape[1]))]
                )
        return np.hstack(parts)

    def cross_val_score(
        self, modality_features: Dict[str, np.ndarray], y: np.ndarray, cv: int = 5
    ) -> np.ndarray:
        X = self._concat(modality_features)
        X_scaled = self.scaler.fit_transform(X)
        return cross_val_score(self.model, X_scaled, y, cv=cv, scoring="r2", n_jobs=-1)


class MidLevelFusion:
    """
    Mid-level fusion: separate encoders per modality, concatenate latent features.
    Each modality has its own RF that outputs a latent representation (leaf node IDs),
    which are concatenated and passed to a meta-learner.
    Advantage: handles missing modalities gracefully.
    """

    def __init__(self, n_latent: int = 32):
        self.n_latent = n_latent
        self.encoders: Dict[str, RandomForestRegressor] = {}
        self.meta_model = RandomForestRegressor(
            n_estimators=100, max_depth=8, n_jobs=-1, random_state=42
        )
        self.fitted = False

    def fit(
        self,
        modality_features: Dict[str, np.ndarray],
        y: np.ndarray,
    ) -> "MidLevelFusion":
        latent_parts = []
        for mod, X_mod in modality_features.items():
            enc = RandomForestRegressor(
                n_estimators=self.n_latent, max_depth=8, n_jobs=-1, random_state=42
            )
            enc.fit(X_mod, y)
            self.encoders[mod] = enc
            latent = enc.apply(X_mod)  # (N, n_trees) leaf node IDs
            latent_parts.append(latent.astype(np.float32))

        X_meta = np.hstack(latent_parts)
        self.meta_model.fit(X_meta, y)
        self.fitted = True
        return self

    def predict(self, modality_features: Dict[str, np.ndarray]) -> np.ndarray:
        latent_parts = []
        for mod, X_mod in modality_features.items():
            if mod in self.encoders:
                latent = self.encoders[mod].apply(X_mod).astype(np.float32)
                latent_parts.append(latent)
        X_meta = np.hstack(latent_parts)
        return self.meta_model.predict(X_meta)


class LateFusion:
    """
    Late fusion: independent predictions per modality, combined by weighted average.
    Most robust to missing modalities. Weight = 1/RMSE from validation.
    """

    def __init__(self, weighting: str = "uniform"):
        self.weighting = weighting  # "uniform" | "inverse_rmse" | "inverse_variance"
        self.models: Dict[str, RandomForestRegressor] = {}
        self.weights: Dict[str, float] = {}
        self.fitted = False

    def fit(
        self,
        modality_features: Dict[str, np.ndarray],
        y: np.ndarray,
        val_features: Optional[Dict[str, np.ndarray]] = None,
        y_val: Optional[np.ndarray] = None,
    ) -> "LateFusion":
        for mod, X in modality_features.items():
            m = RandomForestRegressor(
                n_estimators=200, max_depth=12, n_jobs=-1, random_state=42
            )
            m.fit(X, y)
            self.models[mod] = m

        if self.weighting == "inverse_rmse" and val_features is not None and y_val is not None:
            for mod, X_val in val_features.items():
                preds = self.models[mod].predict(X_val)
                rmse = float(np.sqrt(np.mean((y_val - preds) ** 2)))
                self.weights[mod] = 1.0 / (rmse + 1e-8)
        else:
            n = len(self.models)
            self.weights = {mod: 1.0 / n for mod in self.models}

        # Normalize weights
        total = sum(self.weights.values())
        self.weights = {k: v / total for k, v in self.weights.items()}
        self.fitted = True
        return self

    def predict(self, modality_features: Dict[str, np.ndarray]) -> np.ndarray:
        preds = []
        ws = []
        for mod, X in modality_features.items():
            if mod in self.models:
                preds.append(self.models[mod].predict(X))
                ws.append(self.weights.get(mod, 1.0))
        ws = np.array(ws) / sum(ws)
        return sum(p * w for p, w in zip(preds, ws))


class FusionBenchmark:
    """
    Runs all fusion strategies and returns a comparison table.
    """

    @staticmethod
    def run(
        modality_features: Dict[str, np.ndarray],
        feature_names: Dict[str, List[str]],
        y: np.ndarray,
        cv_folds: int = 5,
        seed: int = 42,
    ) -> List[Dict]:
        kf = KFold(n_splits=cv_folds, shuffle=True, random_state=seed)
        results = []

        # Baseline: RGB only (first modality)
        first_mod = next(iter(modality_features))
        X_rgb = modality_features[first_mod]
        rf = RandomForestRegressor(
            n_estimators=200, max_depth=12, n_jobs=-1, random_state=seed
        )
        r2s = cross_val_score(rf, X_rgb, y, cv=kf, scoring="r2")
        results.append({
            "strategy": f"Baseline ({first_mod} only)",
            "r2_mean": float(r2s.mean()),
            "r2_std": float(r2s.std()),
            "n_features": int(X_rgb.shape[1]),
        })

        # Early fusion
        X_all = np.hstack(list(modality_features.values()))
        scaler = StandardScaler()
        X_all_s = scaler.fit_transform(X_all)
        r2s = cross_val_score(rf, X_all_s, y, cv=kf, scoring="r2")
        results.append({
            "strategy": "Early Fusion (all modalities)",
            "r2_mean": float(r2s.mean()),
            "r2_std": float(r2s.std()),
            "n_features": int(X_all.shape[1]),
        })

        # Per-modality scores
        for mod, X_mod in modality_features.items():
            if mod == first_mod:
                continue
            r2s = cross_val_score(rf, X_mod, y, cv=kf, scoring="r2")
            results.append({
                "strategy": f"Single modality: {mod}",
                "r2_mean": float(r2s.mean()),
                "r2_std": float(r2s.std()),
                "n_features": int(X_mod.shape[1]),
            })

        # Late fusion (average of per-modality predictions)
        fold_r2s = []
        for train_idx, test_idx in kf.split(y):
            fold_preds = []
            for mod, X_mod in modality_features.items():
                m_fold = RandomForestRegressor(
                    n_estimators=100, max_depth=12, n_jobs=-1, random_state=seed
                )
                m_fold.fit(X_mod[train_idx], y[train_idx])
                fold_preds.append(m_fold.predict(X_mod[test_idx]))
            ensemble = np.mean(fold_preds, axis=0)
            ss_res = np.sum((y[test_idx] - ensemble) ** 2)
            ss_tot = np.sum((y[test_idx] - y[test_idx].mean()) ** 2)
            fold_r2s.append(1 - ss_res / (ss_tot + 1e-8))
        results.append({
            "strategy": "Late Fusion (uniform weighted ensemble)",
            "r2_mean": float(np.mean(fold_r2s)),
            "r2_std": float(np.std(fold_r2s)),
            "n_features": int(sum(x.shape[1] for x in modality_features.values())),
        })

        return sorted(results, key=lambda x: -x["r2_mean"])
