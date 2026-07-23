"""
Per-crown feature extraction, adapted from
scripts/extract_multimodal_features.py::extract_crown_patch_features -- see
core/VENDORED_FROM.md for provenance.

Operates on an already-sliced (H, W, 3) image patch (the GDAL windowed read
that produces this patch lives in adapters/raster_adapter.py, kept out of
core/ so this module stays plain-numpy/opencv/scikit-image and is testable
with plain pytest, no GDAL/QGIS required).

Column order: the manuscript's multimodal_features_v3.npz (51 features) is
NOT an arbitrary order -- verified against scripts/run_leakage_diagnostics.py's
documented column layout (lines 34-65) to be the alphabetically-sorted key
order of a flat {cs_*, gabor_*, geom_*, rgb_*, vi_*} dict (50 features; prefix
alphabetical order cs<gabor<geom<rgb<vi reproduces the documented 0-8/9-20/
21-28/29-34/35-49 index blocks) with json_exg_mean appended as the 51st
column. This module reproduces that ordering by construction (sort the same
key set), rather than hard-coding indices, so it cannot silently drift from
the real pipeline's column layout as long as the naming convention matches.

json_exg_mean caveat: in the manuscript pipeline this value comes from the
crown-detection-time ExG computed over the actual crown mask in
gkvk_crowns_isprs.json, not from the bbox patch. A user-supplied crown layer
in the plugin has no such detection-time record, so json_exg_mean is
approximated here as vi_ExG_mean (the patch-based ExG mean) -- the same
fallback the reference pipeline itself uses when patch extraction succeeds
but no crown-level exg_mean is available. This is reported explicitly in the
plugin's output (see algorithms/run_diagnostic_algorithm.py), not silently
presented as identical to the manuscript's json_exg_mean provenance.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from .spectral_bank import SpectralBank

GEOM_KEYS = [
    "area_m2", "diameter_m", "perimeter_m", "circularity",
    "solidity", "elongation", "major_axis_m", "minor_axis_m",
]

# Expected block sizes, used as a runtime sanity check (see order_feature_dict).
EXPECTED_BLOCK_SIZES = {"cs": 9, "gabor": 12, "geom": 8, "rgb": 6, "vi": 15}
N_FEATURES_TOTAL = sum(EXPECTED_BLOCK_SIZES.values()) + 1  # +1 for json_exg_mean


def extract_patch_features(patch_rgb: np.ndarray, min_px: int = 4) -> Dict[str, float]:
    """
    Compute cs_*/gabor_*/rgb_*/vi_* features (50 - 8 geom = 42 keys) from an
    (H, W, 3) RGB patch. Returns {} if the patch is smaller than min_px on
    either side (mirrors extract_crown_patch_features's own guard).
    """
    if patch_rgb.shape[0] < min_px or patch_rgb.shape[1] < min_px:
        return {}

    sb = SpectralBank([])
    R = patch_rgb[:, :, 0].astype(np.float32)
    G = patch_rgb[:, :, 1].astype(np.float32)
    B = patch_rgb[:, :, 2].astype(np.float32)
    if R.max() > 1.0:
        R, G, B = R / 255.0, G / 255.0, B / 255.0

    vi_dict = sb.compute_vegetation_indices(R, G, B)
    cs_dict = sb.compute_color_spaces(patch_rgb)

    feat: Dict[str, float] = {}
    for ch, name in zip([R, G, B], ["R", "G", "B"]):
        feat[f"rgb_{name}_mean"] = float(ch.mean())
        feat[f"rgb_{name}_std"] = float(ch.std())

    for vname, varr in vi_dict.items():
        feat[f"vi_{vname}_mean"] = float(varr.mean())

    for csname, csarr in cs_dict.items():
        feat[f"cs_{csname}_mean"] = float(csarr.mean())

    if min(patch_rgb.shape[0], patch_rgb.shape[1]) >= 8:
        gray = 0.299 * R + 0.587 * G + 0.114 * B
        gabor_arr, gabor_names = sb.compute_gabor_bank(gray, n_orientations=4, wavelengths=(3, 8, 21))
        for gi, gname in enumerate(gabor_names):
            feat[f"gabor_{gname}_mean"] = float(gabor_arr[:, :, gi].mean())

    return feat


def order_feature_dict(patch_features: Dict[str, float], geom_features: Dict[str, float]) -> Tuple[np.ndarray, List[str]]:
    """
    Combine patch-derived features with geometry features into the
    manuscript's 51-column vector + name list, in the same order the
    real pipeline's multimodal_features_v3.npz uses (see module docstring).
    """
    combined: Dict[str, float] = {}
    for k in GEOM_KEYS:
        combined[f"geom_{k}"] = float(geom_features.get(k, 0.0))
    combined.update(patch_features)

    # Alphabetical sort reproduces the cs/gabor/geom/rgb/vi block order
    # documented in run_leakage_diagnostics.py (verified by construction,
    # not hard-coded indices -- see module docstring).
    ordered_names = sorted(combined.keys())

    # json_exg_mean is not produced by the block above (it has no cs_/gabor_/
    # geom_/rgb_/vi_ prefix); append it explicitly as the 51st column,
    # approximated from vi_ExG_mean per the module docstring's caveat.
    json_exg_value = combined.get("vi_ExG_mean", 0.0)
    ordered_names.append("json_exg_mean")

    vec = np.array([combined[n] for n in ordered_names[:-1]] + [json_exg_value], dtype=np.float32)

    n_cs = sum(1 for n in ordered_names if n.startswith("cs_"))
    n_gabor = sum(1 for n in ordered_names if n.startswith("gabor_"))
    n_geom = sum(1 for n in ordered_names if n.startswith("geom_"))
    n_rgb = sum(1 for n in ordered_names if n.startswith("rgb_"))
    n_vi = sum(1 for n in ordered_names if n.startswith("vi_"))
    actual = {"cs": n_cs, "gabor": n_gabor, "geom": n_geom, "rgb": n_rgb, "vi": n_vi}
    if actual != EXPECTED_BLOCK_SIZES:
        raise ValueError(
            f"Feature block sizes {actual} do not match the manuscript's expected "
            f"{EXPECTED_BLOCK_SIZES} -- column order would not match multimodal_features_v3.npz. "
            f"This likely means the input patch was too small for Gabor (needs >=8px) or a "
            f"feature computation failed silently."
        )

    return vec, ordered_names
