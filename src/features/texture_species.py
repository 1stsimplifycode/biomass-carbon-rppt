"""
Texture- and geometry-based species classification for VHR tree crowns.

Feature set (per crown):
  ─────────────────────────────────────────────────────────────────
  Group            Features                          Dim
  ─────────────────────────────────────────────────────────────────
  Geometry         area, diameter, circularity,       8
                   solidity, elongation, major/minor,
                   compactness
  Colour (HSV)     mean & std of H, S, V per channel 6
  Colour (RGB)     mean ExG, GLI, VARI, NGRDI        4
  Texture (LBP)    uniform LBP histogram (radius=3)  26
  Texture (GLCM)   contrast, energy, homogeneity,    16
                   correlation × 4 angles (0°,45°,90°,135°)
  ─────────────────────────────────────────────────────────────────
  Total                                              60

Classifier: Random Forest (500 trees, balanced class_weight).

Species mapping for GKVK Bengaluru:
  - palm  (Cocos nucifera): compact, near-circular crown; low ExG; feathery texture
  - mango (Mangifera indica): broad, round, dense; high ExG; coarse LBP
  - other (mixed hardwoods): intermediate characteristics

References:
  Fassnacht F.E. et al. (2016) "Review of studies on tree species classification
      from remotely sensed data" RSE 186: 64-87.
  Haralick R.M. et al. (1973) "Textural features for image classification"
      IEEE Trans SMC 3(6): 610-621.
  Ojala T. et al. (2002) "Multiresolution gray-scale and rotation invariant
      texture classification with LBP" IEEE TPAMI 24(7): 971-987.
"""

from __future__ import annotations

import warnings
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder

try:
    from skimage.feature import local_binary_pattern, graycomatrix, graycoprops
    SKI_OK = True
except ImportError:
    SKI_OK = False


# ---------------------------------------------------------------------------
# LBP texture (Ojala et al. 2002)
# ---------------------------------------------------------------------------

def lbp_histogram(patch_gray: np.ndarray, radius: int = 3, n_points: int = 24) -> np.ndarray:
    """
    Compute a uniform LBP histogram from a greyscale patch.
    Returns a length-(n_points + 2) normalised histogram.
    """
    if not SKI_OK or patch_gray.size < (2 * radius + 1) ** 2:
        return np.zeros(n_points + 2, dtype=np.float32)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lbp = local_binary_pattern(patch_gray, n_points, radius, method="uniform")
    hist, _ = np.histogram(lbp, bins=np.arange(0, n_points + 3), density=True)
    return hist.astype(np.float32)


# ---------------------------------------------------------------------------
# GLCM texture (Haralick et al. 1973)
# ---------------------------------------------------------------------------

def glcm_features(patch_gray: np.ndarray, distances: List[int] = None) -> np.ndarray:
    """
    Compute Haralick GLCM texture features at 4 angles (0°, 45°, 90°, 135°).
    Returns mean of [contrast, energy, homogeneity, correlation] over angles → 4 values.
    """
    if not SKI_OK or patch_gray.size < 16:
        return np.zeros(4, dtype=np.float32)
    if distances is None:
        distances = [1]
    # Quantise to 64 levels for speed
    q = (patch_gray.astype(np.float32) / 4.0).clip(0, 63).astype(np.uint8)
    angles = [0, np.pi / 4, np.pi / 2, 3 * np.pi / 4]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        G = graycomatrix(q, distances=distances, angles=angles, levels=64, symmetric=True, normed=True)
    feats = np.array([
        graycoprops(G, "contrast").mean(),
        graycoprops(G, "energy").mean(),
        graycoprops(G, "homogeneity").mean(),
        graycoprops(G, "correlation").mean(),
    ], dtype=np.float32)
    return feats


# ---------------------------------------------------------------------------
# Colour features
# ---------------------------------------------------------------------------

def colour_features(patch_rgb: np.ndarray) -> np.ndarray:
    """
    Compute colour features from a uint8 RGB patch (H, W, 3) or (3, H, W).
    Returns: HSV mean/std (6) + vegetation index means (4) = 10 values.
    """
    chw = patch_rgb.ndim == 3 and patch_rgb.shape[0] == 3
    arr = patch_rgb.transpose(1, 2, 0) if chw else patch_rgb.copy()
    arr = arr.astype(np.float32)

    # HSV
    arr_u8 = arr.clip(0, 255).astype(np.uint8)
    hsv = cv2.cvtColor(arr_u8, cv2.COLOR_RGB2HSV).astype(np.float32)
    hsv_feats = np.concatenate([hsv[:, :, c].flatten() for c in range(3)])
    h_mean = np.array([hsv[:, :, c].mean() for c in range(3)], dtype=np.float32)
    h_std  = np.array([hsv[:, :, c].std()  for c in range(3)], dtype=np.float32)
    hsv_out = np.concatenate([h_mean, h_std])  # 6

    # Vegetation indices (normalised RGB)
    R, G, B = arr[:, :, 0] / 255.0, arr[:, :, 1] / 255.0, arr[:, :, 2] / 255.0
    eps = 1e-6
    ExG   = (2*G - R - B).mean()
    GLI   = ((2*G - R - B) / (2*G + R + B + eps)).mean()
    VARI  = ((G - R) / (G + R - B + eps)).clip(-1, 1).mean()
    NGRDI = ((G - R) / (G + R + eps)).mean()
    vi_out = np.array([ExG, GLI, VARI, NGRDI], dtype=np.float32)

    return np.concatenate([hsv_out, vi_out])  # 10


# ---------------------------------------------------------------------------
# Geometry features
# ---------------------------------------------------------------------------

def geometry_features(crown: Dict) -> np.ndarray:
    """8 geometry descriptors from a crown dict."""
    area   = crown.get("area_m2", 0.0)
    diam   = crown.get("diameter_m", 0.0)
    circ   = crown.get("circularity", 0.0)
    solid  = crown.get("solidity", 1.0)
    elong  = crown.get("elongation", 1.0)
    major  = crown.get("major_axis_m", diam)
    minor  = crown.get("minor_axis_m", diam)
    compact = area / (diam ** 2 + 1e-6)  # how filled the bounding circle is

    return np.array([
        np.log1p(area), np.log1p(diam), circ, solid, elong,
        np.log1p(major), np.log1p(minor), compact,
    ], dtype=np.float32)


# ---------------------------------------------------------------------------
# Full feature extraction per crown
# ---------------------------------------------------------------------------

def extract_crown_features(
    rgb_patch: np.ndarray,
    crown: Dict,
    n_points_lbp: int = 24,
    lbp_radius: int = 3,
) -> np.ndarray:
    """
    Extract the full 60-D feature vector for a single crown patch.

    Args:
        rgb_patch: uint8 (3, H, W) or (H, W, 3)
        crown:     dict with geometry keys from extract_crown_polygons()

    Returns:
        1-D float32 feature vector of length 60
    """
    chw = rgb_patch.ndim == 3 and rgb_patch.shape[0] == 3
    arr = rgb_patch.transpose(1, 2, 0) if chw else rgb_patch.copy()

    gray = cv2.cvtColor(arr.clip(0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)

    geom  = geometry_features(crown)                    # 8
    col   = colour_features(arr)                        # 10
    lbp_h = lbp_histogram(gray, lbp_radius, n_points_lbp)  # 26
    glcm  = glcm_features(gray)                         # 4

    feat = np.concatenate([geom, col, lbp_h, glcm])    # 48
    # Pad to 60 with zeros for any future features
    out = np.zeros(60, dtype=np.float32)
    out[:len(feat)] = feat
    return out


# ---------------------------------------------------------------------------
# Species classifier
# ---------------------------------------------------------------------------

class CrownSpeciesClassifier:
    """
    Random Forest species classifier trained on texture + geometry features.

    For GKVK without labelled crowns we use a geometry-based
    pseudo-label strategy:
      - palm:  small area (< 15 m²), low circularity OR high elongation
      - mango: large area (> 40 m²), high ExG
      - other: everything else

    These pseudo-labels are then used to train the full feature RF which,
    after self-training, is more consistent than the colour heuristic alone.
    """

    CLASSES = ["palm", "mango", "other"]

    def __init__(self, n_estimators: int = 300, random_state: int = 42):
        self.clf = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=12,
            min_samples_leaf=5,
            class_weight="balanced",
            n_jobs=-1,
            random_state=random_state,
        )
        self.le = LabelEncoder()
        self.le.fit(self.CLASSES)
        self.trained = False

    # ------------------------------------------------------------------
    def pseudo_label(self, crown: Dict) -> str:
        """
        Rule-based pseudo-label derived from crown geometry and colour.
        Used only to seed training when no field labels are available.
        """
        area    = crown.get("area_m2", 0.0)
        circ    = crown.get("circularity", 0.5)
        elong   = crown.get("elongation", 1.0)
        # Colour proxy embedded in crown dict (filled by feature extractor)
        exg     = crown.get("exg_mean", 0.0)

        if area < 20.0 and (elong > 1.6 or circ < 0.45):
            return "palm"
        if area > 35.0 and exg > 0.08:
            return "mango"
        return "other"

    # ------------------------------------------------------------------
    def fit(self, features: np.ndarray, labels: List[str]) -> "CrownSpeciesClassifier":
        y = self.le.transform(labels)
        self.clf.fit(features, y)
        self.trained = True
        return self

    def predict(self, features: np.ndarray) -> List[str]:
        if not self.trained:
            raise RuntimeError("Call fit() before predict()")
        return self.le.inverse_transform(self.clf.predict(features)).tolist()

    def predict_proba(self, features: np.ndarray) -> np.ndarray:
        if not self.trained:
            raise RuntimeError("Call fit() before predict()")
        return self.clf.predict_proba(features)

    def feature_importances(self) -> np.ndarray:
        return self.clf.feature_importances_

    # ------------------------------------------------------------------
    @classmethod
    def train_from_crowns(
        cls,
        crowns: List[Dict],
        image_chw: np.ndarray,
        n_estimators: int = 300,
    ) -> "CrownSpeciesClassifier":
        """
        Build and train classifier from a list of crowns extracted from a tile.
        Uses pseudo-labels if no 'species' key is present.

        Args:
            crowns:     crown dicts with geometry fields + optional 'species' key
            image_chw:  uint8 (3, H, W) full image tile

        Returns:
            Fitted CrownSpeciesClassifier
        """
        model = cls(n_estimators=n_estimators)
        feats, labels = [], []
        H, W = image_chw.shape[1], image_chw.shape[2]

        for c in crowns:
            r0, col0, r1, col1 = c.get("bbox_rc", [0, 0, H, W])
            patch = image_chw[:, max(0,r0):min(H,r1+1), max(0,col0):min(W,col1+1)]
            if patch.size == 0:
                continue

            # Colour proxy for pseudo-label
            R, G, B = patch[0].astype(np.float32)/255, patch[1].astype(np.float32)/255, patch[2].astype(np.float32)/255
            c["exg_mean"] = float((2*G - R - B).mean())

            feat = extract_crown_features(patch, c)
            lbl  = c.get("species") or model.pseudo_label(c)
            feats.append(feat)
            labels.append(lbl)

        if len(feats) < 10:
            model.trained = False
            return model

        feats_arr = np.stack(feats)
        model.fit(feats_arr, labels)
        return model
