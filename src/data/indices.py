"""
Vegetation index computation for multispectral and RGB imagery.
"""
from typing import Dict, Optional

import numpy as np

from src.utils.geo_utils import compute_ndvi, compute_evi, compute_exg


def compute_all_indices(
    red: np.ndarray,
    green: np.ndarray,
    blue: np.ndarray,
    nir: Optional[np.ndarray] = None,
    red_edge: Optional[np.ndarray] = None,
) -> Dict[str, np.ndarray]:
    """
    Compute all available vegetation indices from available bands.

    Args:
        red:      Red band array
        green:    Green band array
        blue:     Blue band array
        nir:      Near-infrared band (optional)
        red_edge: Red-edge band (optional, Sentinel-2 B5)

    Returns:
        dict of index_name -> array
    """
    indices = {}

    # Always available (RGB)
    indices["ExG"] = compute_exg(red, green, blue)
    indices["VARI"] = _vari(red, green, blue)
    indices["GLI"] = _gli(red, green, blue)

    if nir is not None:
        indices["NDVI"] = compute_ndvi(red, nir)
        indices["EVI"] = compute_evi(red, nir, blue)
        indices["SAVI"] = _savi(red, nir)
        indices["MSAVI"] = _msavi(red, nir)
        indices["RVI"] = _rvi(red, nir)

    if nir is not None and red_edge is not None:
        indices["NDRE"] = compute_ndvi(red_edge, nir)  # Red-edge NDVI
        indices["CIre"] = _cire(red_edge, nir)

    return indices


def _vari(red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> np.ndarray:
    """Visible Atmospherically Resistant Index."""
    g = green.astype(np.float32)
    r = red.astype(np.float32)
    b = blue.astype(np.float32)
    denom = g - r + b + 1e-8
    return (g - r) / denom


def _gli(red: np.ndarray, green: np.ndarray, blue: np.ndarray) -> np.ndarray:
    """Green Leaf Index."""
    g = green.astype(np.float32)
    r = red.astype(np.float32)
    b = blue.astype(np.float32)
    return (2 * g - r - b) / (2 * g + r + b + 1e-8)


def _savi(red: np.ndarray, nir: np.ndarray, L: float = 0.5) -> np.ndarray:
    """Soil-Adjusted Vegetation Index."""
    r = red.astype(np.float32)
    n = nir.astype(np.float32)
    return (1 + L) * (n - r) / (n + r + L + 1e-8)


def _msavi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Modified SAVI (no L parameter needed)."""
    r = red.astype(np.float32)
    n = nir.astype(np.float32)
    return (2 * n + 1 - np.sqrt((2 * n + 1) ** 2 - 8 * (n - r) + 1e-8)) / 2


def _rvi(red: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Ratio Vegetation Index."""
    return nir.astype(np.float32) / (red.astype(np.float32) + 1e-8)


def _cire(red_edge: np.ndarray, nir: np.ndarray) -> np.ndarray:
    """Chlorophyll Index Red Edge."""
    return nir.astype(np.float32) / (red_edge.astype(np.float32) + 1e-8) - 1.0


def threshold_vegetation_mask(
    index: np.ndarray, threshold: float = 0.2, index_name: str = "NDVI"
) -> np.ndarray:
    """
    Create binary vegetation mask by thresholding an index.
    Returns uint8 mask (1=vegetation, 0=non-vegetation).
    """
    return (index > threshold).astype(np.uint8)
