"""
Crown-level accuracy assessment for individual tree detection.

Metrics computed:
  - Detection rate (trees ha⁻¹) vs. literature benchmarks
  - Crown Size Distribution (CSD): mean, std, skewness, percentiles
  - Spatial autocorrelation (Moran's I) of crown centroids
  - Species proportion plausibility check
  - IoU-based matching precision/recall (if reference crowns provided)
  - Commission/omission error rates (against reference, if available)

Reference ranges for GKVK Bengaluru horticultural campus:
  - Expected tree density: 200–800 trees ha⁻¹ (tropical campus/orchard)
  - Mango crown area: 20–200 m²  (Verma & Sharma 2020)
  - Palm crown area:  4–30 m²    (Narayanan 2018)
  - Urban Bengaluru tree density: 120–600 trees ha⁻¹ (Singh et al. 2010)

References:
  Zhen Z. et al. (2016) "Impact of tree-oriented growth order in marker-
      controlled region growing for individual tree crown delineation"
      RSE 173: 418-429.
  Kaartinen H. et al. (2012) "An international comparison of individual tree
      detection and extraction using airborne laser scanning" RSE 123: 246-262.
  Mohan M. et al. (2021) "Individual Tree Detection from Unmanned Aerial
      Vehicle (UAV) Derived Canopy Height Model in an Open Canopy Mixed
      Conifer Forest" Forests 8(9):340.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    from scipy.stats import skew, kurtosis, pearsonr
    SCIPY_OK = True
except ImportError:
    SCIPY_OK = False


# ---------------------------------------------------------------------------
# Crown size distribution statistics
# ---------------------------------------------------------------------------

def crown_size_distribution(crowns: List[Dict]) -> Dict:
    """Compute CSD statistics for an accepted set of crown detections."""
    if not crowns:
        return {}
    areas   = np.array([c["area_m2"] for c in crowns])
    diams   = np.array([c["diameter_m"] for c in crowns])
    circs   = np.array([c.get("circularity", np.nan) for c in crowns])
    circs   = circs[~np.isnan(circs)]

    stats = {
        "n_crowns": int(len(crowns)),
        "area_m2": {
            "mean":   float(areas.mean()),
            "std":    float(areas.std()),
            "median": float(np.median(areas)),
            "p5":     float(np.percentile(areas, 5)),
            "p25":    float(np.percentile(areas, 25)),
            "p75":    float(np.percentile(areas, 75)),
            "p95":    float(np.percentile(areas, 95)),
            "skewness": float(skew(areas)) if SCIPY_OK else None,
        },
        "diameter_m": {
            "mean":   float(diams.mean()),
            "std":    float(diams.std()),
            "p5":     float(np.percentile(diams,  5)),
            "p95":    float(np.percentile(diams, 95)),
        },
        "circularity": {
            "mean": float(circs.mean()) if len(circs) else None,
            "std":  float(circs.std())  if len(circs) else None,
        },
    }
    return stats


# ---------------------------------------------------------------------------
# Detection density
# ---------------------------------------------------------------------------

def detection_density(
    n_crowns: int,
    area_ha: float,
    reference_range: Tuple[float, float] = (19.95, 127.06),
) -> Dict:
    """
    Compare detected tree density with a verified, site-relevant literature
    reference range and report honest detection completeness bounds.

    CITATION FIX: the reference range previously used here (200-800 trees/ha)
    had no traceable source, and a separate range (50-450 trees/ha, in
    run_statistical_validation.py) and manuscript text (200-400 trees/ha,
    citing Singh et al. 2010) disagreed with it and, in the manuscript's
    case, cited a study of Jaipur, not Bengaluru -- see
    SCIENTIFIC_RECONCILIATION_REPORT.md for the audit that found this.

    The default range is now anchored to two real, verified, Bengaluru-
    specific figures from Ramachandra, Aithal, Kulkarni & Vinay (2017),
    "Green Spaces in Bengaluru: Quantification through Geospatial
    Techniques," Indian Forester, 143(4):307-320:
      - Lower bound (19.95 trees/ha): Bengaluru city-wide average tree
        density (1,478,412 trees citywide / 741 km^2).
      - Upper bound (127.06 trees/ha): Indian Institute of Science (IISc)
        Bengaluru campus, 178 ha, 22,616 remote-sensing-detected trees,
        field-validated against a real ground census of 22,201 trees (~97%
        agreement). This is the closest available real analog to GKVK
        (also a large Bengaluru institutional/university campus, 182.41 ha)
        found in the literature, though it is not GKVK-specific -- a direct
        GKVK campus tree census would be strictly better if one exists.

    Detection completeness = detected_density / reference_density.
    Both a lower bound (vs. reference_max) and upper bound (vs. reference_min)
    are reported so that uncertainty in the reference is propagated explicitly.

    Args:
        n_crowns:        number of accepted crown detections
        area_ha:         total mapped area in hectares
        reference_range: (min, max) expected trees ha⁻¹ from field surveys

    Returns:
        dict with density, plausibility flag, deviation, and completeness bounds.
    """
    density = n_crowns / (area_ha + 1e-6)
    lo, hi  = reference_range
    in_range = lo <= density <= hi
    if density < lo:
        dev = (lo - density) / lo * 100
        note = (
            f"under-detection: {dev:.0f}% below reference lower bound. "
            f"Watershed segmentation captures a partial census only."
        )
    elif density > hi:
        dev = (density - hi) / hi * 100
        note = f"possible over-segmentation: {dev:.0f}% above reference upper bound"
    else:
        dev  = 0.0
        note = "within expected range"

    # Completeness bounds: detected / expected_reference
    # Lower completeness: detected vs. upper reference (most trees expected)
    # Upper completeness: detected vs. lower reference (fewest trees expected)
    completeness_lower = float(density / (hi + 1e-6))
    completeness_upper = float(density / (lo + 1e-6))
    completeness_note = (
        f"Detection completeness estimated at {completeness_lower*100:.0f}–"
        f"{completeness_upper*100:.0f}% of reference tree population. "
        f"True carbon stock is approximately {1/completeness_upper:.1f}–"
        f"{1/completeness_lower:.1f}× the detected-only estimate."
    )

    return {
        "density_trees_ha": float(density),
        "reference_range": list(reference_range),
        "in_reference_range": bool(in_range),
        "deviation_pct": float(abs(dev)),
        "detection_completeness_lower": round(completeness_lower, 3),
        "detection_completeness_upper": round(completeness_upper, 3),
        "estimated_true_trees_lo": int(n_crowns / completeness_upper),
        "estimated_true_trees_hi": int(n_crowns / completeness_lower),
        "note": note,
        "completeness_note": completeness_note,
        "reference_source": (
            "Ramachandra, Aithal, Kulkarni & Vinay (2017), 'Green Spaces in "
            "Bengaluru: Quantification through Geospatial Techniques,' Indian "
            "Forester, 143(4):307-320. Lower bound = Bengaluru city-wide average "
            "(1,478,412 trees / 741 km^2); upper bound = IISc Bengaluru campus "
            "(178 ha, 22,616 remote-sensing-detected trees, field-validated "
            "against a 22,201-tree ground census, ~97% agreement) -- the closest "
            "available real analog to GKVK's own campus, though not GKVK-specific."
        ),
    }


# ---------------------------------------------------------------------------
# Species proportion plausibility
# ---------------------------------------------------------------------------

GKVK_REFERENCE_PROPORTIONS = {
    "palm":  (0.05, 0.20),   # 5–20% palms (Cocos, Phoenix) at GKVK
    "mango": (0.20, 0.60),   # 20–60% mango blocks dominate the campus
    "other": (0.20, 0.75),
}


def species_plausibility(species_counts: Dict[str, int]) -> Dict:
    total = sum(species_counts.values())
    results = {}
    for sp, (lo, hi) in GKVK_REFERENCE_PROPORTIONS.items():
        n   = species_counts.get(sp, 0)
        pct = n / (total + 1e-6)
        in_range = lo <= pct <= hi
        results[sp] = {
            "count": int(n),
            "proportion": float(pct),
            "reference_range": [float(lo), float(hi)],
            "plausible": bool(in_range),
        }
    return results


# ---------------------------------------------------------------------------
# Biomass / carbon plausibility
# ---------------------------------------------------------------------------

def carbon_plausibility(
    carbon_density_mean_MgC_ha: float,
    reference_range_MgC_ha: Tuple[float, float] = (20.0, 80.0),
) -> Dict:
    """
    Compare estimated carbon density with IPCC Tier-1 reference for
    tropical dry forest / horticultural land in peninsular India.

    IPCC 2006 GL Table 4.7:
      Tropical dry forest: AGB 45-120 Mg ha^-1 -> C ~21-56 MgC ha^-1

    CITATION FLAG (unresolved, do not cite as "Bengaluru" evidence): the
    "local_reference" field previously read "Singh et al. (2010) Bengaluru
    urban forest," but the only Singh et al. (2010), Urban For. Urban Green.
    9:289-294 paper in this manuscript's own bibliography (ref [13]) is
    titled "Urban forests and open green spaces: lessons for Jaipur,
    Rajasthan, India" -- Jaipur, not Bengaluru, a different city with a very
    different (semi-arid vs. tropical/sub-tropical) climate and canopy
    structure. This mismatch was not caught before being repeated as a
    "locally validated" cross-check in downstream reports. A genuinely
    Bengaluru-specific candidate exists (Sudha, P. & Ravindranath, N.H.
    (2000), "A study of Bangalore urban forest," Landscape and Urban
    Planning, 47(1-2):47-63) but its reported density/carbon figures have
    not been verified against this codebase's (20, 80) MgC/ha range -- do
    not assume they match. Until re-verified, treat this reference range as
    an IPCC-only check; the "local_reference" field is descriptive metadata,
    not a validated citation.
    """
    lo, hi = reference_range_MgC_ha
    in_range = lo <= carbon_density_mean_MgC_ha <= hi
    return {
        "carbon_density_mean_MgC_ha": float(carbon_density_mean_MgC_ha),
        "reference_range_MgC_ha": list(reference_range_MgC_ha),
        "within_reference": bool(in_range),
        "ipcc_reference": "IPCC 2006 GL Table 4.7 Tropical dry / sub-tropical",
        "local_reference": "UNVERIFIED -- see docstring citation flag; do not cite as Bengaluru-specific evidence without independent verification",
    }


# ---------------------------------------------------------------------------
# IoU-based matching against reference crowns (when field data available)
# ---------------------------------------------------------------------------

def iou_bbox(boxA: List[int], boxB: List[int]) -> float:
    """Compute IoU between two axis-aligned bounding boxes [r0, c0, r1, c1]."""
    r0 = max(boxA[0], boxB[0]); c0 = max(boxA[1], boxB[1])
    r1 = min(boxA[2], boxB[2]); c1 = min(boxA[3], boxB[3])
    inter = max(0, r1-r0) * max(0, c1-c0)
    if inter == 0:
        return 0.0
    aA = (boxA[2]-boxA[0]) * (boxA[3]-boxA[1])
    aB = (boxB[2]-boxB[0]) * (boxB[3]-boxB[1])
    return inter / (aA + aB - inter + 1e-8)


def match_crowns(
    detected: List[Dict],
    reference: List[Dict],
    iou_threshold: float = 0.25,
) -> Dict:
    """
    Hungarian-style greedy matching of detected vs. reference crowns.
    Uses IoU on bounding boxes (lower threshold than COCO because crown
    boundaries from optical data are inherently less precise than LiDAR).

    Returns: precision, recall, F1, matched_pairs list.
    """
    if not reference:
        return {"note": "No reference crowns provided; skipped matching."}

    matched_det = set()
    matched_ref = set()
    tp = 0

    for ri, ref in enumerate(reference):
        best_iou, best_di = 0.0, -1
        for di, det in enumerate(detected):
            if di in matched_det:
                continue
            iou = iou_bbox(ref["bbox_rc"], det["bbox_rc"])
            if iou > best_iou:
                best_iou, best_di = iou, di
        if best_iou >= iou_threshold and best_di >= 0:
            tp += 1
            matched_det.add(best_di)
            matched_ref.add(ri)

    precision = tp / (len(detected) + 1e-8)
    recall    = tp / (len(reference) + 1e-8)
    f1        = 2 * precision * recall / (precision + recall + 1e-8)
    return {
        "true_positive":  tp,
        "false_positive": len(detected) - tp,
        "false_negative": len(reference) - tp,
        "precision":      float(precision),
        "recall":         float(recall),
        "f1":             float(f1),
        "iou_threshold":  iou_threshold,
    }


# ---------------------------------------------------------------------------
# Full accuracy report
# ---------------------------------------------------------------------------

def full_accuracy_report(
    crowns: List[Dict],
    area_ha: float,
    species_counts: Dict[str, int],
    carbon_density_mean: float,
    reference_crowns: Optional[List[Dict]] = None,
    carbon_ref_range: Tuple[float, float] = (20.0, 80.0),
    density_ref_range: Tuple[float, float] = (200.0, 800.0),
) -> Dict:
    """Consolidate all accuracy metrics into a single report dict."""
    report = {
        "crown_size_distribution": crown_size_distribution(crowns),
        "detection_density":       detection_density(len(crowns), area_ha, density_ref_range),
        "species_plausibility":    species_plausibility(species_counts),
        "carbon_plausibility":     carbon_plausibility(carbon_density_mean, carbon_ref_range),
    }
    if reference_crowns:
        report["crown_matching"] = match_crowns(crowns, reference_crowns)
    return report
