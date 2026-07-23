"""Synthetic-shape tests for core/geometry.py, in the style of the parent
repository's tests/test_crown_metrics.py -- known analytic answers for
regular shapes."""
import math

import pytest

from core.geometry import crown_geometry_features


def test_square_10x10():
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    g = crown_geometry_features(square)
    assert g["area_m2"] == pytest.approx(100.0)
    assert g["perimeter_m"] == pytest.approx(40.0)
    assert g["solidity"] == pytest.approx(1.0, abs=1e-6)  # already convex
    assert g["major_axis_m"] == pytest.approx(10.0, abs=1e-6)
    assert g["minor_axis_m"] == pytest.approx(10.0, abs=1e-6)
    assert g["elongation"] == pytest.approx(1.0, abs=1e-4)
    # circularity of a square (not a circle) must be < 1
    assert 0.7 < g["circularity"] < 0.9


def test_rectangle_elongation():
    rect = [(0, 0), (20, 0), (20, 5), (0, 5)]
    g = crown_geometry_features(rect)
    assert g["area_m2"] == pytest.approx(100.0)
    assert g["major_axis_m"] == pytest.approx(20.0, abs=1e-6)
    assert g["minor_axis_m"] == pytest.approx(5.0, abs=1e-6)
    assert g["elongation"] == pytest.approx(4.0, abs=1e-3)


def test_circle_approximation_diameter_matches_area():
    n = 200
    r = 5.0
    circle = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    g = crown_geometry_features(circle)
    assert g["area_m2"] == pytest.approx(math.pi * r ** 2, rel=1e-3)
    # equivalent circular diameter of a near-circular polygon should match 2r closely
    assert g["diameter_m"] == pytest.approx(2 * r, rel=1e-3)
    # circularity of a near-perfect circle should be close to 1
    assert g["circularity"] > 0.99


def test_l_shape_solidity_below_one():
    # A concave "L" polygon: solidity (area / convex-hull-area) must be < 1.
    l_shape = [(0, 0), (10, 0), (10, 4), (4, 4), (4, 10), (0, 10)]
    g = crown_geometry_features(l_shape)
    assert g["solidity"] < 1.0


def test_rejects_degenerate_polygon():
    with pytest.raises(ValueError):
        crown_geometry_features([(0, 0), (1, 1)])
