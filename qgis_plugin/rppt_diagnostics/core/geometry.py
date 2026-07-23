"""
Crown geometry features computed directly from polygon vertices (already in a
projected, metric CRS -- see adapters/vector_adapter.py, which hard-fails
rather than silently producing wrong area/perimeter under a geographic CRS).

NOT vendored from src/features/crown_metrics.py, which computes these from a
raster mask (regionprops on a watershed-segmented label image). This module
is new: the plugin's crowns come from a user-supplied vector layer, so
re-rasterizing to reuse the mask-based code would be unnecessary and lossy.
Matches the manuscript's definitions where the definition is
representation-independent (area, perimeter, diameter, circularity are
computed identically either way); major/minor axis length is an
INTENTIONAL, disclosed approximation -- see MAJOR_MINOR_AXIS_NOTE below.

Definitions cross-checked against src/algorithms/tree_detection.py
(delineate_crowns_watershed / extract_crown_polygons):
    diameter_m  = 2 * sqrt(area_m2 / pi)          (equivalent circular diameter)
    circularity = 4 * pi * area_m2 / perimeter_m^2
    solidity    = area_m2 / convex_hull_area_m2
    elongation  = major_axis_m / minor_axis_m
"""

from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
from scipy.spatial import ConvexHull

MAJOR_MINOR_AXIS_NOTE = (
    "major_axis_m/minor_axis_m here are the long/short sides of the polygon's "
    "minimum-area bounding rectangle, not the ellipse-equivalent second-moment "
    "axes skimage.measure.regionprops uses for raster-mask-derived crowns "
    "(src/algorithms/tree_detection.py). Both are standard crown-width "
    "conventions in the remote-sensing literature but are not numerically "
    "identical; elongation computed from either is qualitatively comparable, "
    "not bit-for-bit reproducible against the manuscript's raster-derived values."
)


def _polygon_area_perimeter(coords: np.ndarray) -> Tuple[float, float]:
    """Shoelace area and perimeter for a closed (or open) ring of (x, y) points."""
    pts = coords if np.allclose(coords[0], coords[-1]) else np.vstack([coords, coords[0]])
    x, y = pts[:, 0], pts[:, 1]
    area = 0.5 * abs(np.sum(x[:-1] * y[1:] - x[1:] * y[:-1]))
    perim = float(np.sum(np.hypot(np.diff(x), np.diff(y))))
    return float(area), perim


def _min_area_bounding_rect(hull_pts: np.ndarray) -> Tuple[float, float]:
    """
    Rotating-calipers minimum-area bounding rectangle over convex hull points.
    Returns (long_side, short_side) in the same units as hull_pts.
    """
    n = len(hull_pts)
    if n < 3:
        return 0.0, 0.0
    best_area = np.inf
    best_dims = (0.0, 0.0)
    for i in range(n):
        p0, p1 = hull_pts[i], hull_pts[(i + 1) % n]
        edge = p1 - p0
        edge_len = np.hypot(*edge)
        if edge_len < 1e-9:
            continue
        u = edge / edge_len
        v = np.array([-u[1], u[0]])
        rel = hull_pts - p0
        proj_u = rel @ u
        proj_v = rel @ v
        w = proj_u.max() - proj_u.min()
        h = proj_v.max() - proj_v.min()
        area = w * h
        if area < best_area:
            best_area = area
            best_dims = (max(w, h), min(w, h))
    return float(best_dims[0]), float(best_dims[1])


def crown_geometry_features(vertices_xy: List[Tuple[float, float]]) -> Dict[str, float]:
    """
    Compute the 8 manuscript geometry features from a polygon's exterior ring
    vertices, already in a projected metric CRS.

    vertices_xy: list/array of (x, y) in metres.
    """
    coords = np.asarray(vertices_xy, dtype=np.float64)
    if len(coords) < 3:
        raise ValueError(f"Polygon needs >=3 vertices, got {len(coords)}")

    area_m2, perimeter_m = _polygon_area_perimeter(coords)
    diameter_m = 2.0 * np.sqrt(area_m2 / np.pi) if area_m2 > 0 else 0.0
    circularity = (4.0 * np.pi * area_m2) / (perimeter_m ** 2 + 1e-8)

    try:
        hull = ConvexHull(coords)
        hull_pts = coords[hull.vertices]
        hull_area = float(hull.volume)  # 2D ConvexHull.volume == hull area
    except Exception:
        hull_pts = coords
        hull_area = area_m2

    solidity = area_m2 / hull_area if hull_area > 1e-9 else 1.0
    major_axis_m, minor_axis_m = _min_area_bounding_rect(hull_pts)
    elongation = major_axis_m / (minor_axis_m + 1e-6) if minor_axis_m > 0 else 1.0

    return {
        "area_m2": area_m2,
        "diameter_m": diameter_m,
        "perimeter_m": perimeter_m,
        "circularity": float(min(circularity, 1.0)),
        "solidity": float(min(solidity, 1.0)),
        "elongation": elongation,
        "major_axis_m": major_axis_m,
        "minor_axis_m": minor_axis_m,
    }
