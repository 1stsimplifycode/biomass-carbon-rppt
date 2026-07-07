"""
Spectral feature extraction per crown: mean/std/percentiles of vegetation indices.
"""
from typing import Dict, List, Optional

import numpy as np

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class SpectralFeatureExtractor:
    """
    Extracts spectral statistics from vegetation index layers within each crown.
    """

    def __init__(self, percentiles: List[int] = [10, 25, 50, 75, 90]):
        self.percentiles = percentiles

    def extract(
        self,
        index_arrays: Dict[str, np.ndarray],
        mask: np.ndarray,
    ) -> Dict[str, float]:
        """
        Compute statistics of each index within the crown mask.

        Args:
            index_arrays: dict of {index_name: 2D array}
            mask: binary mask (H×W), 1=crown pixel

        Returns:
            flat feature dict: {ndvi_mean, ndvi_std, ndvi_p50, ...}
        """
        features = {}
        mask_bool = mask.astype(bool)

        if mask_bool.sum() == 0:
            for name in index_arrays:
                features.update(self._zero_stats(name))
            return features

        for name, arr in index_arrays.items():
            if arr.shape != mask.shape:
                continue
            vals = arr[mask_bool]
            features[f"{name}_mean"] = float(np.nanmean(vals))
            features[f"{name}_std"] = float(np.nanstd(vals))
            features[f"{name}_min"] = float(np.nanmin(vals))
            features[f"{name}_max"] = float(np.nanmax(vals))
            for p in self.percentiles:
                features[f"{name}_p{p}"] = float(np.nanpercentile(vals, p))
            features[f"{name}_range"] = features[f"{name}_max"] - features[f"{name}_min"]
            # Canopy density: fraction above a greenness threshold
            if "ndvi" in name.lower() or "exg" in name.lower():
                features[f"{name}_density"] = float((vals > 0.2).mean())

        return features

    def batch_extract(
        self,
        index_arrays: Dict[str, np.ndarray],
        masks: List[np.ndarray],
    ) -> List[Dict[str, float]]:
        return [self.extract(index_arrays, m) for m in masks]

    def _zero_stats(self, name: str) -> Dict[str, float]:
        keys = (
            [f"{name}_mean", f"{name}_std", f"{name}_min", f"{name}_max", f"{name}_range"]
            + [f"{name}_p{p}" for p in self.percentiles]
        )
        return {k: 0.0 for k in keys}


def build_feature_matrix(
    crown_metrics: List[Dict[str, float]],
    spectral_features: List[Dict[str, float]],
    species_labels: Optional[List[int]] = None,
) -> tuple:
    """
    Combine crown geometry + spectral features into a numpy matrix.
    Optionally one-hot encode species labels.

    Returns:
        X (np.ndarray): feature matrix (N, D)
        feature_names (List[str]): column names
    """
    import pandas as pd

    rows = []
    for i, (geo, spec) in enumerate(zip(crown_metrics, spectral_features)):
        row = {**geo, **spec}
        if species_labels is not None:
            for cls_id in range(3):  # palm=0, mango=1, other=2
                row[f"species_{cls_id}"] = float(species_labels[i] == cls_id)
        rows.append(row)

    df = pd.DataFrame(rows).fillna(0.0)
    return df.values.astype(np.float32), list(df.columns)
