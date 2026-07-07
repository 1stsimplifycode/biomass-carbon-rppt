"""
Spectral and structural feature bank for VHR remote sensing imagery.

Generates a comprehensive feature stack from RGB (minimum) or any multi-band input.
Scales transparently from 3-band RGB to 200+ band hyperspectral inputs.

Feature groups
--------------
1. Vegetation indices (15) — RGB-derived proxies for chlorophyll, biomass, stress.
2. Color space channels (9) — HSV, CIE Lab, YCbCr.
3. Gabor filter bank (40) — texture/frequency at 8 angles × 5 wavelengths.
4. Laplacian of Gaussian pyramid (5) — multi-scale edge/blob detector.
5. Morphological top-hat (4) — bright/dark structure at 5px and 11px.
6. PCA components (10) — decorrelated global variance from RGB + VI + color.
7. Gradient magnitude pyramid (3) — multi-scale Sobel MI proxy.

Total: 86 feature channels from RGB alone.

References
----------
- ExG, GLI, VARI: Woebbecke et al. (1995), Louhaichi et al. (2001)
- NGRDI: Tucker (1979)
- VEG: Hague et al. (2006)
- CIVE: Kataoka et al. (2003)
- MGRVI, RGBVI: Bendig et al. (2015)
- TGI: Hunt et al. (2011)
- VDVI: Wang et al. (2015)
- Gabor: Manjunath & Ma (1996), Clausi & Jernigan (2000)
- LoG: Lindeberg (1998) scale-space theory
- Morphological top-hat: Serra (1982)
"""

from __future__ import annotations

import warnings
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import scipy.ndimage as ndi
from sklearn.decomposition import PCA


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


def _disk_kernel(radius: int) -> np.ndarray:
    """Create circular structuring element."""
    sz = 2 * radius + 1
    y, x = np.ogrid[-radius:radius + 1, -radius:radius + 1]
    return (x ** 2 + y ** 2 <= radius ** 2).astype(np.uint8)


# ---------------------------------------------------------------------------
# SpectralBank
# ---------------------------------------------------------------------------

class SpectralBank:
    """
    Compute all derivable spectral and structural features from an input image.

    The class is stateful only for PCA (requires fit before transform).
    All other methods are stateless and can be called independently.

    Parameters
    ----------
    band_names : list[str]
        Names of the input image channels in order.
    """

    # Standard wavelength hints for optical channels (nm)
    WAVELENGTH_HINTS: Dict[str, float] = {
        "red": 665.0, "green": 560.0, "blue": 490.0,
        "nir": 842.0, "red_edge": 705.0, "coastal": 443.0,
        "swir1": 1610.0, "swir2": 2190.0, "pan": 600.0,
    }

    def __init__(self, band_names: List[str]):
        self.band_names = [str(n) for n in band_names]
        self._pca: Optional[PCA] = None
        self._pca_input_bands: Optional[List[str]] = None  # channels used to fit PCA

    # ------------------------------------------------------------------
    # Master entry point
    # ------------------------------------------------------------------

    def compute_all(
        self,
        img_hwc: np.ndarray,
        band_names: Optional[List[str]] = None,
        fit_pca: bool = True,
        gabor_orientations: int = 8,
        gabor_wavelengths: Tuple[int, ...] = (3, 5, 8, 13, 21),
        log_sigmas: Tuple[float, ...] = (1.0, 2.0, 4.0, 8.0, 16.0),
        n_pca_components: int = 10,
    ) -> Tuple[np.ndarray, List[str]]:
        """
        Compute all feature channels from an (H, W, C) float32 input.

        Parameters
        ----------
        img_hwc : (H, W, C) float32 array in [0, 255] or [0, 1]
        band_names : channel names (defaults to self.band_names)
        fit_pca : fit PCA on this image before projecting
        gabor_orientations : number of Gabor orientations
        gabor_wavelengths : kernel wavelengths in pixels
        log_sigmas : LoG sigma values in pixels
        n_pca_components : number of PCA components to retain

        Returns
        -------
        features : (H, W, N) float32
        names : list of N feature name strings
        """
        if band_names is None:
            band_names = self.band_names
        img = _to_float32(img_hwc)
        H, W = img.shape[:2]

        # Locate RGB channels
        red, green, blue = self._extract_rgb(img, band_names)

        # Per-pixel features
        vi_dict = self.compute_vegetation_indices(red, green, blue)
        cs_dict = self.compute_color_spaces(img, band_names)
        gray = 0.2989 * red + 0.5870 * green + 0.1140 * blue

        gabor_arr, gabor_names = self.compute_gabor_bank(
            gray, n_orientations=gabor_orientations, wavelengths=gabor_wavelengths
        )
        log_arr, log_names = self.compute_log_pyramid(gray, sigmas=log_sigmas)
        morph_arr, morph_names = self.compute_morphological(gray)
        grad_arr, grad_names = self.compute_gradient_pyramid(gray, scales=(1, 2, 4))

        # PCA on [RGB + VI + color spaces]
        base_for_pca = [red, green, blue]
        base_names_pca = ["red", "green", "blue"]
        for k, v in vi_dict.items():
            base_for_pca.append(v)
            base_names_pca.append(k)
        for k, v in cs_dict.items():
            base_for_pca.append(v)
            base_names_pca.append(k)
        base_stack = np.stack(base_for_pca, axis=-1)  # (H, W, K)

        if fit_pca or self._pca is None:
            self.fit_pca(base_stack, n_components=min(n_pca_components, base_stack.shape[-1] - 1))
            self._pca_input_bands = base_names_pca
        pca_arr = self.compute_pca(base_stack)  # (H, W, n_pca)

        # Stack everything
        parts: List[np.ndarray] = []
        names: List[str] = []

        for k, v in vi_dict.items():
            parts.append(v[:, :, np.newaxis])
            names.append(k)
        for k, v in cs_dict.items():
            parts.append(v[:, :, np.newaxis])
            names.append(k)
        parts.append(gabor_arr)
        names.extend(gabor_names)
        parts.append(log_arr)
        names.extend(log_names)
        parts.append(morph_arr)
        names.extend(morph_names)
        parts.append(pca_arr)
        names.extend([f"PCA_{i}" for i in range(pca_arr.shape[-1])])
        parts.append(grad_arr)
        names.extend(grad_names)

        features = np.concatenate(parts, axis=-1).astype(np.float32)
        return features, names

    # ------------------------------------------------------------------
    # Channel extraction helpers
    # ------------------------------------------------------------------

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

        Returns
        -------
        dict {name -> (H, W) float32}

        Indices
        -------
        ExG   Excess Green: 2G - R - B  (Woebbecke 1995)
        GLI   Green Leaf Index: (2G-R-B)/(2G+R+B)  (Louhaichi 2001)
        VARI  Visible Atmospherically Resistant Index: (G-R)/(G+R-B)  (Gitelson 2002)
        NGRDI Normalised Green-Red Difference: (G-R)/(G+R)  (Tucker 1979)
        ExGR  ExG - ExR; ExR = 1.4R - G  (Meyer 1998)
        VEG   Vegetation Index: G/(R^a * B^(1-a)), a=0.667  (Hague 2006)
        CIVE  Colour Index of Vegetation Extraction: 0.441R-0.811G+0.385B+18.78745  (Kataoka 2003)
        MGRVI Modified Green Red Vegetation: (G²-R²)/(G²+R²)  (Bendig 2015)
        RGBVI RGB Vegetation Index: (G²-B*R)/(G²+B*R)  (Bendig 2015)
        TGI   Triangular Greenness Index: G-0.39R-0.61B  (Hunt 2011)
        VDVI  Visible Difference Vegetation: (2G-R-B)/(2G+R+B)  = GLI alias
        SAVI_p  Soil-adjusted VI proxy using G as NIR: (G-R)/(G+R+0.5)*1.5
        NRDI  Normalised Red Difference: (R-B)/(R+B)
        BI    Brightness Index: sqrt((R²+G²+B²)/3)
        SI    Saturation Index: (max(R,G,B)-min(R,G,B))/max(R,G,B)
        """
        eps = 1e-6
        indices: Dict[str, np.ndarray] = {}

        indices["ExG"]    = _to_float32(2*G - R - B)
        indices["GLI"]    = _to_float32(_safe_ratio(2*G - R - B, 2*G + R + B, eps))
        indices["VARI"]   = _to_float32(_safe_ratio(G - R, G + R - B, eps))
        indices["NGRDI"]  = _to_float32(_safe_ratio(G - R, G + R, eps))

        ExR = _to_float32(1.4*R - G)
        ExG = _to_float32(2*G - R - B)
        indices["ExGR"]   = _to_float32(ExG - ExR)

        a = 0.667
        R_safe = np.clip(R, eps, None)
        B_safe = np.clip(B, eps, None)
        indices["VEG"]    = _to_float32(_safe_ratio(G, R_safe**a * B_safe**(1-a), eps))

        indices["CIVE"]   = _to_float32(0.441*R - 0.811*G + 0.385*B + 18.78745 / 255.0)

        indices["MGRVI"]  = _to_float32(_safe_ratio(G**2 - R**2, G**2 + R**2, eps))
        indices["RGBVI"]  = _to_float32(_safe_ratio(G**2 - B*R, G**2 + B*R, eps))
        indices["TGI"]    = _to_float32(G - 0.39*R - 0.61*B)
        indices["VDVI"]   = _to_float32(_safe_ratio(2*G - R - B, 2*G + R + B, eps))

        # SAVI proxy (G as NIR surrogate)
        indices["SAVI_p"] = _to_float32(_safe_ratio(G - R, G + R + 0.5, eps) * 1.5)
        indices["NRDI"]   = _to_float32(_safe_ratio(R - B, R + B, eps))
        indices["BI"]     = _to_float32(np.sqrt((R**2 + G**2 + B**2) / 3.0 + eps))

        rgb_max = np.maximum.reduce([R, G, B])
        rgb_min = np.minimum.reduce([R, G, B])
        indices["SI"]     = _to_float32(_safe_ratio(rgb_max - rgb_min, rgb_max, eps))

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

        # Build uint8 RGB for OpenCV conversions
        rgb_uint8 = np.stack([
            (R * 255).clip(0, 255).astype(np.uint8),
            (G * 255).clip(0, 255).astype(np.uint8),
            (B * 255).clip(0, 255).astype(np.uint8),
        ], axis=-1)  # (H, W, 3) RGB

        # OpenCV uses BGR
        bgr = cv2.cvtColor(rgb_uint8, cv2.COLOR_RGB2BGR)

        # HSV
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)

        # CIE Lab
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2Lab).astype(np.float32)

        # YCrCb
        ycrcb = cv2.cvtColor(bgr, cv2.COLOR_BGR2YCrCb).astype(np.float32)

        channels: Dict[str, np.ndarray] = {
            "HSV_H":  _norm01(hsv[:, :, 0]),
            "HSV_S":  _norm01(hsv[:, :, 1]),
            "HSV_V":  _norm01(hsv[:, :, 2]),
            "Lab_L":  _norm01(lab[:, :, 0]),
            "Lab_a":  _norm01(lab[:, :, 1]),
            "Lab_b":  _norm01(lab[:, :, 2]),
            "YCbCr_Y":  _norm01(ycrcb[:, :, 0]),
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
        Gabor filter bank: n_orientations × len(wavelengths) responses.

        Each response is the absolute value (magnitude) of the complex
        Gabor filter output, normalised to [0, 1].

        Parameters
        ----------
        gray : (H, W) float32 in [0, 1] or [0, 255]
        n_orientations : evenly spaced angles from 0 to 180 deg
        wavelengths : kernel spatial frequencies in pixels

        Returns
        -------
        arr : (H, W, n_orientations * len(wavelengths)) float32
        names : list of feature name strings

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

    # ------------------------------------------------------------------
    # 4. Laplacian of Gaussian pyramid
    # ------------------------------------------------------------------

    def compute_log_pyramid(
        self,
        gray: np.ndarray,
        sigmas: Tuple[float, ...] = (1.0, 2.0, 4.0, 8.0, 16.0),
    ) -> Tuple[np.ndarray, List[str]]:
        """
        Multi-scale normalised Laplacian of Gaussian (LoG) blob detector.

        Each scale captures blobs at σ√2 pixels in diameter.
        Output is σ²·∇²G * I (scale-normalised), clamped to [-1, 1].

        Parameters
        ----------
        gray : (H, W) float32
        sigmas : scale parameters in pixels

        Returns
        -------
        arr : (H, W, len(sigmas)) float32
        names : list of names

        Reference: Lindeberg (1998) Int. J. Computer Vision
        """
        gray_f32 = _to_float32(gray)
        if gray_f32.max() > 1.0:
            gray_f32 = gray_f32 / 255.0

        responses: List[np.ndarray] = []
        names: List[str] = []
        for s in sigmas:
            blurred = ndi.gaussian_filter(gray_f32, sigma=s)
            log_resp = ndi.laplace(blurred) * (s ** 2)  # scale-normalised
            responses.append(np.clip(log_resp, -1.0, 1.0).astype(np.float32))
            names.append(f"LoG_s{int(s)}")

        arr = np.stack(responses, axis=-1).astype(np.float32)
        return arr, names

    # ------------------------------------------------------------------
    # 5. Morphological features
    # ------------------------------------------------------------------

    def compute_morphological(
        self,
        gray: np.ndarray,
        radii: Tuple[int, ...] = (5, 11),
    ) -> Tuple[np.ndarray, List[str]]:
        """
        Bright and dark top-hat transforms at each disk radius.

        White top-hat: original − erosion(dilation) → highlights bright features
        Black top-hat: closing − original → highlights dark features

        Parameters
        ----------
        gray : (H, W) float32
        radii : tuple of disk kernel radii in pixels

        Returns
        -------
        arr : (H, W, 2*len(radii)) float32
        names : list of names

        Reference: Serra (1982) Image Analysis and Mathematical Morphology
        """
        gray_u8 = (np.clip(_to_float32(gray), 0, 1) * 255).astype(np.uint8)
        if gray_u8.max() == 0:
            gray_u8 = (_to_float32(gray) * 255).clip(0, 255).astype(np.uint8)

        responses: List[np.ndarray] = []
        names: List[str] = []
        for r in radii:
            kernel = _disk_kernel(r)
            # White top-hat: bright structures smaller than kernel
            wth = cv2.morphologyEx(gray_u8, cv2.MORPH_TOPHAT, kernel)
            # Black top-hat: dark structures smaller than kernel
            bth = cv2.morphologyEx(gray_u8, cv2.MORPH_BLACKHAT, kernel)
            responses.append((wth.astype(np.float32) / 255.0))
            responses.append((bth.astype(np.float32) / 255.0))
            names.append(f"WTH_r{r}")
            names.append(f"BTH_r{r}")

        arr = np.stack(responses, axis=-1).astype(np.float32)
        return arr, names

    # ------------------------------------------------------------------
    # 6. PCA
    # ------------------------------------------------------------------

    def fit_pca(self, feature_stack: np.ndarray, n_components: int = 10) -> None:
        """
        Fit PCA on a (H, W, C) float32 feature stack.

        Pixels with any NaN are excluded from fitting.
        The fitted PCA is stored in self._pca for subsequent transforms.
        """
        H, W, C = feature_stack.shape
        X = feature_stack.reshape(-1, C).astype(np.float32)
        valid = ~np.any(np.isnan(X) | np.isinf(X), axis=1)
        X_clean = X[valid]
        n_components = min(n_components, C - 1, X_clean.shape[0] - 1)
        self._pca = PCA(n_components=max(1, n_components), whiten=False)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._pca.fit(X_clean)

    def compute_pca(self, feature_stack: np.ndarray) -> np.ndarray:
        """
        Project (H, W, C) stack through fitted PCA.

        Returns (H, W, n_components) float32. If PCA not fitted, raises.
        """
        if self._pca is None:
            raise RuntimeError("Call fit_pca() before compute_pca().")
        H, W, C = feature_stack.shape
        X = feature_stack.reshape(-1, C).astype(np.float32)
        # Replace NaN/Inf with 0 before transform
        X = np.nan_to_num(X, nan=0.0, posinf=0.0, neginf=0.0)
        projected = self._pca.transform(X).astype(np.float32)
        return projected.reshape(H, W, -1)

    # ------------------------------------------------------------------
    # 7. Gradient magnitude pyramid
    # ------------------------------------------------------------------

    def compute_gradient_pyramid(
        self,
        gray: np.ndarray,
        scales: Tuple[int, ...] = (1, 2, 4),
    ) -> Tuple[np.ndarray, List[str]]:
        """
        Multi-scale Sobel gradient magnitude.

        Used as a mutual-information proxy: high gradient = high local information.
        Computed at each scale by Gaussian pre-smoothing before Sobel.

        Parameters
        ----------
        gray : (H, W) float32
        scales : pre-smoothing sigma values (pixels)

        Returns
        -------
        arr : (H, W, len(scales)) float32 in [0, 1]
        names : list of names
        """
        gray_f32 = _to_float32(gray)
        if gray_f32.max() > 1.0:
            gray_f32 = gray_f32 / 255.0

        responses: List[np.ndarray] = []
        names: List[str] = []
        for s in scales:
            if s > 1:
                g = ndi.gaussian_filter(gray_f32, sigma=float(s))
            else:
                g = gray_f32
            gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
            gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
            mag = np.sqrt(gx**2 + gy**2)
            responses.append(_norm01(mag))
            names.append(f"GradMag_s{s}")

        arr = np.stack(responses, axis=-1).astype(np.float32)
        return arr, names


# ---------------------------------------------------------------------------
# Convenience: extract per-crown feature vectors from crown list
# ---------------------------------------------------------------------------

def extract_crown_features(
    bank: SpectralBank,
    feature_img: np.ndarray,
    feature_names: List[str],
    crowns: List[dict],
    gsd_m: float = 0.3,
    summary_stats: Tuple[str, ...] = ("mean", "std", "p25", "p75"),
) -> Tuple[np.ndarray, List[str]]:
    """
    Aggregate per-crown feature statistics from a feature image.

    For each crown, extract the bounding-box patch defined by its
    centroid + crown radius, then compute summary statistics over pixels.

    Parameters
    ----------
    bank : SpectralBank (unused currently; kept for API consistency)
    feature_img : (H, W, N) float32 feature stack
    feature_names : list of N channel names
    crowns : list of crown dicts with keys:
        centroid_r, centroid_c, area_m2  (and optionally global_row, global_col)
    gsd_m : ground sampling distance in metres per pixel
    summary_stats : which statistics to compute per crown per feature

    Returns
    -------
    X : (n_crowns, n_features * n_stats) float32
    col_names : list of column name strings
    """
    H, W, N = feature_img.shape
    stat_fns = {
        "mean": np.mean,
        "std":  np.std,
        "p25":  lambda a: np.percentile(a, 25),
        "p50":  np.median,
        "p75":  lambda a: np.percentile(a, 75),
        "min":  np.min,
        "max":  np.max,
    }
    selected = {s: stat_fns[s] for s in summary_stats if s in stat_fns}

    col_names = [f"{fn}_{nm}" for fn in selected for nm in feature_names]
    X = np.zeros((len(crowns), len(col_names)), dtype=np.float32)

    for i, crown in enumerate(crowns):
        r = int(crown.get("global_row", crown.get("centroid_r", H // 2)))
        c = int(crown.get("global_col", crown.get("centroid_c", W // 2)))
        area_m2 = float(crown.get("area_m2", 25.0))
        radius_px = max(1, int(np.sqrt(area_m2 / np.pi) / gsd_m))

        r0, r1 = max(0, r - radius_px), min(H, r + radius_px + 1)
        c0, c1 = max(0, c - radius_px), min(W, c + radius_px + 1)
        patch = feature_img[r0:r1, c0:c1, :]  # (ph, pw, N)

        if patch.size == 0:
            continue

        pixels = patch.reshape(-1, N)
        col_idx = 0
        for fn_name, fn in selected.items():
            vals = fn(pixels, axis=0)  # (N,)
            X[i, col_idx:col_idx + N] = vals
            col_idx += N

    return X, col_names


# ---------------------------------------------------------------------------
# Quick self-test
# ---------------------------------------------------------------------------

def _selftest():
    """Verify SpectralBank produces expected output shapes from a synthetic image."""
    H, W = 128, 128
    rng = np.random.default_rng(0)
    img = rng.uniform(0, 255, (H, W, 3)).astype(np.float32)
    bank = SpectralBank(["red", "green", "blue"])
    features, names = bank.compute_all(img, fit_pca=True)

    assert features.shape == (H, W, len(names)), \
        f"Shape mismatch: {features.shape} vs expected ({H},{W},{len(names)})"
    assert not np.any(np.isnan(features)), "NaN values in feature output"
    assert not np.any(np.isinf(features)), "Inf values in feature output"

    # Check groups present
    assert any("ExG" in n for n in names), "Vegetation indices missing"
    assert any("Gabor" in n for n in names), "Gabor features missing"
    assert any("LoG" in n for n in names), "LoG features missing"
    assert any("WTH" in n for n in names), "Morphological features missing"
    assert any("PCA" in n for n in names), "PCA features missing"
    assert any("GradMag" in n for n in names), "Gradient features missing"

    print(f"SpectralBank self-test PASSED: {features.shape[-1]} features from 3-band RGB")
    print(f"Feature groups: {len(names)} channels")
    for prefix in ["ExG","GLI","VARI","HSV_","Lab_","Gabor","LoG","WTH","BTH","PCA_","GradMag"]:
        count = sum(1 for n in names if prefix in n)
        print(f"  {prefix:12s}: {count}")
    return features, names


if __name__ == "__main__":
    _selftest()
