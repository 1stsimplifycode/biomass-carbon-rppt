"""
Extract comprehensive multi-modal features for all 10,483 GKVK crowns.

For each crown bounding box:
  - Sample imagery patch → compute 86 SpectralBank features (per-patch mean)
  - Sample SRTM topographic features at crown centroid (8 features)
  - Retain existing geometry features (8 features)

Total: 8 geom + 86 spectral (means) + 8 topo = ~102 features per crown.

Saves to: outputs/gkvk/reports/multimodal_features.npz
  keys: X (N, F), feature_names (F,), y_agb (N,), y_species (N,)
"""

import json
import sys
import logging
import time
from pathlib import Path

import numpy as np
import rasterio

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

from src.features.spectral_bank import SpectralBank


def extract_crown_patch_features(
    img_hwc: np.ndarray,
    bbox_rc: list,
    img_h: int,
    img_w: int,
    min_px: int = 4,
) -> dict:
    """
    Extract per-patch mean SpectralBank features from image patch.
    Returns dict of {feature_name: float}.
    """
    r0, c0, r1, c1 = bbox_rc
    r0 = max(0, r0); c0 = max(0, c0)
    r1 = min(img_h, r1); c1 = min(img_w, c1)

    if (r1 - r0) < min_px or (c1 - c0) < min_px:
        return {}

    patch = img_hwc[r0:r1, c0:c1]  # (H, W, 3) uint8

    # Use SpectralBank on the patch
    sb = SpectralBank([])
    R = patch[:, :, 0].astype(np.float32) / 255.0
    G = patch[:, :, 1].astype(np.float32) / 255.0
    B = patch[:, :, 2].astype(np.float32) / 255.0

    vi_dict = sb.compute_vegetation_indices(R, G, B)
    cs_dict = sb.compute_color_spaces(patch)

    feat = {}
    # RGB stats
    for ch, name in zip([R, G, B], ["R", "G", "B"]):
        feat[f"rgb_{name}_mean"] = float(ch.mean())
        feat[f"rgb_{name}_std"] = float(ch.std())

    # Vegetation indices (mean per crown)
    for vname, varr in vi_dict.items():
        feat[f"vi_{vname}_mean"] = float(varr.mean())

    # Colour spaces (mean per channel per crown)
    for csname, csarr in cs_dict.items():
        if csarr.ndim == 2:
            feat[f"cs_{csname}_mean"] = float(csarr.mean())
        else:
            for ch_i in range(csarr.shape[2]):
                feat[f"cs_{csname}_{ch_i}_mean"] = float(csarr[:, :, ch_i].mean())

    # Gabor bank (mean response per filter)
    if min(patch.shape[0], patch.shape[1]) >= 8:
        gray = (0.299 * R + 0.587 * G + 0.114 * B)
        gabor_arr, gabor_names = sb.compute_gabor_bank(gray, n_orientations=4, wavelengths=(3, 8, 21))
        for gi, gname in enumerate(gabor_names):
            feat[f"gabor_{gname}_mean"] = float(gabor_arr[:, :, gi].mean())

    return feat


def main():
    t_start = time.time()

    # Load crowns
    crowns_path = ROOT / "outputs/gkvk/reports/gkvk_crowns_isprs.json"
    with open(crowns_path) as f:
        crowns = json.load(f)
    n = len(crowns)
    logger.info(f"Loaded {n:,} crowns")

    # Load imagery
    img_path = ROOT / "outputs/gkvk/imagery/gkvk_demo_esri_z19.tif"
    with rasterio.open(img_path) as src:
        img_chw = src.read()  # (3, H, W)
        img_h, img_w = src.height, src.width
    img_hwc = np.transpose(img_chw, (1, 2, 0))  # (H, W, 3)
    logger.info(f"Imagery: {img_hwc.shape}")

    # Load topographic features
    topo_dir = ROOT / "outputs/gkvk/masks"
    topo_names = ["elevation_m", "slope_deg", "aspect_deg", "profile_curvature",
                  "plan_curvature", "roughness_m", "twi", "hillshade"]
    topo_arrs = {}
    for tname in topo_names:
        fp = topo_dir / f"topo_{tname}.npy"
        if fp.exists():
            topo_arrs[tname] = np.load(fp)

    logger.info(f"Topographic features loaded: {list(topo_arrs.keys())}")

    # Extract features for each crown
    all_feats = []
    feature_names_template = None

    geom_names = ["area_m2", "diameter_m", "perimeter_m", "circularity",
                  "solidity", "elongation", "major_axis_m", "minor_axis_m"]

    logger.info("Extracting features per crown...")
    log_every = 1000
    for i, crown in enumerate(crowns):
        if i % log_every == 0:
            elapsed = time.time() - t_start
            logger.info(f"  {i:,}/{n:,} crowns  ({elapsed:.0f}s)")

        feat = {}

        # Geometry
        for gname in geom_names:
            feat[f"geom_{gname}"] = float(crown.get(gname, 0.0))

        # Topographic (sampled at global centroid)
        gr = int(crown.get("global_row", crown.get("centroid_r", 0)))
        gc = int(crown.get("global_col", crown.get("centroid_c", 0)))
        for tname, arr in topo_arrs.items():
            H, W = arr.shape
            feat[f"topo_{tname}"] = float(arr[max(0, min(gr, H-1)), max(0, min(gc, W-1))])

        # Spectral/VI from imagery patch
        bbox = crown.get("bbox_rc", [0, 0, 10, 10])
        # Map tile bbox to global coords
        tile_r0 = int(crown.get("global_row", crown.get("centroid_r", 0))) - int(crown.get("centroid_r", 0))
        tile_c0 = int(crown.get("global_col", crown.get("centroid_c", 0))) - int(crown.get("centroid_c", 0))
        global_bbox = [
            max(0, bbox[0] + tile_r0),
            max(0, bbox[1] + tile_c0),
            min(img_h, bbox[2] + tile_r0),
            min(img_w, bbox[3] + tile_c0),
        ]
        patch_feats = extract_crown_patch_features(img_hwc, global_bbox, img_h, img_w)

        # If patch extraction failed, use crown-level exg_mean as fallback
        if not patch_feats:
            patch_feats = {"vi_ExG_mean": float(crown.get("exg_mean", 0.0))}

        feat.update(patch_feats)

        all_feats.append(feat)

        if i == 0:
            feature_names_template = list(feat.keys())

    # Build consistent feature matrix
    logger.info("Building feature matrix...")
    all_keys = list(all_feats[0].keys()) if all_feats else []
    # Collect all unique keys
    key_set = set()
    for f in all_feats:
        key_set.update(f.keys())
    all_keys = sorted(key_set)
    logger.info(f"Total features: {len(all_keys)}")

    X = np.zeros((n, len(all_keys)), dtype=np.float32)
    for i, feat_dict in enumerate(all_feats):
        for j, key in enumerate(all_keys):
            X[i, j] = float(feat_dict.get(key, 0.0))

    # Handle NaN/inf
    X = np.nan_to_num(X, nan=0.0, posinf=1e6, neginf=-1e6)

    # Targets
    y_agb = np.array([float(c.get("agb_kg", 0)) for c in crowns], dtype=np.float32)
    sp_map = {"other": 0, "mango": 1, "palm": 2}
    y_species = np.array([sp_map.get(c.get("species", "other"), 0) for c in crowns], dtype=np.int32)

    # Save
    out_path = ROOT / "outputs/gkvk/reports/multimodal_features.npz"
    np.savez_compressed(
        out_path,
        X=X,
        feature_names=np.array(all_keys),
        y_agb=y_agb,
        y_species=y_species,
    )
    logger.info(f"Saved: {out_path}  shape={X.shape}  ({out_path.stat().st_size/1e6:.1f} MB)")
    logger.info(f"Total time: {time.time()-t_start:.1f}s")

    # Summary stats
    logger.info(f"Feature matrix: {X.shape}")
    logger.info(f"AGB range: [{y_agb.min():.0f}, {y_agb.max():.0f}] kg, mean={y_agb.mean():.0f}")
    logger.info(f"Species: other={int((y_species==0).sum())}, mango={int((y_species==1).sum())}, palm={int((y_species==2).sum())}")

    # Print modality breakdown
    modalities = {}
    for k in all_keys:
        mod = k.split("_")[0]
        modalities[mod] = modalities.get(mod, 0) + 1
    logger.info("Feature breakdown by modality prefix:")
    for mod, cnt in sorted(modalities.items(), key=lambda x: -x[1]):
        logger.info(f"  {mod:<12}: {cnt} features")

    return out_path


if __name__ == "__main__":
    main()
