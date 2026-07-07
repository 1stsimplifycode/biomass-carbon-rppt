"""
Fix #2 — Crown IoU evaluation pipeline.

Provides the infrastructure to evaluate crown delineation quality against
hand-digitised reference polygons. No reference data exists yet; this module
is ready to accept it when digitised in QGIS or ArcGIS.

Usage:
    1. Export candidate crowns for annotation:
       export_crowns_for_annotation('outputs/gkvk/reports/gkvk_crowns_isprs.json',
                                    'outputs/gkvk/validation/annotation_targets.geojson',
                                    n=200)

    2. Digitise the 200 crowns in QGIS, save as reference_crowns.geojson

    3. Evaluate:
       results = evaluate_detection_iou(
           'outputs/gkvk/reports/gkvk_crowns_isprs.geojson',
           'outputs/gkvk/validation/reference_crowns.geojson'
       )
"""

from __future__ import annotations
import json
import math
import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np


# ── Polygon geometry helpers ───────────────────────────────────────────────

def _circle_polygon(cx: float, cy: float, r: float, n_pts: int = 64) -> List[List[float]]:
    """Approximate circle as a closed polygon ring."""
    angles = [2 * math.pi * i / n_pts for i in range(n_pts)]
    ring = [[cx + r * math.cos(a), cy + r * math.sin(a)] for a in angles]
    ring.append(ring[0])
    return ring


def _bbox_polygon(r0: float, c0: float, r1: float, c1: float) -> List[List[float]]:
    """Convert row/col bbox to a rectangular polygon ring (closed)."""
    return [[c0, r0], [c1, r0], [c1, r1], [c0, r1], [c0, r0]]


def polygon_area_shoelace(ring: List[List[float]]) -> float:
    """Shoelace formula for signed area of a polygon ring."""
    n = len(ring) - 1  # last point == first
    area = 0.0
    for i in range(n):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % n]
        area += x0 * y1 - x1 * y0
    return abs(area) / 2.0


def bbox_from_ring(ring: List[List[float]]) -> Tuple[float, float, float, float]:
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


def bbox_iou(a: Tuple, b: Tuple) -> float:
    """Fast IoU of two axis-aligned bounding boxes (x0,y0,x1,y1)."""
    ix0 = max(a[0], b[0]); iy0 = max(a[1], b[1])
    ix1 = min(a[2], b[2]); iy1 = min(a[3], b[3])
    if ix1 <= ix0 or iy1 <= iy0:
        return 0.0
    inter = (ix1 - ix0) * (iy1 - iy0)
    area_a = (a[2] - a[0]) * (a[3] - a[1])
    area_b = (b[2] - b[0]) * (b[3] - b[1])
    return inter / (area_a + area_b - inter + 1e-12)


def polygon_iou_approx(ring_a: List[List[float]], ring_b: List[List[float]]) -> float:
    """
    Approximate polygon IoU using Monte Carlo sampling (1000 pts).
    Returns a value in [0, 1]. For publication use shapely for exact computation.
    """
    try:
        from shapely.geometry import Polygon
        pa = Polygon(ring_a)
        pb = Polygon(ring_b)
        if not pa.is_valid:
            pa = pa.buffer(0)
        if not pb.is_valid:
            pb = pb.buffer(0)
        inter = pa.intersection(pb).area
        union = pa.union(pb).area
        return float(inter / (union + 1e-12))
    except ImportError:
        pass

    # Fallback: bounding-box IoU as lower bound
    return bbox_iou(bbox_from_ring(ring_a), bbox_from_ring(ring_b))


# ── Crown → GeoJSON helpers ────────────────────────────────────────────────

def crown_to_circle_feature(crown: dict, gsd_m: float = 0.30) -> dict:
    """Convert a crown dict (with x_m, y_m, diameter_m) to a GeoJSON circle feature."""
    cx = crown.get('x_m', crown.get('centroid_c', 0) * gsd_m)
    cy = crown.get('y_m', crown.get('centroid_r', 0) * gsd_m)
    r  = crown.get('diameter_m', 10.0) / 2.0
    ring = _circle_polygon(cx, cy, r, n_pts=32)
    return {
        'type': 'Feature',
        'geometry': {'type': 'Polygon', 'coordinates': [ring]},
        'properties': {
            'id':          crown.get('id', crown.get('label', '')),
            'area_m2':     crown.get('area_m2', 0),
            'diameter_m':  crown.get('diameter_m', 0),
            'circularity': crown.get('circularity', 0),
            'species':     crown.get('species', 'other'),
            'agb_kg':      crown.get('agb_kg', 0),
            'x_m':         cx,
            'y_m':         cy,
        }
    }


def export_crowns_for_annotation(
    crowns_json: str,
    output_geojson: str,
    n: int = 200,
    strategy: str = 'largest',
    seed: int = 42,
) -> int:
    """
    Export the top-N crowns as a GeoJSON file for manual digitising in QGIS.

    Args:
        crowns_json:    path to gkvk_crowns_isprs.json
        output_geojson: output path for annotation targets
        n:              number of crowns to export
        strategy:       'largest' | 'random' | 'stratified'
        seed:           random seed for 'random'/'stratified'

    Returns:
        Number of features written.
    """
    with open(crowns_json) as f:
        crowns = json.load(f)

    if strategy == 'largest':
        crowns_sel = sorted(crowns, key=lambda c: c.get('area_m2', 0), reverse=True)[:n]
    elif strategy == 'random':
        rng = np.random.default_rng(seed)
        idxs = rng.choice(len(crowns), min(n, len(crowns)), replace=False)
        crowns_sel = [crowns[i] for i in idxs]
    elif strategy == 'stratified':
        # n//3 per species class
        per_class = n // 3
        by_sp = {'mango': [], 'palm': [], 'other': []}
        for c in crowns:
            by_sp.setdefault(c.get('species', 'other'), []).append(c)
        rng = np.random.default_rng(seed)
        crowns_sel = []
        for sp, lst in by_sp.items():
            rng.shuffle(lst)
            crowns_sel.extend(lst[:per_class])
    else:
        crowns_sel = crowns[:n]

    features = [crown_to_circle_feature(c) for c in crowns_sel]
    geojson = {
        'type': 'FeatureCollection',
        'crs': {'type': 'name', 'properties': {'name': 'EPSG:32643'}},
        'features': features,
    }
    Path(output_geojson).parent.mkdir(parents=True, exist_ok=True)
    with open(output_geojson, 'w') as f:
        json.dump(geojson, f, indent=2)
    print("Exported %d crowns to %s" % (len(features), output_geojson))
    return len(features)


# ── IoU evaluation ─────────────────────────────────────────────────────────

def match_crowns(
    predicted: List[dict],
    reference: List[dict],
    iou_threshold: float = 0.25,
    max_dist_m: float = 10.0,
) -> Tuple[List[Tuple[int, int, float]], List[int], List[int]]:
    """
    Match predicted crowns to reference crowns by IoU.

    Args:
        predicted:     list of GeoJSON features (predicted)
        reference:     list of GeoJSON features (reference / hand-digitised)
        iou_threshold: minimum IoU to count as a match
        max_dist_m:    maximum centroid distance to consider as a candidate match

    Returns:
        matches:   list of (pred_idx, ref_idx, iou)
        fp_idxs:   unmatched predicted (false positives)
        fn_idxs:   unmatched reference (false negatives)
    """
    def centroid(feat):
        coords = feat['geometry']['coordinates'][0]
        xs = [p[0] for p in coords]; ys = [p[1] for p in coords]
        return (sum(xs) / len(xs), sum(ys) / len(ys))

    pred_cents = [centroid(f) for f in predicted]
    ref_cents  = [centroid(f) for f in reference]

    matched_pred = set()
    matched_ref  = set()
    matches      = []

    # Greedy matching: for each reference find best-IoU predicted
    iou_matrix = np.zeros((len(reference), len(predicted)))
    for j, pf in enumerate(predicted):
        prj = pf['geometry']['coordinates'][0]
        bj  = bbox_from_ring(prj)
        for i, rf in enumerate(reference):
            rri = rf['geometry']['coordinates'][0]
            bi  = bbox_from_ring(rri)
            # fast centroid filter
            dx = pred_cents[j][0] - ref_cents[i][0]
            dy = pred_cents[j][1] - ref_cents[i][1]
            if (dx*dx + dy*dy)**0.5 > max_dist_m:
                continue
            iou_matrix[i, j] = polygon_iou_approx(rri, prj)

    # Greedy: pick highest IoU pairs first
    while True:
        if iou_matrix.max() < iou_threshold:
            break
        i, j = np.unravel_index(iou_matrix.argmax(), iou_matrix.shape)
        iou  = float(iou_matrix[i, j])
        matches.append((j, i, iou))
        matched_pred.add(j)
        matched_ref.add(i)
        iou_matrix[i, :] = 0
        iou_matrix[:, j] = 0

    fp_idxs = [j for j in range(len(predicted)) if j not in matched_pred]
    fn_idxs = [i for i in range(len(reference))  if i not in matched_ref]
    return matches, fp_idxs, fn_idxs


def evaluate_detection_iou(
    predicted_geojson: str,
    reference_geojson: str,
    iou_threshold: float = 0.25,
) -> dict:
    """
    Compute detection metrics against hand-digitised reference crowns.

    Args:
        predicted_geojson:  path to predicted crowns GeoJSON
        reference_geojson:  path to reference (hand-digitised) crowns GeoJSON
        iou_threshold:      IoU threshold for TP

    Returns:
        dict with precision, recall, F1, mean_iou, matched_iou distribution
    """
    with open(predicted_geojson) as f:
        pred_fc = json.load(f)
    with open(reference_geojson) as f:
        ref_fc = json.load(f)

    predicted = pred_fc.get('features', [])
    reference = ref_fc.get('features', [])

    matches, fp_idxs, fn_idxs = match_crowns(predicted, reference, iou_threshold)

    tp = len(matches)
    fp = len(fp_idxs)
    fn = len(fn_idxs)

    precision = tp / (tp + fp + 1e-12)
    recall    = tp / (tp + fn + 1e-12)
    f1        = 2 * precision * recall / (precision + recall + 1e-12)
    mean_iou  = float(np.mean([m[2] for m in matches])) if matches else 0.0

    result = {
        'n_predicted':  len(predicted),
        'n_reference':  len(reference),
        'tp': tp, 'fp': fp, 'fn': fn,
        'precision':    round(precision, 4),
        'recall':       round(recall, 4),
        'f1':           round(f1, 4),
        'mean_iou':     round(mean_iou, 4),
        'iou_threshold': iou_threshold,
        'iou_distribution': {
            'min':    round(float(np.min([m[2] for m in matches])), 4) if matches else 0,
            'p25':    round(float(np.percentile([m[2] for m in matches], 25)), 4) if matches else 0,
            'median': round(float(np.median([m[2] for m in matches])), 4) if matches else 0,
            'p75':    round(float(np.percentile([m[2] for m in matches], 75)), 4) if matches else 0,
            'max':    round(float(np.max([m[2] for m in matches])), 4) if matches else 0,
        }
    }
    return result


def print_iou_report(result: dict) -> None:
    print("\n=== CROWN DETECTION IoU REPORT ===")
    print("  Predicted: %d  Reference: %d" % (result['n_predicted'], result['n_reference']))
    print("  TP=%d  FP=%d  FN=%d" % (result['tp'], result['fp'], result['fn']))
    print("  Precision: %.4f  Recall: %.4f  F1: %.4f" % (
        result['precision'], result['recall'], result['f1']))
    print("  Mean IoU (matched): %.4f" % result['mean_iou'])
    d = result['iou_distribution']
    print("  IoU distribution: min=%.3f  p25=%.3f  median=%.3f  p75=%.3f  max=%.3f" % (
        d['min'], d['p25'], d['median'], d['p75'], d['max']))
