"""Unit tests for evaluation metrics."""
import numpy as np
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.evaluation.metrics import (
    SegmentationMetrics,
    ClassificationMetrics,
    RegressionMetrics,
)


class TestSegmentationMetrics:
    def test_iou_perfect(self):
        pred = np.ones((10, 10))
        target = np.ones((10, 10))
        assert SegmentationMetrics.iou(pred, target) == pytest.approx(1.0)

    def test_iou_zero_overlap(self):
        pred = np.zeros((10, 10))
        target = np.ones((10, 10))
        assert SegmentationMetrics.iou(pred, target, threshold=0.5) == pytest.approx(0.0, abs=1e-6)

    def test_dice_perfect(self):
        pred = np.ones((10, 10))
        target = np.ones((10, 10))
        assert SegmentationMetrics.dice(pred, target) == pytest.approx(1.0)

    def test_compute_all_returns_all_keys(self):
        pred = np.random.rand(10, 10)
        target = (np.random.rand(10, 10) > 0.5).astype(np.uint8)
        metrics = SegmentationMetrics.compute_all(pred, target)
        for key in ["iou", "dice", "pixel_accuracy", "precision", "recall", "f1"]:
            assert key in metrics


class TestClassificationMetrics:
    def test_accuracy_perfect(self):
        y_true = np.array([0, 1, 2, 0, 1, 2])
        y_pred = np.array([0, 1, 2, 0, 1, 2])
        m = ClassificationMetrics.compute_all(y_true, y_pred)
        assert m["accuracy"] == pytest.approx(1.0)

    def test_f1_macro_random(self):
        y_true = np.array([0, 0, 1, 1, 2, 2])
        y_pred = np.array([0, 1, 0, 1, 2, 0])
        m = ClassificationMetrics.compute_all(y_true, y_pred)
        assert 0.0 <= m["f1_macro"] <= 1.0


class TestRegressionMetrics:
    def test_r2_perfect(self):
        y = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
        m = RegressionMetrics.compute_all(y, y)
        assert m["r2"] == pytest.approx(1.0)

    def test_rmse_zero(self):
        y = np.array([10.0, 20.0, 30.0])
        m = RegressionMetrics.compute_all(y, y)
        assert m["rmse"] == pytest.approx(0.0)

    def test_bias_direction(self):
        y_true = np.array([10.0, 20.0, 30.0])
        y_pred = np.array([12.0, 22.0, 32.0])  # Systematic +2 bias
        m = RegressionMetrics.compute_all(y_true, y_pred)
        assert m["bias"] == pytest.approx(2.0)

    def test_returns_all_keys(self):
        y = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
        m = RegressionMetrics.compute_all(y, y + 0.1)
        for key in ["rmse", "mae", "r2", "mape_pct", "bias", "bias_pct"]:
            assert key in m
