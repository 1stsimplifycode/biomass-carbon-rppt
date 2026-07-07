"""
Individual tree-top detection and crown delineation for sub-0.5 m VHR imagery.

Algorithm:
  1. Gaussian scale-space smoothing of the vegetation index at σ proportional
     to the expected crown radius (Lindeberg 1998 scale selection).
  2. Local-maxima detection with a minimum inter-tree spacing (Li et al. 2012).
  3. Marker-controlled watershed on the inverted VI surface, seeded by
     detected tree tops, constrained to the vegetation mask.
  4. Region filtering by area, circularity, and compactness.

References:
  Li W. et al. (2012) "A New Method for Segmenting Individual Trees from the
      Lidar Point Cloud" PE&RS 78(1): 75-84.
  Ke Y. & Quackenbush L.J. (2011) "A review of methods for automatic
      individual tree-crown detection and delineation from passive remote
      sensing" IJRS 32(17): 4725-4747.
  Lindeberg T. (1998) "Feature detection with automatic scale selection"
      IJCV 30(2): 79-116.
  Dalponte M. et al. (2016) "Tree-centric mapping of forest carbon density
      from airborne laser scanning and hyperspectral data" Methods Ecol. Evol.
      7(10): 1-11.
  Popescu S.C. & Wynne R.H. (2004) "Seeing the Trees in the Forest: Using
      Lidar and Multispectral Data Fusion with Local Filtering and Variable
      Window Size for Estimating Tree Height" PE&RS 70(5): 589-604.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from scipy.ndimage import (
    distance_transform_edt,
    gaussian_filter,
    label as ndi_label,
)

try:
    from skimage.feature import peak_local_max
    from skimage.measure import regionprops
    from skimage.segmentation import watershed
    SKI_OK = True
except ImportError:
    SKI_OK = False


# ---------------------------------------------------------------------------
# Step 1 – Scale-space vegetation-index smoothing
# ---------------------------------------------------------------------------

def smooth_vi_multiscale(
    vi: np.ndarray,
    gsd_m: float,
    sigmas_m: Tuple[float, ...] = (0.5, 1.5, 3.0),
) -> np.ndarray:
    """
    Gaussian scale-space smoothing of vegetation index (Lindeberg 1998).

    Returns the channel-wise *maximum* across scales — this approximates a
    scale-normalised LoG response and highlights crown-scale blobs.

    Args:
        vi:       2-D float32 vegetation index (ExG composite or NDVI)
        gsd_m:    ground sample distance (m per pixel)
        sigmas_m: smoothing sigmas in metres (corresponding to ~0.5×, 1.5×, 3× crown radius)

    Returns:
        Smoothed VI: float32 (H, W)
    """
    smoothed = [gaussian_filter(vi, sigma=max(0.5, s / gsd_m)) for s in sigmas_m]
    return np.max(np.stack(smoothed, axis=0), axis=0).astype(np.float32)


# ---------------------------------------------------------------------------
# Step 2 – Tree-top detection (local maxima)
# ---------------------------------------------------------------------------

def detect_tree_tops(
    vi_smooth: np.ndarray,
    gsd_m: float,
    min_dist_m: float = 3.0,
    min_vi: float = 0.04,
    exclude_border: int = 3,
) -> np.ndarray:
    """
    Detect tree tops as local maxima in a smoothed vegetation-index map.

    Implements the variable-window local-maxima approach (Popescu & Wynne 2004,
    Li et al. 2012) with a fixed minimum inter-crown spacing appropriate for
    tropical trees imaged at sub-0.5 m GSD.

    Args:
        vi_smooth:      smoothed VI map (H, W), float32
        gsd_m:          ground sample distance (m/px)
        min_dist_m:     minimum centre-to-centre distance between detected tops (m)
        min_vi:         minimum VI value for a valid tree top
        exclude_border: pixel margin excluded from detection (avoids tile edge artefacts)

    Returns:
        Boolean (H, W) mask — True at detected tree-top pixels.
    """
    min_dist_px = max(1, int(round(min_dist_m / gsd_m)))

    if SKI_OK:
        coords = peak_local_max(
            vi_smooth,
            min_distance=min_dist_px,
            threshold_abs=min_vi,
            exclude_border=exclude_border,
        )
        tops = np.zeros(vi_smooth.shape, dtype=bool)
        if len(coords):
            tops[coords[:, 0], coords[:, 1]] = True
    else:
        # Fallback: dilation-based local-maxima (OpenCV)
        kernel = cv2.getStructuringElement(
            cv2.MORPH_ELLIPSE, (2 * min_dist_px + 1, 2 * min_dist_px + 1)
        )
        dilated = cv2.dilate(vi_smooth, kernel)
        tops = (vi_smooth == dilated) & (vi_smooth > min_vi)
        # Exclude border
        tops[:exclude_border, :] = False
        tops[-exclude_border:, :] = False
        tops[:, :exclude_border] = False
        tops[:, -exclude_border:] = False

    return tops


# ---------------------------------------------------------------------------
# Step 3 – Marker-controlled watershed crown delineation
# ---------------------------------------------------------------------------

def delineate_crowns_watershed(
    vi: np.ndarray,
    tree_tops: np.ndarray,
    veg_mask: np.ndarray,
) -> np.ndarray:
    """
    Marker-controlled watershed segmentation of individual tree crowns.

    Seeds (markers) = detected tree tops.
    "Elevation" surface = inverted VI (high vegetation = low elevation → basins).
    Constraint = vegetation mask (non-vegetation pixels are barriers).

    Implements the approach of Li et al. (2012) adapted for optical imagery.

    Args:
        vi:         vegetation index (H, W), float32
        tree_tops:  boolean mask of tree-top seeds (H, W)
        veg_mask:   binary vegetation mask (H, W), 1=vegetation

    Returns:
        Integer label map (H, W): 0 = background / non-vegetation, ≥1 = crown IDs.
    """
    if SKI_OK:
        markers, _ = ndi_label(tree_tops)
        # Invert VI so watershed fills from basins (valley-filling paradigm)
        surface = -vi.astype(np.float64)
        labels = watershed(surface, markers=markers, mask=veg_mask.astype(bool))
    else:
        # OpenCV-based fallback
        # Distance transform as proxy surface (similar to CHM watershed)
        dist = distance_transform_edt(veg_mask).astype(np.float32)
        tops_u8 = tree_tops.astype(np.uint8) * 255
        _, markers = cv2.connectedComponents(tops_u8)
        labels = cv2.watershed(
            np.stack([dist, dist, dist], axis=2).astype(np.uint8),
            markers.astype(np.int32),
        )
        labels[labels < 0] = 0

    return labels.astype(np.int32)


# ---------------------------------------------------------------------------
# Step 4 – Crown polygon extraction and quality filtering
# ---------------------------------------------------------------------------

def extract_crown_polygons(
    labels: np.ndarray,
    gsd_m: float,
    min_area_m2: float = 2.0,
    max_area_m2: float = 2000.0,
    min_circularity: float = 0.10,
    min_solidity: float = 0.30,
) -> List[Dict]:
    """
    Extract per-crown geometric properties from a label map and apply
    quality filters consistent with ISPRS publication standards.

    Args:
        labels:          integer label map (H, W)
        gsd_m:           ground sample distance (m/px)
        min_area_m2:     minimum crown area (m²)
        max_area_m2:     maximum crown area (m²)
        min_circularity: 4π·A / P² — rejects non-vegetation artefacts (< 0.10)
        min_solidity:    area / convex-hull-area — rejects fragmented regions

    Returns:
        List of dicts, one per accepted crown, with keys:
        label, area_m2, diameter_m, circularity, solidity, elongation,
        centroid_r, centroid_c, bbox_rc (r0,c0,r1,c1), perimeter_m
    """
    px2 = gsd_m * gsd_m
    crowns = []

    if SKI_OK:
        props_list = regionprops(labels)
        for p in props_list:
            if p.label == 0:
                continue
            area_px   = p.area
            area_m2   = area_px * px2
            if not (min_area_m2 <= area_m2 <= max_area_m2):
                continue
            perim_m   = p.perimeter * gsd_m
            circ      = (4 * np.pi * area_m2) / (perim_m ** 2 + 1e-8)
            solid     = p.solidity
            if circ < min_circularity or solid < min_solidity:
                continue
            major     = getattr(p, "axis_major_length", getattr(p, "major_axis_length", 0.0)) * gsd_m
            minor     = getattr(p, "axis_minor_length", getattr(p, "minor_axis_length", 0.0)) * gsd_m
            elongation = major / (minor + 1e-6)
            r0, c0, r1, c1 = p.bbox
            crowns.append({
                "label":        int(p.label),
                "area_m2":      float(area_m2),
                "diameter_m":   float(2 * np.sqrt(area_m2 / np.pi)),
                "perimeter_m":  float(perim_m),
                "circularity":  float(circ),
                "solidity":     float(solid),
                "elongation":   float(elongation),
                "major_axis_m": float(major),
                "minor_axis_m": float(minor),
                "centroid_r":   float(p.centroid[0]),
                "centroid_c":   float(p.centroid[1]),
                "bbox_rc":      [int(r0), int(c0), int(r1), int(c1)],
            })
    else:
        # cv2 contour fallback
        for lbl in range(1, labels.max() + 1):
            cmask = (labels == lbl).astype(np.uint8)
            cnts, _ = cv2.findContours(cmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not cnts:
                continue
            cnt = max(cnts, key=cv2.contourArea)
            area_px = cv2.contourArea(cnt)
            area_m2 = area_px * px2
            if not (min_area_m2 <= area_m2 <= max_area_m2):
                continue
            perim_m = cv2.arcLength(cnt, True) * gsd_m
            circ = (4 * np.pi * area_m2) / (perim_m ** 2 + 1e-8)
            if circ < min_circularity:
                continue
            M = cv2.moments(cnt)
            cr = M["m01"] / (M["m00"] + 1e-6)
            cc = M["m10"] / (M["m00"] + 1e-6)
            x, y, w, h = cv2.boundingRect(cnt)
            crowns.append({
                "label": int(lbl),
                "area_m2": float(area_m2),
                "diameter_m": float(2 * np.sqrt(area_m2 / np.pi)),
                "perimeter_m": float(perim_m),
                "circularity": float(circ),
                "solidity": 1.0,
                "elongation": float(max(h, w) / (min(h, w) + 1e-6)),
                "major_axis_m": float(max(h, w) * gsd_m),
                "minor_axis_m": float(min(h, w) * gsd_m),
                "centroid_r": float(cr),
                "centroid_c": float(cc),
                "bbox_rc": [int(y), int(x), int(y+h), int(x+w)],
            })

    return crowns


# ---------------------------------------------------------------------------
# Full pipeline convenience wrapper
# ---------------------------------------------------------------------------

def detect_and_delineate(
    vi: np.ndarray,
    veg_mask: np.ndarray,
    gsd_m: float,
    min_dist_m: float = 3.0,
    min_vi: float = 0.04,
    sigmas_m: Tuple[float, ...] = (0.5, 1.5, 3.0),
    min_area_m2: float = 2.0,
    max_area_m2: float = 2000.0,
    min_circularity: float = 0.10,
    min_solidity: float = 0.30,
) -> Tuple[np.ndarray, np.ndarray, List[Dict]]:
    """
    End-to-end tree-top detection and crown delineation.

    Returns:
        vi_smooth:  scale-space smoothed VI (H, W)
        labels:     crown label map (H, W)
        crowns:     list of crown property dicts
    """
    vi_smooth = smooth_vi_multiscale(vi, gsd_m, sigmas_m)
    tree_tops = detect_tree_tops(vi_smooth, gsd_m, min_dist_m=min_dist_m, min_vi=min_vi)
    labels    = delineate_crowns_watershed(vi, tree_tops, veg_mask)
    crowns    = extract_crown_polygons(
        labels, gsd_m,
        min_area_m2=min_area_m2,
        max_area_m2=max_area_m2,
        min_circularity=min_circularity,
        min_solidity=min_solidity,
    )
    return vi_smooth, labels, crowns
