"""
Crown geometric metric extraction from detection/segmentation outputs.
Computes: area, diameter, perimeter, circularity, compactness, elongation, etc.
"""
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False

try:
    from shapely.geometry import Polygon
    SHAPELY_AVAILABLE = True
except ImportError:
    SHAPELY_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class CrownMetricExtractor:
    """
    Extracts geometric crown metrics from bounding boxes or polygon masks.

    Per-crown features:
        area_px        : crown area in pixels
        area_m2        : crown area in m² (requires pixel_size_m)
        diameter_m     : equivalent circle diameter from area
        perimeter_px   : perimeter in pixels (from contour)
        circularity    : 4π × area / perimeter² ∈ [0, 1]
        compactness    : area / bounding_box_area
        elongation     : major_axis / minor_axis (PCA of crown)
        bbox_w, bbox_h : bounding box width/height in pixels
        aspect_ratio   : bbox_w / bbox_h
    """

    def __init__(self, pixel_size_m: float = 1.0):
        self.pixel_size_m = pixel_size_m  # Ground sample distance in metres

    def metrics_from_mask(self, mask: np.ndarray) -> Dict[str, float]:
        """
        Compute metrics for a single binary crown mask (H×W, uint8).
        """
        if not CV2_AVAILABLE:
            return self._metrics_simple(mask)

        area_px = float(mask.sum())
        if area_px == 0:
            return self._zero_metrics()

        contours, _ = cv2.findContours(
            mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        if not contours:
            return self._zero_metrics()

        cnt = max(contours, key=cv2.contourArea)
        perimeter_px = float(cv2.arcLength(cnt, closed=True))
        x, y, w, h = cv2.boundingRect(cnt)

        # Circularity
        circularity = (4 * np.pi * area_px / (perimeter_px ** 2 + 1e-8)) if perimeter_px > 0 else 0.0

        # Elongation via PCA of contour points
        pts = cnt.reshape(-1, 2).astype(np.float32)
        if len(pts) >= 5:
            _, (ma, mi), _ = cv2.fitEllipse(pts) if len(pts) >= 5 else (None, (1, 1), None)
            elongation = float(max(ma, mi) / (min(ma, mi) + 1e-8))
        else:
            elongation = 1.0

        area_m2 = area_px * self.pixel_size_m ** 2
        diameter_m = 2 * np.sqrt(area_m2 / np.pi)

        return {
            "area_px": area_px,
            "area_m2": area_m2,
            "diameter_m": diameter_m,
            "perimeter_px": perimeter_px,
            "circularity": circularity,
            "compactness": area_px / (w * h + 1e-8),
            "elongation": elongation,
            "bbox_w": float(w),
            "bbox_h": float(h),
            "aspect_ratio": float(w) / (h + 1e-8),
        }

    def metrics_from_bbox(
        self, x1: float, y1: float, x2: float, y2: float
    ) -> Dict[str, float]:
        """
        Approximate metrics from axis-aligned bounding box (x1,y1,x2,y2) pixels.
        """
        w = x2 - x1
        h = y2 - y1
        # Estimate area assuming elliptical crown
        area_px = np.pi * (w / 2) * (h / 2)
        area_m2 = area_px * self.pixel_size_m ** 2
        diameter_m = (w + h) / 2 * self.pixel_size_m
        perimeter_px = np.pi * (3 * (w + h) / 2 - np.sqrt((3 * w + h) * (w + 3 * h))) / 4

        return {
            "area_px": area_px,
            "area_m2": area_m2,
            "diameter_m": diameter_m,
            "perimeter_px": perimeter_px,
            "circularity": 4 * np.pi * area_px / (perimeter_px ** 2 + 1e-8),
            "compactness": area_px / (w * h + 1e-8),
            "elongation": max(w, h) / (min(w, h) + 1e-8),
            "bbox_w": float(w),
            "bbox_h": float(h),
            "aspect_ratio": float(w) / (h + 1e-8),
        }

    def _metrics_simple(self, mask: np.ndarray) -> Dict[str, float]:
        area_px = float(mask.sum())
        area_m2 = area_px * self.pixel_size_m ** 2
        rows = np.any(mask, axis=1)
        cols = np.any(mask, axis=0)
        r1, r2 = np.where(rows)[0][[0, -1]] if rows.any() else (0, 0)
        c1, c2 = np.where(cols)[0][[0, -1]] if cols.any() else (0, 0)
        h, w = r2 - r1 + 1, c2 - c1 + 1
        return {
            "area_px": area_px,
            "area_m2": area_m2,
            "diameter_m": 2 * np.sqrt(area_m2 / np.pi),
            "perimeter_px": float(2 * (h + w)),
            "circularity": 0.8,
            "compactness": area_px / (h * w + 1e-8),
            "elongation": max(h, w) / (min(h, w) + 1e-8),
            "bbox_w": float(w),
            "bbox_h": float(h),
            "aspect_ratio": float(w) / (h + 1e-8),
        }

    def _zero_metrics(self) -> Dict[str, float]:
        return {k: 0.0 for k in [
            "area_px", "area_m2", "diameter_m", "perimeter_px",
            "circularity", "compactness", "elongation",
            "bbox_w", "bbox_h", "aspect_ratio"
        ]}

    def batch_from_detections(
        self,
        boxes: np.ndarray,
        masks: Optional[List[np.ndarray]] = None,
    ) -> List[Dict[str, float]]:
        """
        Process a batch of detections.
        boxes: (N, 4) array of [x1, y1, x2, y2]
        masks: list of N binary masks (optional, preferred over boxes)
        """
        results = []
        for i, box in enumerate(boxes):
            if masks is not None and i < len(masks):
                m = masks[i]
                if m.ndim == 3:
                    m = m.squeeze()
                m = (m > 0.5).astype(np.uint8)
                results.append(self.metrics_from_mask(m))
            else:
                results.append(self.metrics_from_bbox(*box))
        return results
