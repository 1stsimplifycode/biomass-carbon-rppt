"""Unit tests for crown metric extraction."""
import numpy as np
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.features.crown_metrics import CrownMetricExtractor
from src.features.spectral_features import SpectralFeatureExtractor, build_feature_matrix


class TestCrownMetricExtractor:
    def setup_method(self):
        self.extractor = CrownMetricExtractor(pixel_size_m=1.0)

    def test_metrics_from_bbox(self):
        m = self.extractor.metrics_from_bbox(10, 10, 50, 50)
        assert "area_m2" in m
        assert "diameter_m" in m
        assert m["area_m2"] > 0
        assert m["bbox_w"] == pytest.approx(40.0)
        assert m["bbox_h"] == pytest.approx(40.0)

    def test_metrics_from_mask(self):
        mask = np.zeros((100, 100), dtype=np.uint8)
        mask[30:60, 30:60] = 1  # 30x30 square crown
        m = self.extractor.metrics_from_mask(mask)
        assert m["area_px"] == pytest.approx(900.0)
        assert m["area_m2"] == pytest.approx(900.0)

    def test_empty_mask(self):
        mask = np.zeros((50, 50), dtype=np.uint8)
        m = self.extractor.metrics_from_mask(mask)
        assert m["area_px"] == 0.0

    def test_batch_from_detections(self):
        boxes = np.array([[10, 10, 60, 60], [100, 100, 150, 180]])
        results = self.extractor.batch_from_detections(boxes)
        assert len(results) == 2
        for r in results:
            assert "area_m2" in r

    def test_pixel_size_scaling(self):
        ext_1m = CrownMetricExtractor(pixel_size_m=1.0)
        ext_2m = CrownMetricExtractor(pixel_size_m=2.0)
        mask = np.zeros((50, 50), dtype=np.uint8)
        mask[10:30, 10:30] = 1
        m1 = ext_1m.metrics_from_mask(mask)
        m2 = ext_2m.metrics_from_mask(mask)
        assert abs(m2["area_m2"] / m1["area_m2"] - 4.0) < 0.1


class TestSpectralFeatureExtractor:
    def setup_method(self):
        self.extractor = SpectralFeatureExtractor(percentiles=[25, 50, 75])

    def test_extract_returns_all_stats(self):
        ndvi = np.random.uniform(0, 1, (50, 50)).astype(np.float32)
        mask = np.ones((50, 50), dtype=np.uint8)
        features = self.extractor.extract({"ndvi": ndvi}, mask)
        assert "ndvi_mean" in features
        assert "ndvi_std" in features
        assert "ndvi_p50" in features

    def test_empty_mask_returns_zeros(self):
        ndvi = np.random.rand(50, 50).astype(np.float32)
        mask = np.zeros((50, 50), dtype=np.uint8)
        features = self.extractor.extract({"ndvi": ndvi}, mask)
        assert features["ndvi_mean"] == 0.0


class TestBuildFeatureMatrix:
    def test_matrix_shape(self):
        n_trees = 10
        geo = [{"area_m2": 50.0, "diameter_m": 8.0, "circularity": 0.8}] * n_trees
        spec = [{"ndvi_mean": 0.5, "evi_mean": 0.4}] * n_trees
        X, names = build_feature_matrix(geo, spec)
        assert X.shape == (n_trees, 5)
        assert "area_m2" in names

    def test_with_species_labels(self):
        n_trees = 5
        geo = [{"area_m2": 50.0}] * n_trees
        spec = [{"ndvi_mean": 0.5}] * n_trees
        labels = [0, 1, 2, 0, 1]
        X, names = build_feature_matrix(geo, spec, species_labels=labels)
        assert any("species_" in n for n in names)
