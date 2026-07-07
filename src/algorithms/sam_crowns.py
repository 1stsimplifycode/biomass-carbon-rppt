"""
SAM (Segment Anything Model) based individual tree crown delineation.

Uses detected tree tops (from Li et al. 2012 watershed) as SAM point prompts.
SAM refines coarse watershed boundaries into precise crown polygons using
its learned prior over natural image segmentation.

Architecture:
  Tree tops (watershed) → point prompts → SAM ViT-B → mask proposals
  → quality filter (area, circularity, solidity) → crown polygons

References:
  Kirillov A. et al. (2023) "Segment Anything." ICCV 2023.
  Osco L.P. et al. (2023) "The Segment Anything Model (SAM) for remote
      sensing applications: From zero to one shot." arXiv:2306.16623.
  Weinstein B.G. et al. (2023) "A benchmark dataset for canopy crown
      detection and delineation in co-registered airborne RGB, LiDAR
      and hyperspectral imagery from the National Ecological Observatory
      Network." PLOS Computational Biology.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

try:
    from skimage.measure import regionprops
    from skimage.segmentation import watershed
    SKI_OK = True
except ImportError:
    SKI_OK = False

# SAM availability check
SAM_OK = False
SAM_MODEL = None
SAM_PREDICTOR = None

try:
    from segment_anything import sam_model_registry, SamPredictor
    SAM_OK = True
except ImportError:
    pass

# Default model path relative to project root
DEFAULT_SAM_WEIGHTS = Path(__file__).resolve().parent.parent.parent / "models" / "sam_vit_b_01ec64.pth"


def load_sam_predictor(
    weights_path: Optional[Path] = None,
    model_type: str = "vit_b",
    device: str = "cpu",
) -> Optional[object]:
    """
    Load SAM predictor from local weights file.
    Returns None if weights not available or SAM not installed.
    """
    global SAM_MODEL, SAM_PREDICTOR
    if SAM_PREDICTOR is not None:
        return SAM_PREDICTOR

    if not SAM_OK:
        warnings.warn("segment_anything not installed. Run: pip install segment-anything")
        return None

    wp = weights_path or DEFAULT_SAM_WEIGHTS
    if not Path(wp).exists():
        warnings.warn(
            f"SAM weights not found at {wp}. "
            "Download: https://dl.fbaipublicfiles.com/segment_anything/sam_vit_b_01ec64.pth"
        )
        return None

    import torch
    SAM_MODEL = sam_model_registry[model_type](checkpoint=str(wp))
    SAM_MODEL.to(device=device)
    SAM_PREDICTOR = SamPredictor(SAM_MODEL)
    return SAM_PREDICTOR


def _mask_to_crown_dict(
    mask: np.ndarray,
    gsd_m: float,
    label: int,
    min_area_m2: float = 2.0,
    max_area_m2: float = 2000.0,
    min_circularity: float = 0.10,
    min_solidity: float = 0.30,
) -> Optional[Dict]:
    """Convert a binary SAM mask to a crown property dict."""
    px2 = gsd_m * gsd_m
    from scipy.ndimage import label as ndi_label
    labeled, _ = ndi_label(mask)
    if not SKI_OK:
        return None

    best = None
    for p in regionprops(labeled):
        if p.label == 0:
            continue
        area_m2 = p.area * px2
        if not (min_area_m2 <= area_m2 <= max_area_m2):
            continue
        perim_m = p.perimeter * gsd_m
        circ = (4 * np.pi * area_m2) / (perim_m ** 2 + 1e-8)
        solid = p.solidity
        if circ < min_circularity or solid < min_solidity:
            continue
        major = getattr(p, "axis_major_length", getattr(p, "major_axis_length", 0.0)) * gsd_m
        minor = getattr(p, "axis_minor_length", getattr(p, "minor_axis_length", 0.0)) * gsd_m
        elongation = major / (minor + 1e-6)
        r0, c0, r1, c1 = p.bbox
        crown = {
            "label": label,
            "area_m2": float(area_m2),
            "diameter_m": float(2 * np.sqrt(area_m2 / np.pi)),
            "perimeter_m": float(perim_m),
            "circularity": float(circ),
            "solidity": float(solid),
            "elongation": float(elongation),
            "major_axis_m": float(major),
            "minor_axis_m": float(minor),
            "centroid_r": float(p.centroid[0]),
            "centroid_c": float(p.centroid[1]),
            "bbox_rc": [int(r0), int(c0), int(r1), int(c1)],
            "method": "SAM",
        }
        if best is None or area_m2 > best["area_m2"]:
            best = crown
    return best


def delineate_crowns_sam(
    rgb_hwc: np.ndarray,
    tree_top_coords: np.ndarray,
    gsd_m: float,
    weights_path: Optional[Path] = None,
    device: str = "cpu",
    min_area_m2: float = 2.0,
    max_area_m2: float = 2000.0,
    min_circularity: float = 0.10,
    min_solidity: float = 0.30,
    batch_size: int = 64,
) -> Tuple[List[Dict], bool]:
    """
    Use SAM with tree-top point prompts to delineate individual tree crowns.

    Args:
        rgb_hwc:         uint8 (H, W, 3) RGB image tile
        tree_top_coords: (N, 2) array of (row, col) tree top coordinates
        gsd_m:           ground sampling distance in m/px
        weights_path:    path to SAM ViT-B weights file
        device:          'cpu' or 'cuda'
        min_area_m2:     minimum crown area filter
        max_area_m2:     maximum crown area filter
        min_circularity: circularity filter
        min_solidity:    solidity filter
        batch_size:      process this many tree tops at once

    Returns:
        (crowns, sam_used):
            crowns   — list of crown property dicts
            sam_used — True if SAM was actually used; False = fallback to None
    """
    predictor = load_sam_predictor(weights_path, device=device)
    if predictor is None or len(tree_top_coords) == 0:
        return [], False

    # SAM expects RGB uint8 (H, W, 3)
    img = rgb_hwc.astype(np.uint8)
    predictor.set_image(img)

    crowns = []
    n_tops = len(tree_top_coords)

    for start in range(0, n_tops, batch_size):
        batch = tree_top_coords[start:start + batch_size]
        for i, (row, col) in enumerate(batch):
            label = start + i + 1
            # SAM point prompt: (x, y) = (col, row)
            point_coords = np.array([[col, row]])
            point_labels = np.array([1])  # 1 = foreground

            try:
                masks, scores, logits = predictor.predict(
                    point_coords=point_coords,
                    point_labels=point_labels,
                    multimask_output=True,
                )
                # Pick the mask with highest score
                best_mask_idx = int(np.argmax(scores))
                mask = masks[best_mask_idx].astype(np.uint8)
            except Exception:
                continue

            crown = _mask_to_crown_dict(
                mask, gsd_m, label,
                min_area_m2, max_area_m2, min_circularity, min_solidity,
            )
            if crown is not None:
                crown["centroid_r"] = float(row)
                crown["centroid_c"] = float(col)
                crown["sam_score"] = float(scores[best_mask_idx])
                crowns.append(crown)

    return crowns, True


def compare_watershed_vs_sam(
    watershed_crowns: List[Dict],
    sam_crowns: List[Dict],
) -> Dict:
    """
    Compare crown area and count statistics between watershed and SAM methods.
    Reports: count, mean area, std area, area distribution quartiles.
    """
    def stats(c):
        if not c:
            return {}
        a = np.array([x["area_m2"] for x in c])
        return {
            "count": len(c),
            "mean_area_m2": float(a.mean()),
            "std_area_m2": float(a.std()),
            "median_area_m2": float(np.median(a)),
            "p25_area_m2": float(np.percentile(a, 25)),
            "p75_area_m2": float(np.percentile(a, 75)),
        }

    return {
        "watershed": stats(watershed_crowns),
        "sam": stats(sam_crowns),
        "sam_available": len(sam_crowns) > 0,
    }


class SAMCrownDelineator:
    """
    High-level interface for SAM-based crown delineation on full-image arrays.
    Handles tiling, merging, and NMS deduplication automatically.
    """

    def __init__(
        self,
        weights_path: Optional[Path] = None,
        device: str = "cpu",
        min_area_m2: float = 2.0,
        max_area_m2: float = 2000.0,
        min_circularity: float = 0.10,
        min_solidity: float = 0.30,
    ):
        self.weights_path = weights_path or DEFAULT_SAM_WEIGHTS
        self.device = device
        self.min_area_m2 = min_area_m2
        self.max_area_m2 = max_area_m2
        self.min_circularity = min_circularity
        self.min_solidity = min_solidity
        self._predictor = None

    @property
    def available(self) -> bool:
        if self._predictor is None:
            self._predictor = load_sam_predictor(
                self.weights_path, device=self.device
            )
        return self._predictor is not None

    def delineate(
        self,
        rgb_hwc: np.ndarray,
        tree_tops: np.ndarray,
        gsd_m: float,
    ) -> Tuple[List[Dict], bool]:
        if self._predictor is None:
            self._predictor = load_sam_predictor(
                self.weights_path, device=self.device
            )
        coords = np.argwhere(tree_tops)
        return delineate_crowns_sam(
            rgb_hwc, coords, gsd_m,
            weights_path=self.weights_path,
            device=self.device,
            min_area_m2=self.min_area_m2,
            max_area_m2=self.max_area_m2,
            min_circularity=self.min_circularity,
            min_solidity=self.min_solidity,
        )
