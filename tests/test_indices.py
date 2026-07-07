"""Unit tests for vegetation index computation."""
import numpy as np
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.geo_utils import compute_ndvi, compute_evi, compute_exg
from src.data.indices import compute_all_indices, threshold_vegetation_mask


class TestNDVI:
    def test_ndvi_range(self):
        red = np.random.rand(10, 10).astype(np.float32)
        nir = np.random.rand(10, 10).astype(np.float32)
        ndvi = compute_ndvi(red, nir)
        assert ndvi.min() >= -1.0
        assert ndvi.max() <= 1.0

    def test_ndvi_high_vegetation(self):
        red = np.full((5, 5), 0.1)
        nir = np.full((5, 5), 0.9)
        ndvi = compute_ndvi(red, nir)
        assert ndvi.mean() > 0.7

    def test_ndvi_bare_soil(self):
        red = np.full((5, 5), 0.5)
        nir = np.full((5, 5), 0.5)
        ndvi = compute_ndvi(red, nir)
        assert abs(ndvi.mean()) < 0.01


class TestEVI:
    def test_evi_range(self):
        red = np.random.rand(10, 10).astype(np.float32) * 0.5
        nir = np.random.rand(10, 10).astype(np.float32) * 0.9
        blue = np.random.rand(10, 10).astype(np.float32) * 0.3
        evi = compute_evi(red, nir, blue)
        assert evi.shape == (10, 10)


class TestComputeAllIndices:
    def test_rgb_only(self):
        r = np.random.rand(20, 20).astype(np.float32)
        g = np.random.rand(20, 20).astype(np.float32)
        b = np.random.rand(20, 20).astype(np.float32)
        indices = compute_all_indices(r, g, b)
        assert "ExG" in indices
        assert "VARI" in indices
        assert "GLI" in indices
        assert "NDVI" not in indices

    def test_multispectral(self):
        r = np.random.rand(20, 20).astype(np.float32)
        g = np.random.rand(20, 20).astype(np.float32)
        b = np.random.rand(20, 20).astype(np.float32)
        nir = np.random.rand(20, 20).astype(np.float32)
        indices = compute_all_indices(r, g, b, nir=nir)
        assert "NDVI" in indices
        assert "EVI" in indices
        assert "SAVI" in indices


class TestVegetationMask:
    def test_threshold_mask(self):
        ndvi = np.array([[0.1, 0.5, 0.3], [0.0, 0.6, -0.1]])
        mask = threshold_vegetation_mask(ndvi, threshold=0.2)
        expected = np.array([[0, 1, 1], [0, 1, 0]], dtype=np.uint8)
        np.testing.assert_array_equal(mask, expected)
