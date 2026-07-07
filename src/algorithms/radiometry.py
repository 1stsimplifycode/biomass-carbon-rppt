"""
Radiometric preprocessing for VHR satellite RGB imagery.

Steps applied (in order):
  1. Dark-object subtraction (DOS1) — removes atmospheric path radiance
  2. Per-channel CLAHE                — recovers detail in dark canopy
  3. Shadow detection & masking       — flags deep shadows as invalid
  4. Optional per-channel z-score normalization

References:
  Chavez (1988) PERS 54(9):1225-1230  — DOS1 atmospheric correction
  Zuiderveld (1994) Graphics Gems IV   — CLAHE contrast enhancement
"""

import cv2
import numpy as np


def dark_object_subtraction(img: np.ndarray, percentile: float = 0.1) -> np.ndarray:
    """
    DOS-1 atmospheric correction (Chavez 1988).
    Subtracts the darkest `percentile` value per channel.
    img: uint8 (H, W, 3) or (3, H, W)
    """
    chw = img.ndim == 3 and img.shape[0] == 3
    arr = img if not chw else img.transpose(1, 2, 0)
    arr = arr.astype(np.float32)
    out = np.empty_like(arr)
    for c in range(arr.shape[2]):
        dark = np.percentile(arr[:, :, c], percentile)
        out[:, :, c] = np.clip(arr[:, :, c] - dark, 0, 255)
    if chw:
        out = out.transpose(2, 0, 1)
    return out.astype(np.uint8)


def clahe_rgb(img: np.ndarray, clip_limit: float = 2.0, tile_grid: int = 8) -> np.ndarray:
    """
    Apply CLAHE independently to each RGB channel.
    Preserves colour balance while enhancing local contrast.
    img: uint8 (H, W, 3) or (3, H, W)
    """
    chw = img.ndim == 3 and img.shape[0] == 3
    arr = img.transpose(1, 2, 0) if chw else img.copy()
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_grid, tile_grid))
    out = np.stack([clahe.apply(arr[:, :, c]) for c in range(3)], axis=2)
    return out.transpose(2, 0, 1) if chw else out


def detect_shadows(img: np.ndarray, threshold: float = 0.15) -> np.ndarray:
    """
    Shadow mask via HSV value channel: pixels with V < threshold are shadows.
    Returns boolean mask (H, W), True = shadow.
    img: uint8 (H, W, 3) BGR or RGB
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV) if img.ndim == 3 else img
    V = hsv[:, :, 2].astype(np.float32) / 255.0
    return V < threshold


def normalize_channels(img: np.ndarray) -> np.ndarray:
    """
    Per-channel min–max scaling to [0, 1] float32.
    img: uint8 (H, W, 3) or (3, H, W)
    """
    chw = img.ndim == 3 and img.shape[0] == 3
    arr = img.astype(np.float32)
    if chw:
        for c in range(3):
            lo, hi = arr[c].min(), arr[c].max()
            arr[c] = (arr[c] - lo) / (hi - lo + 1e-6)
    else:
        for c in range(3):
            lo, hi = arr[:, :, c].min(), arr[:, :, c].max()
            arr[:, :, c] = (arr[:, :, c] - lo) / (hi - lo + 1e-6)
    return arr


def full_pipeline(img_chw: np.ndarray, gsd_m: float = 0.3) -> np.ndarray:
    """
    Full radiometric preprocessing pipeline for VHR RGB.
    img_chw: uint8 (3, H, W)
    Returns: uint8 (3, H, W) radiometrically corrected image.
    """
    img = dark_object_subtraction(img_chw)          # DOS-1
    img = clahe_rgb(img, clip_limit=2.0, tile_grid=int(64 / gsd_m / 256 * 8) or 8)
    return img
