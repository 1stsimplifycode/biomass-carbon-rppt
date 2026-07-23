"""
Trimmed vendor of src/features/spectral_bank.py: only the three feature
groups actually used in the manuscript's 51-feature multimodal_features_v3.npz
set (vegetation indices, colour-space channels, Gabor texture bank) plus their
shared helpers. compute_all/fit_pca/compute_pca/compute_log_pyramid/
compute_morphological/compute_gradient_pyramid/extract_crown_features are
deliberately NOT vendored -- see core/VENDORED_FROM.md.

VENDORED: adapted (methods trimmed) from src/features/spectral_bank.py in the
parent repository -- see core/VENDORED_FROM.md for provenance.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _safe_ratio(num: np.ndarray, den: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    """Division with epsilon guard to avoid NaN/Inf."""
    return num / (den + eps)


def _to_float32(arr: np.ndarray) -> np.ndarray:
    return np.asarray(arr, dtype=np.float32)


def _norm01(arr: np.ndarray) -> np.ndarray:
    """Min-max normalise to [0, 1] float32; constant arrays return 0.5."""
    mn, mx = float(arr.min()), float(arr.max())
    if mx - mn < 1e-8:
        return np.full_like(arr, 0.5, dtype=np.float32)
    return ((arr - mn) / (mx - mn)).astype(np.float32)


# ---------------------------------------------------------------------------
# SpectralBank (trimmed)
# ---------------------------------------------------------------------------

class SpectralBank:
    """
    Compute the manuscript's three RGB-derived feature groups (vegetation
    indices, colour-space channels, Gabor texture) from an input image patch.
    """

    def __init__(self, band_names: List[str]):
        self.band_names = [str(n) for n in band_names]

    def _extract_rgb(
        self, img: np.ndarray, band_names: List[str]
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Extract R, G, B planes normalised to [0, 1]."""
        aliases = {
            "red": ["red", "r", "band_1", "band1", "b1"],
            "green": ["green", "g", "band_2", "band2", "b2"],
            "blue": ["blue", "b", "band_3", "band3", "b3"],
        }
        planes = {}
        for channel, ali in aliases.items():
            idx = next(
                (i for i, n in enumerate(band_names) if n.lower() in ali), None
            )
            if idx is not None and img.ndim == 3 and idx < img.shape[2]:
                arr = img[:, :, idx]
            elif img.ndim == 3 and img.shape[2] >= 3:
                # Fallback positional: R=0, G=1, B=2
                idx = {"red": 0, "green": 1, "blue": 2}[channel]
                arr = img[:, :, idx]
            else:
                arr = img[:, :, 0] if img.ndim == 3 else img
            mx = float(arr.max())
            if mx > 1.0:
                arr = arr / 255.0
            planes[channel] = arr.astype(np.float32)
        return planes["red"], planes["green"], planes["blue"]

    # ------------------------------------------------------------------
    # 1. Vegetation Indices
    # ------------------------------------------------------------------

    def compute_vegetation_indices(
        self,
        R: np.ndarray,
        G: np.ndarray,
        B: np.ndarray,
    ) -> Dict[str, np.ndarray]:
        """
        Compute 15 vegetation indices from normalised [0,1] RGB.

        ExG   Excess Green: 2G - R - B  (Woebbecke 1995)
        GLI   Green Leaf Index: (2G-R-B)/(2G+R+B)  (Louhaichi 2001)
        VARI  Visible Atmospherically Resistant Index: (G-R)/(G+R-B)  (Gitelson 2002)
        NGRDI Normalised Green-Red Difference: (G-R)/(G+R)  (Tucker 1979)
        ExGR  ExG - ExR; ExR = 1.4R - G  (Meyer 1998)
        VEG   Vegetation Index: G/(R^a * B^(1-a)), a=0.667  (Hague 2006)
        CIVE  Colour Index of Vegetation Extraction: 0.441R-0.811G+0.385B+18.78745  (Kataoka 2003)
        MGRVI Modified Green Red Vegetation: (G^2-R^2)/(G^2+R^2)  (Bendig 2015)
        RGBVI RGB Vegetation Index: (G^2-B*R)/(G^2+B*R)  (Bendig 2015)
        TGI   Triangular Greenness Index: G-0.39R-0.61B  (Hunt 2011)
        VDVI  Visible Difference Vegetation: (2G-R-B)/(2G+R+B)  = GLI alias
        SAVI_p  Soil-adjusted VI proxy using G as NIR: (G-R)/(G+R+0.5)*1.5
        NRDI  Normalised Red Difference: (R-B)/(R+B)
        BI    Brightness Index: sqrt((R^2+G^2+B^2)/3)
        SI    Saturation Index: (max(R,G,B)-min(R,G,B))/max(R,G,B)
        """
        eps = 1e-6
        indices: Dict[str, np.ndarray] = {}

        indices["ExG"] = _to_float32(2 * G - R - B)
        indices["GLI"] = _to_float32(_safe_ratio(2 * G - R - B, 2 * G + R + B, eps))
        indices["VARI"] = _to_float32(_safe_ratio(G - R, G + R - B, eps))
        indices["NGRDI"] = _to_float32(_safe_ratio(G - R, G + R, eps))

        ExR = _to_float32(1.4 * R - G)
        ExG = _to_float32(2 * G - R - B)
        indices["ExGR"] = _to_float32(ExG - ExR)

        a = 0.667
        R_safe = np.clip(R, eps, None)
        B_safe = np.clip(B, eps, None)
        indices["VEG"] = _to_float32(_safe_ratio(G, R_safe ** a * B_safe ** (1 - a), eps))

        indices["CIVE"] = _to_float32(0.441 * R - 0.811 * G + 0.385 * B + 18.78745 / 255.0)

        indices["MGRVI"] = _to_float32(_safe_ratio(G ** 2 - R ** 2, G ** 2 + R ** 2, eps))
        indices["RGBVI"] = _to_float32(_safe_ratio(G ** 2 - B * R, G ** 2 + B * R, eps))
        indices["TGI"] = _to_float32(G - 0.39 * R - 0.61 * B)
        indices["VDVI"] = _to_float32(_safe_ratio(2 * G - R - B, 2 * G + R + B, eps))

        indices["SAVI_p"] = _to_float32(_safe_ratio(G - R, G + R + 0.5, eps) * 1.5)
        indices["NRDI"] = _to_float32(_safe_ratio(R - B, R + B, eps))
        indices["BI"] = _to_float32(np.sqrt((R ** 2 + G ** 2 + B ** 2) / 3.0 + eps))

        rgb_max = np.maximum.reduce([R, G, B])
        rgb_min = np.minimum.reduce([R, G, B])
        indices["SI"] = _to_float32(_safe_ratio(rgb_max - rgb_min, rgb_max, eps))

        return {k: v.astype(np.float32) for k, v in indices.items()}

    # ------------------------------------------------------------------
    # 2. Color space transforms
    # ------------------------------------------------------------------

    def compute_color_spaces(
        self,
        img: np.ndarray,
        band_names: Optional[List[str]] = None,
    ) -> Dict[str, np.ndarray]:
        """
        Compute HSV (3), CIE Lab (3), YCbCr (3) = 9 color channels.

        Input: (H, W, C) float32; RGB channels extracted automatically.
        Returns: dict {name -> (H, W) float32 normalised [0,1]}
        """
        if band_names is None:
            band_names = self.band_names
        R, G, B = self._extract_rgb(img, band_names)

        rgb_uint8 = np.stack([
            (R * 255).clip(0, 255).astype(np.uint8),
            (G * 255).clip(0, 255).astype(np.uint8),
            (B * 255).clip(0, 255).astype(np.uint8),
        ], axis=-1)  # (H, W, 3) RGB

        bgr = cv2.cvtColor(rgb_uint8, cv2.COLOR_RGB2BGR)
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2Lab).astype(np.float32)
        ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb).astype(np.float32)

        channels: Dict[str, np.ndarray] = {
            "HSV_H": _norm01(hsv[:, :, 0]),
            "HSV_S": _norm01(hsv[:, :, 1]),
            "HSV_V": _norm01(hsv[:, :, 2]),
            "Lab_L": _norm01(lab[:, :, 0]),
            "Lab_a": _norm01(lab[:, :, 1]),
            "Lab_b": _norm01(lab[:, :, 2]),
            "YCbCr_Y": _norm01(ycrcb[:, :, 0]),
            "YCbCr_Cb": _norm01(ycrcb[:, :, 1]),
            "YCbCr_Cr": _norm01(ycrcb[:, :, 2]),
        }
        return channels

    # ------------------------------------------------------------------
    # 3. Gabor filter bank
    # ------------------------------------------------------------------

    def compute_gabor_bank(
        self,
        gray: np.ndarray,
        n_orientations: int = 8,
        wavelengths: Tuple[int, ...] = (3, 5, 8, 13, 21),
    ) -> Tuple[np.ndarray, List[str]]:
        """
        Gabor filter bank: n_orientations x len(wavelengths) responses.

        Manuscript's 51-feature set uses n_orientations=4, wavelengths=(3,8,21)
        (12 features) -- see scripts/extract_multimodal_features.py.

        Reference: Manjunath & Ma (1996), Clausi & Jernigan (2000)
        """
        gray_f32 = _to_float32(gray)
        if gray_f32.max() > 1.0:
            gray_f32 = gray_f32 / 255.0

        angles = [i * 180.0 / n_orientations for i in range(n_orientations)]
        responses: List[np.ndarray] = []
        names: List[str] = []

        for lam in wavelengths:
            for theta_deg in angles:
                theta_rad = np.deg2rad(theta_deg)
                sigma = lam * 0.56  # bandwidth ~1 octave
                gamma = 0.5         # spatial aspect ratio
                psi = 0.0           # phase offset

                kernel = cv2.getGaborKernel(
                    ksize=(int(6 * sigma) | 1, int(6 * sigma) | 1),
                    sigma=sigma,
                    theta=theta_rad,
                    lambd=float(lam),
                    gamma=gamma,
                    psi=psi,
                    ktype=cv2.CV_32F,
                )
                resp = cv2.filter2D(gray_f32, cv2.CV_32F, kernel)
                responses.append(_norm01(np.abs(resp)))
                names.append(f"Gabor_{int(theta_deg)}_{lam}")

        arr = np.stack(responses, axis=-1).astype(np.float32)
        return arr, names
