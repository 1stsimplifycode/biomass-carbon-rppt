"""
Process SRTM 1-arcsec DEM for GKVK Bengaluru.

Steps:
  1. Load N13E077.hgt
  2. Reproject + resample from WGS84/30m to UTM43N/0.30m to match main GeoTIFF
  3. Compute 8 topographic features
  4. Save each feature as outputs/gkvk/masks/topo_<name>.npy
  5. Save summary to outputs/gkvk/reports/topography_report.json
"""

import json
import sys
from pathlib import Path

import numpy as np
import rasterio
from rasterio.crs import CRS

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.data.topography import (
    load_srtm_hgt,
    clip_to_extent,
    compute_all_topographic_features,
    TOPO_FEATURE_NAMES,
)
from src.utils.logging_utils import get_logger
from src.utils.io_utils import ensure_dir, save_json

logger = get_logger(__name__)

HGT_PATH  = ROOT / "outputs" / "gkvk" / "imagery" / "N13E077.hgt"
TIFF_PATH = ROOT / "outputs" / "gkvk" / "imagery" / "gkvk_demo_esri_z19.tif"
MASK_DIR  = ROOT / "outputs" / "gkvk" / "masks"
REP_DIR   = ROOT / "outputs" / "gkvk" / "reports"


def _band_stats(arr: np.ndarray, name: str) -> dict:
    valid = arr[~np.isnan(arr)]
    if valid.size == 0:
        return {"name": name, "min": None, "max": None, "mean": None, "std": None}
    return {
        "name":   name,
        "min":    float(np.nanmin(arr)),
        "max":    float(np.nanmax(arr)),
        "mean":   float(np.nanmean(arr)),
        "std":    float(np.nanstd(arr)),
        "n_valid": int(valid.size),
        "n_nan":   int(np.isnan(arr).sum()),
    }


def main():
    ensure_dir(MASK_DIR)
    ensure_dir(REP_DIR)

    if not HGT_PATH.exists():
        logger.error(f"SRTM file not found: {HGT_PATH}")
        sys.exit(1)

    # ── 1. Load HGT ────────────────────────────────────────────────────────
    logger.info(f"Loading SRTM: {HGT_PATH}")
    dem_wgs84, dem_transform, _ = load_srtm_hgt(HGT_PATH)
    logger.info(f"  Shape: {dem_wgs84.shape}  range: [{np.nanmin(dem_wgs84):.0f}, {np.nanmax(dem_wgs84):.0f}] m")

    # ── 2. Read target extent from main GeoTIFF ────────────────────────────
    logger.info(f"Reading target extent: {TIFF_PATH}")
    with rasterio.open(TIFF_PATH) as src:
        target_transform = src.transform
        target_shape     = (src.height, src.width)
        target_epsg      = src.crs.to_epsg()
    logger.info(f"  Target: {target_shape}  GSD={target_transform.a:.2f}m  EPSG:{target_epsg}")

    # ── 3. Reproject + resample DEM to match main GeoTIFF ─────────────────
    logger.info("Reprojecting SRTM WGS84/30m -> UTM43N/0.30m (bilinear)...")
    dem_utm = clip_to_extent(
        dem_wgs84, dem_transform,
        target_transform, target_shape,
        target_epsg=target_epsg, src_epsg=4326,
    )
    logger.info(f"  Reprojected shape: {dem_utm.shape}  "
                f"range: [{np.nanmin(dem_utm):.1f}, {np.nanmax(dem_utm):.1f}] m")

    # ── 4. Compute topographic features ───────────────────────────────────
    gsd_m = abs(float(target_transform.a))
    logger.info(f"Computing 8 topographic features at GSD={gsd_m} m...")
    topo_stack, names = compute_all_topographic_features(dem_utm, gsd_m)
    logger.info(f"  Feature stack shape: {topo_stack.shape}")

    # ── 5. Save individual .npy files ─────────────────────────────────────
    stats_list = []
    for i, name in enumerate(names):
        arr  = topo_stack[:, :, i]
        path = MASK_DIR / f"topo_{name}.npy"
        np.save(path, arr)
        st = _band_stats(arr, name)
        stats_list.append(st)
        logger.info(f"  {name:22s}: min={st['min']:8.2f}  max={st['max']:8.2f}  "
                    f"mean={st['mean']:8.2f}  std={st['std']:7.2f}")

    # Also save the full stack for convenience
    np.save(MASK_DIR / "topo_stack.npy", topo_stack)

    # ── 6. Report ──────────────────────────────────────────────────────────
    report = {
        "srtm_source":     "N13E077.SRTMGL1.hgt (ESA STEP, 1-arcsec, ~30m native)",
        "src_crs":         "EPSG:4326",
        "dst_crs":         f"EPSG:{target_epsg}",
        "native_gsd_m":    30.0,
        "output_gsd_m":    gsd_m,
        "output_shape":    list(target_shape),
        "features":        names,
        "feature_stats":   stats_list,
    }
    save_json(report, REP_DIR / "topography_report.json")
    logger.info(f"Saved report: {REP_DIR / 'topography_report.json'}")

    print("=" * 60)
    print("TOPOGRAPHY PROCESSING COMPLETE")
    print("=" * 60)
    for st in stats_list:
        print(f"  {st['name']:22s}: [{st['min']:7.2f}, {st['max']:7.2f}]  "
              f"mean={st['mean']:.2f}  std={st['std']:.2f}")
    print(f"  Stack saved: {MASK_DIR / 'topo_stack.npy'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
