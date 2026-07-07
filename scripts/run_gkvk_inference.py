"""
Run full biomass/carbon inference pipeline on GKVK Bengaluru imagery.

Pipeline:
  1. Load preprocessed tiles + indices
  2. Vegetation segmentation (U-Net)  → binary canopy mask per tile
  3. Crown delineation via connected-components + watershed
  4. Crown metrics (area, diameter, shape)
  5. Species classification (majority-class for demo)
  6. Biomass regression (trained RF or allometric direct)
  7. Carbon conversion + Monte Carlo uncertainty
  8. Spatial aggregation → carbon density map (MgC/ha)
  9. Report + figures

Usage:
  python scripts/run_gkvk_inference.py
  python scripts/run_gkvk_inference.py --use_allometric   # skip ML regressor
  python scripts/run_gkvk_inference.py --tile_dir outputs/gkvk/imagery/tiles
"""

import argparse
import sys
from pathlib import Path
import json
import time

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import ensure_dir, save_json, load_json
from src.carbon.conversion import CarbonConverter, SPECIES_ALLOMETRY
from src.carbon.uncertainty import MonteCarloCarbonUncertainty
from src.carbon.aggregation import CarbonAggregator
from src.features.crown_metrics import CrownMetricExtractor

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Step 1 – Vegetation segmentation (U-Net on tiles)
# ---------------------------------------------------------------------------

def segment_tiles_unet(tile_dir: Path, mask_dir: Path, device="cpu"):
    """Apply U-Net canopy segmentation to each tile, save binary masks."""
    import torch
    from src.models.segmentation.unet import build_unet

    ensure_dir(mask_dir)
    tile_paths = sorted(tile_dir.glob("tile_*.npy"))
    if not tile_paths:
        raise FileNotFoundError(f"No tiles found in {tile_dir}")

    model = build_unet(n_channels=3, n_classes=1)
    # Try to load trained weights; fall back to index-based heuristic if absent
    ckpt = ROOT / "outputs" / "models" / "unet_best.pth"
    trained = False
    if ckpt.exists():
        state = torch.load(ckpt, map_location=device)
        model.load_state_dict(state)
        model.eval()
        trained = True
        logger.info(f"Loaded U-Net weights from {ckpt}")
    else:
        logger.warning("No trained U-Net found — using vegetation index threshold instead")

    model.to(device)
    results = []

    for i, tp in enumerate(tile_paths):
        arr = np.load(tp)            # (4, H, W): R,G,B,VEG
        rgb = arr[:3].astype(np.float32) / 255.0

        if trained:
            with torch.no_grad():
                x = torch.from_numpy(rgb[np.newaxis]).to(device)
                logit = model(x)[0, 0].cpu().numpy()
            mask = (logit > 0.0).astype(np.uint8)
        else:
            # Fall back to ExG threshold on the 4th channel (VEG_SCORE)
            veg_score = arr[3] if arr.shape[0] > 3 else compute_exg(arr[0], arr[1], arr[2])
            mask = (veg_score > 0.04).astype(np.uint8)

        out = mask_dir / f"mask_{i:04d}.npy"
        np.save(out, mask)
        results.append(out)
        if (i + 1) % 10 == 0:
            logger.info(f"  Segmented {i+1}/{len(tile_paths)} tiles")

    logger.info(f"Segmented {len(results)} tiles")
    return results


def compute_exg(R, G, B):
    r, g, b = R.astype(np.float32)/255, G.astype(np.float32)/255, B.astype(np.float32)/255
    return 2*g - r - b


# ---------------------------------------------------------------------------
# Step 2 – Crown delineation via connected components + distance transform
# ---------------------------------------------------------------------------

def delineate_crowns(mask: np.ndarray, gsd_m: float, min_area_m2: float, max_area_m2: float):
    """
    Apply watershed segmentation on a binary canopy mask to separate individual crowns.
    Returns list of crown dicts: {mask, bbox, area_px, area_m2, centroid_rc}
    """
    import cv2
    from scipy import ndimage as ndi
    try:
        from skimage.segmentation import watershed
        from skimage.feature import peak_local_max
        SKI_OK = True
    except ImportError:
        SKI_OK = False

    crowns = []
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    clean = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    clean = cv2.morphologyEx(clean, cv2.MORPH_CLOSE, kernel)

    if SKI_OK:
        # Distance-transform watershed
        dist = ndi.distance_transform_edt(clean)
        coords = peak_local_max(dist, min_distance=int(2.0/gsd_m), labels=clean)
        mk = np.zeros(dist.shape, dtype=bool)
        mk[tuple(coords.T)] = True
        markers, _ = ndi.label(mk)
        labels = watershed(-dist, markers, mask=clean)
    else:
        # Simple connected components fallback
        _, labels = cv2.connectedComponents(clean)

    for label_id in range(1, labels.max() + 1):
        cmask = (labels == label_id).astype(np.uint8)
        area_px = int(cmask.sum())
        area_m2 = area_px * gsd_m * gsd_m
        if area_m2 < min_area_m2 or area_m2 > max_area_m2:
            continue
        coords_yx = np.argwhere(cmask)
        r0, c0 = coords_yx.min(axis=0)
        r1, c1 = coords_yx.max(axis=0)
        cy, cx = coords_yx.mean(axis=0)
        crowns.append({
            "label": int(label_id),
            "area_px": area_px,
            "area_m2": float(area_m2),
            "bbox_rc": [int(r0), int(c0), int(r1), int(c1)],
            "centroid_rc": [float(cy), float(cx)],
        })

    return crowns


# ---------------------------------------------------------------------------
# Step 3 – Species classification (rule-based proxy for demo)
# ---------------------------------------------------------------------------

def classify_species_rgb(rgb_patch: np.ndarray) -> str:
    """
    Lightweight species proxy using colour statistics.
    Returns 'palm' | 'mango' | 'other'.
    """
    r, g, b = rgb_patch[0], rgb_patch[1], rgb_patch[2]
    r_mean = r.mean() / 255.0
    g_mean = g.mean() / 255.0
    b_mean = b.mean() / 255.0
    exg    = (2*g_mean - r_mean - b_mean)

    # Palms are typically grey-green with round, compact crown
    # Mangoes are darker green with dense canopy
    # Rough heuristic — replace with trained ViT when labels available
    if exg < 0.06 and g_mean < 0.35:
        return "palm"
    elif exg > 0.10 and g_mean > 0.35:
        return "mango"
    else:
        return "other"


# ---------------------------------------------------------------------------
# Step 4 – Biomass via allometric equations (direct path)
# ---------------------------------------------------------------------------

def allometric_agb(crown_area_m2: float, species: str) -> float:
    p = SPECIES_ALLOMETRY.get(species, SPECIES_ALLOMETRY["other"])
    return float(np.exp(p.a + p.b * np.log(crown_area_m2)))  # kg dry matter


# ---------------------------------------------------------------------------
# Step 5 – Build global crown list from all tiles
# ---------------------------------------------------------------------------

def collect_crowns_from_tiles(
    tile_dir: Path,
    mask_dir: Path,
    rgb_npy: Path,
    tile_meta: dict,
    gsd_m: float,
    cfg: dict,
) -> list:
    """Merge per-tile crown detections into global list with geo-coordinates."""
    tile_size   = tile_meta["tile_size"]
    transform   = tile_meta["transform"]       # [a, b, c, d, e, f] → Affine
    from rasterio.transform import Affine
    T = Affine(*transform[:6])

    min_area  = cfg["pipeline"]["min_crown_area_m2"]
    max_area  = cfg["pipeline"]["max_crown_area_m2"]

    all_crowns = []
    tile_infos = tile_meta["tiles"]
    total = len(tile_infos)

    for ti in tile_infos:
        i   = ti["idx"]
        r0  = ti["row_off"]
        c0  = ti["col_off"]
        mask_path = mask_dir / f"mask_{i:04d}.npy"
        tile_path = tile_dir  / f"tile_{i:04d}.npy"
        if not mask_path.exists():
            continue

        mask    = np.load(mask_path)
        arr     = np.load(tile_path)
        rgb     = arr[:3]
        crowns  = delineate_crowns(mask, gsd_m, min_area, max_area)

        for c in crowns:
            # Convert tile-local coords to global pixel coords
            cr, cc = c["centroid_rc"]
            gr, gc = r0 + int(cr), c0 + int(cc)

            # World coordinates via rasterio Affine
            lon_x = T.c + gc * T.a
            lat_y = T.f + gr * T.e

            # Extract crown patch for colour classification
            rb0, cb0, rb1, cb1 = c["bbox_rc"]
            patch = rgb[:, rb0:rb1+1, cb0:cb1+1]
            species = classify_species_rgb(patch) if patch.size > 0 else "other"

            agb_kg  = allometric_agb(c["area_m2"], species)
            agb_mg  = agb_kg / 1000.0

            all_crowns.append({
                "id":         len(all_crowns),
                "tile_idx":   i,
                "global_row": gr,
                "global_col": gc,
                "x_m":        float(lon_x),   # Easting (UTM) or lon
                "y_m":        float(lat_y),   # Northing or lat
                "species":    species,
                "area_m2":    c["area_m2"],
                "diameter_m": float(2 * np.sqrt(c["area_m2"] / np.pi)),
                "agb_kg":     float(agb_kg),
                "agb_Mg":     float(agb_mg),
            })

        if (i + 1) % 20 == 0:
            logger.info(f"  Processed {i+1}/{total} tiles | crowns so far: {len(all_crowns)}")

    logger.info(f"Total crowns detected: {len(all_crowns)}")
    return all_crowns


# ---------------------------------------------------------------------------
# Step 6 – Carbon + Uncertainty
# ---------------------------------------------------------------------------

def compute_carbon(crowns: list, cfg: dict):
    mc = MonteCarloCarbonUncertainty(n_samples=min(cfg["carbon"]["mc_samples"], 1000))

    total_agb = sum(c["agb_Mg"] for c in crowns)
    total_c   = total_agb * cfg["carbon"]["ipcc_cf"] * (1 + cfg["carbon"]["bgb_ratio"])
    co2e      = total_c * (44 / 12)

    rng = np.random.default_rng(42)
    results_by_species = {}
    for sp in ["palm", "mango", "other"]:
        sp_crowns = [c for c in crowns if c["species"] == sp]
        if not sp_crowns:
            continue
        areas_all = np.array([c["area_m2"] for c in sp_crowns])
        n_sp      = len(sp_crowns)
        # Sub-sample for MC, scale totals to full population
        MAX_MC = 500
        if n_sp > MAX_MC:
            idx    = rng.choice(n_sp, MAX_MC, replace=False)
            areas  = areas_all[idx]
            scale  = n_sp / MAX_MC
        else:
            areas  = areas_all
            scale  = 1.0
        mc_res = mc.propagate(areas, species=[sp] * len(areas))
        total_kg = mc_res.mean.sum() / 1000.0 * scale
        ci_lo    = mc_res.ci_lower.sum() / 1000.0 * scale
        ci_hi    = mc_res.ci_upper.sum() / 1000.0 * scale
        cv       = (mc_res.std.mean() / (mc_res.mean.mean() + 1e-8)) * 100
        results_by_species[sp] = {
            "count": int(n_sp),
            "total_carbon_MgC": float(total_kg),
            "ci_lower_MgC": float(ci_lo),
            "ci_upper_MgC": float(ci_hi),
            "cv_pct": float(cv),
        }

    return {
        "total_trees": int(len(crowns)),
        "total_agb_Mg": float(total_agb),
        "total_carbon_MgC": float(total_c),
        "total_co2e_Mg": float(co2e),
        "by_species": results_by_species,
    }


# ---------------------------------------------------------------------------
# Step 7 – Carbon density map
# ---------------------------------------------------------------------------

def build_carbon_map(crowns: list, cfg: dict, image_shape: tuple, gsd_m: float, out_path: Path):
    """Aggregate per-crown carbon to a gridded MgC/ha raster."""
    H, W = image_shape
    cell_m  = 25  # 25 m grid cells
    cell_px = max(1, int(cell_m / gsd_m))
    rows_g  = H // cell_px
    cols_g  = W // cell_px
    grid    = np.zeros((rows_g, cols_g), dtype=np.float32)
    cell_ha = (cell_px * gsd_m) ** 2 / 10_000

    for crown in crowns:
        gr, gc = crown["global_row"], crown["global_col"]
        ri, ci = gr // cell_px, gc // cell_px
        if 0 <= ri < rows_g and 0 <= ci < cols_g:
            grid[ri, ci] += crown["agb_Mg"] * cfg["carbon"]["ipcc_cf"] / cell_ha

    ensure_dir(out_path.parent)
    np.save(out_path, grid)
    logger.info(f"Carbon map: {rows_g}x{cols_g} grid @ {cell_m}m cells → {out_path}")
    return grid


# ---------------------------------------------------------------------------
# Visualisation
# ---------------------------------------------------------------------------

def save_results_figure(
    rgb: np.ndarray,
    vmask: np.ndarray,
    crowns: list,
    carbon_map: np.ndarray,
    carbon_summary: dict,
    out_path: Path,
):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches

    fig, axes = plt.subplots(2, 2, figsize=(20, 16), dpi=100)
    cmap_veg = plt.cm.YlGn

    # Panel 1: RGB
    axes[0, 0].imshow(rgb.transpose(1, 2, 0).clip(0, 255).astype(np.uint8))
    axes[0, 0].set_title("RGB Imagery — GKVK Bengaluru", fontsize=13)
    axes[0, 0].axis("off")

    # Panel 2: Vegetation mask + crown centroids
    axes[0, 1].imshow(vmask, cmap="Greens", vmin=0, vmax=1, alpha=0.8)
    colors = {"palm": "red", "mango": "blue", "other": "orange"}
    for c in crowns[::max(1, len(crowns)//2000)]:  # plot at most 2000 points
        col = colors.get(c["species"], "white")
        axes[0, 1].plot(c["global_col"], c["global_row"], ".", color=col, ms=2, alpha=0.7)
    patches = [mpatches.Patch(color=v, label=k) for k, v in colors.items()]
    axes[0, 1].legend(handles=patches, loc="upper right", fontsize=9)
    axes[0, 1].set_title(f"Canopy Mask + {len(crowns):,} Crown Centroids", fontsize=13)
    axes[0, 1].axis("off")

    # Panel 3: Carbon map
    im = axes[1, 0].imshow(carbon_map, cmap="hot_r", vmin=0)
    plt.colorbar(im, ax=axes[1, 0], fraction=0.046, label="MgC/ha")
    axes[1, 0].set_title("Carbon Density Map (MgC/ha)", fontsize=13)
    axes[1, 0].axis("off")

    # Panel 4: Species pie + carbon summary
    axes[1, 1].axis("off")
    sp_summary = carbon_summary.get("by_species", {})
    lines = [
        f"Site: Gandhi Krishi Vigyana Kendra, Bengaluru",
        "",
        f"Trees detected:       {carbon_summary['total_trees']:,}",
        f"Total AGB:            {carbon_summary['total_agb_Mg']:.1f} Mg",
        f"Total carbon:         {carbon_summary['total_carbon_MgC']:.1f} MgC",
        f"CO2 equivalent:       {carbon_summary['total_co2e_Mg']:.1f} Mg CO2e",
        "",
        "By species:",
    ]
    for sp, v in sp_summary.items():
        lines.append(
            f"  {sp:8s}: {v['count']:5d} trees  {v['total_carbon_MgC']:.2f} MgC "
            f"(CI: {v['ci_lower_MgC']:.2f}–{v['ci_upper_MgC']:.2f})"
        )
    if carbon_map.max() > 0:
        lines += [
            "",
            f"Carbon density mean:  {carbon_map[carbon_map > 0].mean():.1f} MgC/ha",
            f"Carbon density max:   {carbon_map.max():.1f} MgC/ha",
        ]
    text = "\n".join(lines)
    axes[1, 1].text(0.05, 0.95, text, transform=axes[1, 1].transAxes,
                    fontsize=11, verticalalignment="top", fontfamily="monospace",
                    bbox=dict(boxstyle="round", facecolor="lightyellow", alpha=0.8))
    axes[1, 1].set_title("Carbon Stock Summary", fontsize=13)

    plt.suptitle("GKVK Bengaluru — Biomass & Carbon Stock Estimation\n"
                 "(Sub-1m ESRI World Imagery | Allometric Equations | IPCC CF=0.47)",
                 fontsize=14, fontweight="bold")
    plt.tight_layout()
    ensure_dir(out_path.parent)
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    logger.info(f"Results figure: {out_path}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="Run GKVK inference pipeline")
    ap.add_argument("--config", default="configs/gkvk_config.yaml")
    ap.add_argument("--tile_dir", default=None)
    ap.add_argument("--mask_dir", default=None)
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()

    with open(ROOT / args.config) as f:
        cfg = yaml.safe_load(f)

    tile_dir = Path(args.tile_dir) if args.tile_dir else ROOT / cfg["output"]["imagery_dir"] / "tiles"
    mask_dir = Path(args.mask_dir) if args.mask_dir else ROOT / cfg["output"]["masks_dir"] / "seg_masks"
    rep_dir  = ROOT / cfg["output"]["reports_dir"]
    map_dir  = ROOT / cfg["output"]["maps_dir"]
    fig_dir  = ROOT / cfg["output"]["figures_dir"]

    # Load tile metadata
    meta_path = tile_dir / "tile_meta.json"
    if not meta_path.exists():
        logger.error(f"Tile metadata not found: {meta_path}. Run prepare_gkvk_data.py first.")
        sys.exit(1)
    tile_meta = load_json(meta_path)
    gsd_m = tile_meta.get("gsd_m", cfg["site"]["pixel_size_m"])
    logger.info(f"GSD: {gsd_m:.3f} m/px | {len(tile_meta['tiles'])} tiles")

    # Step 1: Segment
    t0 = time.time()
    logger.info("=== Step 1: Vegetation segmentation ===")
    seg_mask_dir = ROOT / cfg["output"]["masks_dir"] / "seg_masks"
    segment_tiles_unet(tile_dir, seg_mask_dir, args.device)
    logger.info(f"  Done in {time.time()-t0:.1f}s")

    # Step 2-4: Crown delineation + species + allometric biomass
    logger.info("=== Step 2-4: Crown delineation + biomass ===")
    t0 = time.time()
    rgb_path = ROOT / cfg["output"]["masks_dir"] / "rgb.npy"
    crowns = collect_crowns_from_tiles(tile_dir, seg_mask_dir, rgb_path, tile_meta, gsd_m, cfg)
    logger.info(f"  {len(crowns)} valid crowns | {time.time()-t0:.1f}s")

    if not crowns:
        logger.warning("No crowns detected. Check imagery and mask quality.")
        sys.exit(0)

    # Step 5: Carbon
    logger.info("=== Step 5: Carbon estimation + uncertainty ===")
    carbon_summary = compute_carbon(crowns, cfg)
    logger.info(
        f"  Total carbon: {carbon_summary['total_carbon_MgC']:.2f} MgC | "
        f"CO2e: {carbon_summary['total_co2e_Mg']:.2f} Mg"
    )

    # Step 6: Carbon map
    logger.info("=== Step 6: Spatial aggregation → carbon map ===")
    vmask_path = ROOT / cfg["output"]["masks_dir"] / "vegetation_mask.npy"
    vmask = np.load(vmask_path) if vmask_path.exists() else np.ones((512, 512), dtype=np.uint8)
    carbon_map = build_carbon_map(
        crowns, cfg, (vmask.shape[0], vmask.shape[1]), gsd_m,
        map_dir / "carbon_density_gkvk.npy",
    )

    # Step 7: Save reports
    species_counts = {}
    species_agb    = {}
    for c in crowns:
        sp = c["species"]
        species_counts[sp] = species_counts.get(sp, 0) + 1
        species_agb[sp]    = species_agb.get(sp, 0.0) + c["agb_Mg"]

    report = {
        "site": cfg["site"]["name"],
        "gsd_m": gsd_m,
        **carbon_summary,
        "species_counts": species_counts,
        "species_agb_Mg": {k: round(v, 3) for k, v in species_agb.items()},
        "carbon_map_shape": list(carbon_map.shape),
        "carbon_density_mean_MgC_ha": float(carbon_map[carbon_map > 0].mean()) if carbon_map.max() > 0 else 0,
        "carbon_density_max_MgC_ha": float(carbon_map.max()),
    }
    save_json(report,  rep_dir  / "gkvk_carbon_report.json")
    save_json(crowns,  rep_dir  / "gkvk_crowns.json")
    logger.info(f"Report saved: {rep_dir}/gkvk_carbon_report.json")

    # Step 8: Visualise
    logger.info("=== Step 7: Generating figures ===")
    rgb = np.load(ROOT / cfg["output"]["masks_dir"] / "rgb.npy") if (ROOT / cfg["output"]["masks_dir"] / "rgb.npy").exists() else np.zeros((3, 512, 512), dtype=np.uint8)
    save_results_figure(rgb, vmask, crowns, carbon_map, report, fig_dir / "gkvk_results.png")

    # Print summary
    print("\n" + "="*60)
    print("  GKVK BENGALURU — CARBON STOCK RESULTS")
    print("="*60)
    print(f"  Trees detected  : {len(crowns):,}")
    for sp, cnt in species_counts.items():
        pct = 100*cnt/len(crowns)
        print(f"    {sp:10s}  : {cnt:5d} ({pct:.0f}%)")
    print(f"  Total AGB       : {carbon_summary['total_agb_Mg']:.2f} Mg dry weight")
    print(f"  Total carbon    : {carbon_summary['total_carbon_MgC']:.2f} MgC")
    print(f"  CO2 equivalent  : {carbon_summary['total_co2e_Mg']:.2f} Mg CO2e")
    if carbon_map.max() > 0:
        print(f"  Carbon density  : {report['carbon_density_mean_MgC_ha']:.1f} MgC/ha (mean)")
    print("="*60)
    print(f"  Report : {rep_dir}/gkvk_carbon_report.json")
    print(f"  Map    : {map_dir}/carbon_density_gkvk.npy")
    print(f"  Figure : {fig_dir}/gkvk_results.png")
    print("="*60)


if __name__ == "__main__":
    main()
