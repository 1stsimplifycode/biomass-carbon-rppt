"""Tests for core/feature_extraction.py -- mainly the column-order guarantee
that makes the plugin's output directly comparable to the manuscript's
FEATURE_GROUPS_V3 slicing (scripts/run_leakage_diagnostics.py lines 34-65)."""
import numpy as np
import pytest

from core.feature_extraction import (
    EXPECTED_BLOCK_SIZES,
    N_FEATURES_TOTAL,
    extract_patch_features,
    order_feature_dict,
)
from core.geometry import crown_geometry_features


def _synthetic_patch(h=32, w=32, seed=0):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 255, (h, w, 3), dtype=np.uint8)


def test_patch_too_small_returns_empty():
    tiny = _synthetic_patch(2, 2)
    assert extract_patch_features(tiny, min_px=4) == {}


def test_patch_features_produce_42_keys():
    patch = _synthetic_patch(32, 32)
    feats = extract_patch_features(patch)
    # 9 cs + 12 gabor + 6 rgb + 15 vi = 42 (geom's 8 are added separately by order_feature_dict)
    assert len(feats) == 42


def test_gabor_dropped_below_8px_but_others_kept():
    # extract_crown_patch_features's own guard: Gabor needs >=8px, everything
    # else only needs >=min_px (default 4).
    patch = _synthetic_patch(6, 6)
    feats = extract_patch_features(patch, min_px=4)
    assert not any(k.startswith("gabor_") for k in feats)
    assert any(k.startswith("vi_") for k in feats)


def test_order_feature_dict_produces_51_columns_in_manuscript_block_order():
    patch = _synthetic_patch(32, 32)
    patch_feats = extract_patch_features(patch)
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    geom_feats = crown_geometry_features(square)

    vec, names = order_feature_dict(patch_feats, geom_feats)
    assert vec.shape == (N_FEATURES_TOTAL,)
    assert len(names) == N_FEATURES_TOTAL == 51

    # Block order and sizes must match run_leakage_diagnostics.py's documented
    # 0-8/9-20/21-28/29-34/35-50 index ranges exactly.
    assert [n.split("_")[0] if not n.startswith("json") else "json" for n in names[:9]] == ["cs"] * 9
    assert names[9:21] == sorted(names[9:21])  # gabor block, alphabetical within itself
    assert all(n.startswith("gabor_") for n in names[9:21])
    assert all(n.startswith("geom_") for n in names[21:29])
    assert all(n.startswith("rgb_") for n in names[29:35])
    assert all(n.startswith("vi_") for n in names[35:50])
    assert names[50] == "json_exg_mean"

    sizes = {"cs": 9, "gabor": 12, "geom": 8, "rgb": 6, "vi": 15}
    assert sizes == EXPECTED_BLOCK_SIZES


def test_order_feature_dict_raises_on_incomplete_features():
    # Gabor missing (patch too small) -> block sizes won't match -> should
    # raise rather than silently return a misaligned 39-column vector that
    # would be wrongly compared against the manuscript's 51-column layout.
    tiny_patch = _synthetic_patch(6, 6)
    patch_feats = extract_patch_features(tiny_patch, min_px=4)
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    geom_feats = crown_geometry_features(square)
    with pytest.raises(ValueError):
        order_feature_dict(patch_feats, geom_feats)
