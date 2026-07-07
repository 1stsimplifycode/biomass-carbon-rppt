"""
Preprocess acquired GKVK GeoTIFF into:
  1. Vegetation indices (ExG, NDVI-proxy, GLI, VARI, MSAVI2)
  2. Overlapping 512×512 inference tiles (as NumPy .npy + metadata JSON)
  3. Quicklook PNG for visual QA

Usage:
  python scripts/prepare_gkvk_data.py                     # uses demo area ESRI tif
  python scripts/prepare_gkvk_data.py --tif outputs/gkvk/imagery/gkvk_full_esri_z19.tif
  python scripts/prepare_gkvk_data.py --tif <path> --sentinel2   # 4-band BGRN mode
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import ensure_dir, save_json

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Index computation for RGB (no NIR) and BGRN (with NIR)
# ---------------------------------------------------------------------------

def compute_indices_rgb(R: np.ndarray, G: np.ndarray, B: np.ndarray) -> dict:
    """Returns dict of 2-D float32 index arrays from uint8 RGB channels."""
    R = R.astype(np.float32) / 255.0
    G = G.astype(np.float32) / 255.0
    B = B.astype(np.float32) / 255.0
    eps = 1e-6

    # Excess Green Index — best NDVI-proxy for RGB
    ExG = 2 * G - R - B

    # Visible Atmospherically Resistant Index
    VARI = (G - R) / (G + R - B + eps)
    VARI = np.clip(VARI, -1, 1)

    # Green Leaf Index
    GLI = (2 * G - R - B) / (2 * G + R + B + eps)

    # Normalised Green-Red Difference
    NGRDI = (G - R) / (G + R + eps)

    # Combined vegetation confidence (average of normalised proxies)
    # Scale ExG to [-1,1] range approximately
    ExG_norm = np.clip(ExG / 1.5, -1, 1)
    VEG_SCORE = (ExG_norm + GLI + NGRDI) / 3.0

    return {
        "ExG": ExG.astype(np.float32),
        "VARI": VARI.astype(np.float32),
        "GLI": GLI.astype(np.float32),
        "NGRDI": NGRDI.astype(np.float32),
        "VEG_SCORE": VEG_SCORE.astype(np.float32),
    }


def compute_indices_bgrn(B_band, G_band, R_band, NIR_band, scale=10000.0) -> dict:
    """Returns indices from 16-bit Sentinel-2 BGRN bands."""
    B = B_band.astype(np.float32) / scale
    G = G_band.astype(np.float32) / scale
    R = R_band.astype(np.float32) / scale
    N = NIR_band.astype(np.float32) / scale
    eps = 1e-6

    NDVI  = (N - R) / (N + R + eps)
    EVI   = 2.5 * (N - R) / (N + 6*R - 7.5*B + 1 + eps)
    SAVI  = 1.5 * (N - R) / (N + R + 0.5 + eps)
    ExG   = 2*G - R - B
    GLI   = (2*G - R - B) / (2*G + R + B + eps)
    MSAVI2 = (2*N + 1 - np.sqrt((2*N + 1)**2 - 8*(N - R))) / 2

    return {
        "NDVI":   np.clip(NDVI, -1, 1).astype(np.float32),
        "EVI":    np.clip(EVI,  -2, 2).astype(np.float32),
        "SAVI":   np.clip(SAVI, -1, 1).astype(np.float32),
        "ExG":    ExG.astype(np.float32),
        "GLI":    np.clip(GLI, -1, 1).astype(np.float32),
        "MSAVI2": np.clip(MSAVI2, -1, 1).astype(np.float32),
        "VEG_SCORE": np.clip(NDVI, -1, 1).astype(np.float32),  # NDVI as primary score
    }


def vegetation_mask(veg_score: np.ndarray, threshold: float = 0.04) -> np.ndarray:
    return (veg_score > threshold).astype(np.uint8)


# ---------------------------------------------------------------------------
# Tiling
# ---------------------------------------------------------------------------

def tile_image(
    image: np.ndarray,   # (C, H, W)
    tile_size: int,
    stride: int,
    transform,           # rasterio Affine
    epsg: int,
) -> list:
    """Return list of dicts: {array, row_off, col_off, window_transform}."""
    from rasterio.transform import from_origin
    C, H, W = image.shape
    tiles = []
    r = 0
    while r + tile_size <= H or (r == 0):
        r_end = min(r + tile_size, H)
        c = 0
        while c + tile_size <= W or (c == 0):
            c_end = min(c + tile_size, W)
            patch = np.zeros((C, tile_size, tile_size), dtype=image.dtype)
            patch[:, :r_end-r, :c_end-c] = image[:, r:r_end, c:c_end]

            # Sub-transform for this tile
            x_origin = transform.c + c * transform.a
            y_origin = transform.f + r * transform.e
            sub_t = from_origin(x_origin, y_origin, abs(transform.a), abs(transform.e))

            tiles.append({
                "array": patch,
                "row_off": r,
                "col_off": c,
                "row_end": r_end,
                "col_end": c_end,
                "tile_transform": sub_t,
                "epsg": epsg,
            })
            c += stride
            if c_end == W:
                break
        r += stride
        if r_end == H:
            break

    return tiles


# ---------------------------------------------------------------------------
# Quicklook
# ---------------------------------------------------------------------------

def save_quicklook(image_rgb: np.ndarray, veg_mask: np.ndarray, out_path: Path):
    """Save 3-panel PNG: RGB | VegMask | RGB+mask overlay."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    H, W = veg_mask.shape
    rgb = np.clip(image_rgb.transpose(1, 2, 0), 0, 255).astype(np.uint8)
    mask_rgb = np.zeros((H, W, 3), dtype=np.uint8)
    mask_rgb[veg_mask == 1] = [0, 180, 0]

    overlay = rgb.copy()
    overlay[veg_mask == 1] = (overlay[veg_mask == 1] * 0.6 + np.array([0, 180, 0]) * 0.4).astype(np.uint8)

    fig, axes = plt.subplots(1, 3, figsize=(18, 6), dpi=100)
    for ax, img, title in zip(
        axes,
        [rgb, mask_rgb, overlay],
        ["RGB Imagery (ESRI World Imagery)", "Vegetation Mask (ExG > 0.04)", "Overlay"],
    ):
        ax.imshow(img)
        ax.set_title(title, fontsize=12)
        ax.axis("off")

    plt.suptitle("GKVK Bengaluru — Preprocessing QA", fontsize=14, fontweight="bold")
    plt.tight_layout()
    ensure_dir(out_path.parent)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    logger.info(f"Quicklook: {out_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Preprocess GKVK imagery")
    ap.add_argument("--tif", default=None, help="Path to input GeoTIFF (auto-detected if omitted)")
    ap.add_argument("--sentinel2", action="store_true", help="Input has 4 bands (BGRN)")
    ap.add_argument("--config", default="configs/gkvk_config.yaml")
    ap.add_argument("--tile_size", type=int, default=512)
    ap.add_argument("--stride", type=int, default=256)
    args = ap.parse_args()

    with open(ROOT / args.config) as f:
        cfg = yaml.safe_load(f)

    # Auto-find the most recent ESRI GeoTIFF if not specified
    if args.tif is None:
        img_dir = ROOT / cfg["output"]["imagery_dir"]
        candidates = sorted(img_dir.glob("*.tif"))
        if not candidates:
            logger.error(f"No GeoTIFF found in {img_dir}. Run acquire_gkvk_data.py first.")
            sys.exit(1)
        tif_path = candidates[-1]
        logger.info(f"Auto-selected: {tif_path}")
    else:
        tif_path = Path(args.tif)
    if not tif_path.exists():
        logger.error(f"File not found: {tif_path}")
        sys.exit(1)

    import rasterio
    with rasterio.open(tif_path) as src:
        bands = src.read()
        transform = src.transform
        epsg = int(str(src.crs.to_epsg()))
        gsd_x = abs(transform.a)
        logger.info(f"Image: {src.width}x{src.height}px, {src.count} bands, "
                    f"{gsd_x:.2f}m/px, EPSG:{epsg}")

    veg_thresh = cfg["vegetation_mask"]["exg_threshold"]

    if args.sentinel2 and bands.shape[0] >= 4:
        logger.info("Mode: Sentinel-2 BGRN (4-band)")
        indices = compute_indices_bgrn(bands[0], bands[1], bands[2], bands[3])
        rgb = bands[[2, 1, 0]]  # R=B04, G=B03, B=B02
        rgb = (rgb.astype(np.float32) / 100).clip(0, 255).astype(np.uint8)
        veg_thresh = cfg["vegetation_mask"]["ndvi_threshold"]
    else:
        logger.info("Mode: RGB (3-band)")
        r, g, b = bands[0], bands[1], bands[2]
        indices = compute_indices_rgb(r, g, b)
        rgb = bands[:3]

    vmask = vegetation_mask(indices["VEG_SCORE"], veg_thresh)
    veg_pct = vmask.mean() * 100
    logger.info(f"Vegetation coverage: {veg_pct:.1f}%")

    # Save outputs
    out_dir = ROOT / cfg["output"]["masks_dir"]
    ensure_dir(out_dir)
    fig_dir = ROOT / cfg["output"]["figures_dir"]
    ensure_dir(fig_dir)
    tile_dir = ROOT / cfg["output"]["imagery_dir"] / "tiles"
    ensure_dir(tile_dir)

    # Save index arrays
    for name, arr in indices.items():
        np.save(out_dir / f"{name}.npy", arr)
    np.save(out_dir / "vegetation_mask.npy", vmask)
    np.save(out_dir / "rgb.npy", rgb)
    logger.info(f"Saved {len(indices)+2} arrays to {out_dir}")

    # Quicklook
    save_quicklook(rgb, vmask, fig_dir / "gkvk_preprocessing_qa.png")

    # Tile for inference
    tiles = tile_image(
        np.concatenate([rgb, indices["VEG_SCORE"][np.newaxis]], axis=0),
        args.tile_size, args.stride, transform, epsg,
    )
    tile_meta = []
    for i, t in enumerate(tiles):
        np.save(tile_dir / f"tile_{i:04d}.npy", t["array"])
        tile_meta.append({
            "idx": i,
            "row_off": int(t["row_off"]),
            "col_off": int(t["col_off"]),
            "row_end": int(t["row_end"]),
            "col_end": int(t["col_end"]),
        })
    save_json({"tiles": tile_meta, "tile_size": args.tile_size, "stride": args.stride,
               "epsg": epsg, "transform": list(transform)[:6],
               "source_tif": str(tif_path),
               "gsd_m": float(gsd_x), "veg_pct": float(veg_pct)},
              tile_dir / "tile_meta.json")
    logger.info(f"Saved {len(tiles)} tiles to {tile_dir}")

    # Summary
    report = {
        "source_tif": str(tif_path),
        "image_shape": list(bands.shape),
        "gsd_m": float(gsd_x),
        "epsg": epsg,
        "veg_coverage_pct": float(veg_pct),
        "n_inference_tiles": len(tiles),
        "indices_computed": list(indices.keys()),
    }
    save_json(report, ROOT / cfg["output"]["reports_dir"] / "preprocessing_report.json")
    logger.info("Preprocessing complete. Next: python scripts/run_gkvk_inference.py")


if __name__ == "__main__":
    main()
