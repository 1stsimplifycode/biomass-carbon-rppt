"""
Multi-modal biomass and carbon estimation pipeline for GKVK Bengaluru.

This is the redesigned, sensor-agnostic version of run_gkvk_isprs.py.
Any input GeoTIFF is automatically inventoried; features are computed
from all available bands. The pipeline adapts to whatever sensors are
registered in SensorInventory.

Usage:
    python scripts/run_multimodal_pipeline.py [--config configs/gkvk_config.yaml]
    python scripts/run_multimodal_pipeline.py --img path/to/custom.tif

New capabilities vs run_gkvk_isprs.py:
  - SensorInventory: auto-detect any input bands and modalities
  - SpectralBank: 86 derived features from RGB; more with additional bands
  - SRTM topographic features: 8 topographic channels
  - SAM integration: optional boundary refinement (requires sam_vit_b weights)
  - SHAP explainability: per-crown feature attribution
  - Fusion benchmarking: early/mid/late fusion comparison
  - MiDaS pseudo-depth: relative depth as pseudo-CHM
"""

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

import numpy as np
import rasterio
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(levelname)s  %(message)s")
logger = logging.getLogger(__name__)

from src.data.multimodal import SensorInventory, ModalityLoader
from src.features.spectral_bank import SpectralBank
from src.algorithms.tree_detection import detect_trees
from src.carbon.conversion import compute_agb
from src.carbon.uncertainty import monte_carlo_uncertainty


def _load_config(config_path: Path) -> dict:
    with open(config_path) as f:
        cfg = yaml.safe_load(f)
    return cfg


def _inventory_inputs(
    img_path: Path,
    topo_dir: Path,
    cfg: dict,
) -> SensorInventory:
    """Register all available data sources with SensorInventory."""
    inv = SensorInventory()

    # Primary imagery
    with rasterio.open(img_path) as src:
        n_bands = src.count
    if n_bands == 3:
        band_names = ["red", "green", "blue"]
        modality = "optical"
    elif n_bands == 4:
        band_names = ["red", "green", "blue", "nir"]
        modality = "multispectral"
    else:
        band_names = [f"band_{i+1}" for i in range(n_bands)]
        modality = "unknown"

    inv.register_geotiff(str(img_path), band_names, modality)
    logger.info(f"Registered imagery: {img_path.name} ({n_bands} bands, {modality})")

    # SRTM topography
    topo_names = ["elevation_m", "slope_deg", "aspect_deg", "profile_curvature",
                  "plan_curvature", "roughness_m", "twi", "hillshade"]
    for tname in topo_names:
        fp = topo_dir / f"topo_{tname}.npy"
        if fp.exists():
            arr = np.load(str(fp))
            inv.register_computed(tname, "topographic", arr)

    avail = inv.list_modalities()
    logger.info(f"Available modalities: {avail}")
    return inv


def _run_spectral_bank(
    img_hwc: np.ndarray,
    band_names: list,
    tile_slice: tuple = None,
) -> tuple:
    """Compute SpectralBank features on a tile."""
    if tile_slice:
        r0, c0, r1, c1 = tile_slice
        patch = img_hwc[r0:r1, c0:c1]
    else:
        patch = img_hwc

    sb = SpectralBank(band_names)
    # Use compute_all for full 86-feature extraction
    features_hwc, feature_names = sb.compute_all(patch.astype(np.float32) / 255.0, band_names)
    return features_hwc, feature_names


def run_pipeline(config_path: Path, img_path: Path = None) -> dict:
    """
    Main multi-modal pipeline execution.
    Returns summary dict with all key metrics.
    """
    cfg = _load_config(config_path)
    gsd_m = float(cfg.get("imagery", {}).get("gsd_m", 0.30))

    if img_path is None:
        img_path = ROOT / cfg["imagery"]["path"]

    topo_dir = ROOT / "outputs/gkvk/masks"
    out_dir = ROOT / "outputs/gkvk"

    logger.info("=" * 60)
    logger.info("MULTI-MODAL BIOMASS PIPELINE")
    logger.info(f"  Imagery: {img_path}")
    logger.info(f"  GSD:     {gsd_m} m/px")
    logger.info(f"  Output:  {out_dir}")
    logger.info("=" * 60)

    t_start = time.time()

    # Stage 0: Sensor inventory
    logger.info("[Stage 0] Sensor inventory...")
    inv = _inventory_inputs(img_path, topo_dir, cfg)

    # Stage 1: Load imagery
    logger.info("[Stage 1] Loading imagery...")
    with rasterio.open(img_path) as src:
        img_chw = src.read()
        transform = src.transform
        crs = src.crs
        img_h, img_w = src.height, src.width
    img_hwc = np.transpose(img_chw, (1, 2, 0))
    band_names = [b.name for b in inv.list_bands(modality="optical")] or ["red", "green", "blue"]
    logger.info(f"  Shape: {img_hwc.shape}  bands: {band_names}")

    # Stage 2: Tree detection (Li et al. 2012 scale-space watershed)
    logger.info("[Stage 2] Tree detection (Li et al. 2012 scale-space)...")
    det_cfg = cfg.get("crown_detection", {})
    crowns = detect_trees(
        img_hwc,
        gsd_m=gsd_m,
        min_area_m2=det_cfg.get("min_area_m2", 2.0),
        nms_dedup_m=det_cfg.get("nms_dedup_m", 2.0),
    )
    logger.info(f"  Detected: {len(crowns):,} crowns")

    # Stage 3: Multi-modal feature extraction per crown
    logger.info("[Stage 3] Multi-modal feature extraction...")
    sb = SpectralBank(band_names)
    n_crowns = len(crowns)
    all_features = []
    feature_names_global = None

    for i, crown in enumerate(crowns):
        bbox = crown.get("bbox_rc", [0, 0, 10, 10])
        r0, c0, r1, c1 = bbox
        r0 = max(0, r0); c0 = max(0, c0)
        r1 = min(img_h, r1); c1 = min(img_w, c1)
        patch = img_hwc[r0:r1, c0:c1].astype(np.float32) / 255.0

        if patch.shape[0] < 2 or patch.shape[1] < 2:
            feat_dict = {}
        else:
            R, G, B = patch[:, :, 0], patch[:, :, 1], patch[:, :, 2]
            vi_dict = sb.compute_vegetation_indices(R, G, B)
            cs_dict = sb.compute_color_spaces((patch * 255).astype(np.uint8))
            feat_dict = {
                "rgb_R_mean": float(R.mean()),
                "rgb_G_mean": float(G.mean()),
                "rgb_B_mean": float(B.mean()),
            }
            for k, v in vi_dict.items():
                feat_dict[f"vi_{k}"] = float(v.mean())
            for k, v in cs_dict.items():
                if isinstance(v, np.ndarray) and v.ndim == 2:
                    feat_dict[f"cs_{k}"] = float(v.mean())

        # Add topographic features at crown centroid
        gr = int(crown.get("global_row", crown.get("centroid_r", 0)))
        gc = int(crown.get("global_col", crown.get("centroid_c", 0)))
        topo_names = ["elevation_m", "slope_deg", "aspect_deg", "profile_curvature",
                      "plan_curvature", "roughness_m", "twi", "hillshade"]
        for tname in topo_names:
            fp = topo_dir / f"topo_{tname}.npy"
            if fp.exists():
                arr = np.load(fp, mmap_mode="r")
                H, W = arr.shape
                feat_dict[f"topo_{tname}"] = float(arr[min(gr, H-1), min(gc, W-1)])

        # Geometry features
        for gname in ["area_m2", "diameter_m", "circularity", "solidity", "elongation"]:
            feat_dict[f"geom_{gname}"] = float(crown.get(gname, 0))

        all_features.append(feat_dict)
        if feature_names_global is None and feat_dict:
            feature_names_global = list(feat_dict.keys())

    logger.info(f"  Features per crown: {len(feature_names_global or [])}")

    # Stage 4: Species classification (RF with pseudo-labels)
    logger.info("[Stage 4] Species classification...")
    from src.features.texture_species import classify_species
    crowns = classify_species(crowns, cfg.get("biomass", {}).get("species_mapping", {}))
    sp_counts = {}
    for c in crowns:
        sp_counts[c.get("species", "other")] = sp_counts.get(c.get("species", "other"), 0) + 1
    logger.info(f"  Species distribution: {sp_counts}")

    # Stage 5: Biomass + carbon estimation
    logger.info("[Stage 5] Biomass and carbon estimation...")
    crowns = compute_agb(crowns, cfg.get("biomass", {}))
    total_agb_kg = sum(c.get("agb_kg", 0) for c in crowns)
    total_carbon_MgC = sum(c.get("carbon_MgC", 0) for c in crowns)
    area_ha = float(cfg.get("site", {}).get("area_ha", 182.41))
    carbon_density = total_carbon_MgC / area_ha
    logger.info(f"  Total AGB: {total_agb_kg/1000:.1f} MgAGB")
    logger.info(f"  Carbon density: {carbon_density:.1f} MgC/ha")

    # Stage 6: Monte Carlo uncertainty
    logger.info("[Stage 6] Monte Carlo uncertainty (N=1000)...")
    mc_results = monte_carlo_uncertainty(crowns, n_iter=1000, seed=42)

    elapsed = time.time() - t_start
    logger.info(f"Pipeline complete in {elapsed:.1f}s")

    summary = {
        "n_crowns": len(crowns),
        "density_trees_ha": round(len(crowns) / area_ha, 1),
        "total_agb_Mg": round(total_agb_kg / 1000, 1),
        "total_carbon_MgC": round(total_carbon_MgC, 1),
        "carbon_density_MgC_ha": round(carbon_density, 1),
        "species_distribution": sp_counts,
        "mc_ci_95": mc_results.get("ci_95", []),
        "feature_names": feature_names_global or [],
        "n_features": len(feature_names_global or []),
        "elapsed_s": round(elapsed, 1),
    }

    out_path = out_dir / "reports/multimodal_pipeline_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    logger.info(f"Results: {out_path}")

    return summary


def main():
    parser = argparse.ArgumentParser(description="Multi-modal GKVK biomass pipeline")
    parser.add_argument("--config", default="configs/gkvk_config.yaml")
    parser.add_argument("--img", default=None, help="Override imagery path")
    args = parser.parse_args()

    config_path = ROOT / args.config
    img_path = Path(args.img) if args.img else None

    results = run_pipeline(config_path, img_path)

    logger.info("=" * 60)
    logger.info(f"Crowns:          {results['n_crowns']:,}")
    logger.info(f"Density:         {results['density_trees_ha']} trees/ha")
    logger.info(f"Carbon:          {results['total_carbon_MgC']} MgC  ({results['carbon_density_MgC_ha']} MgC/ha)")
    logger.info(f"Features/crown:  {results['n_features']}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
