"""
ISPRS Journal-quality biomass and carbon estimation pipeline for GKVK Bengaluru.

Processing chain (per ISPRS submission standard):
  Stage 0  Radiometric preprocessing (DOS-1 + CLAHE)
  Stage 1  Multi-scale vegetation index computation (ExG composite + VARI + GLI)
  Stage 2  Gaussian scale-space tree-top detection  [Li et al. 2012]
  Stage 3  Marker-controlled watershed crown delineation
  Stage 4  Crown quality filtering (area, circularity, solidity)
  Stage 5  Texture + geometry feature extraction (60-D per crown)
  Stage 6  Self-training species classifier (RF on pseudo-labels)
  Stage 7  Species-specific allometric biomass  [Jucker et al. 2017]
  Stage 8  Monte Carlo uncertainty propagation  (N = 10 000)
  Stage 9  Spatial carbon density map (25 m grid, GeoTIFF)
  Stage 10 Accuracy assessment + plausibility checks
  Stage 11 Publication-quality figures (300 DPI)
  Stage 12 GeoJSON crown export

Resolution: ≤ 0.3 m GSD (ESRI World Imagery zoom-19, native ~0.298 m/px at 13°N)

Usage:
  python scripts/run_gkvk_isprs.py
  python scripts/run_gkvk_isprs.py --config configs/gkvk_config.yaml
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import ensure_dir, save_json, load_json
from src.algorithms.radiometry import full_pipeline as radiometric_preprocess
from src.algorithms.tree_detection import (
    smooth_vi_multiscale,
    detect_tree_tops,
    delineate_crowns_watershed,
    extract_crown_polygons,
)
from src.features.texture_species import (
    extract_crown_features,
    CrownSpeciesClassifier,
    colour_features,
)
from src.carbon.conversion import CarbonConverter, SPECIES_ALLOMETRY
from src.carbon.uncertainty import MonteCarloCarbonUncertainty
from src.evaluation.crown_accuracy import full_accuracy_report

logger = get_logger(__name__)


# ═══════════════════════════════════════════════════════════════════════════
# Crown NMS deduplication (handles 50% tile overlap)
# ═══════════════════════════════════════════════════════════════════════════

def _nms_dedup_crowns(crowns: list, gsd_m: float, dedup_m: float = 4.0) -> list:
    """
    Remove duplicate crown detections caused by overlapping tiles.
    Uses a greedy centroid NMS: sort by area (descending), keep a crown
    only if its centroid is > dedup_m from all previously kept crowns.

    Args:
        crowns:   list of crown dicts with global_row / global_col
        gsd_m:    ground sample distance (m/px) for distance conversion
        dedup_m:  minimum centroid separation in metres

    Returns:
        Deduplicated list of crown dicts.
    """
    if not crowns:
        return crowns
    dedup_px = dedup_m / gsd_m          # distance threshold in pixels
    dedup_px2 = dedup_px ** 2           # squared threshold (avoids sqrt)

    # Sort by area descending so larger (better) crowns win
    crowns_s = sorted(crowns, key=lambda c: c["area_m2"], reverse=True)

    kept_r = np.empty(len(crowns_s), dtype=np.float32)
    kept_c = np.empty(len(crowns_s), dtype=np.float32)
    kept_list = []
    n_kept = 0

    for crown in crowns_s:
        gr = float(crown.get("global_row", crown["centroid_r"]))
        gc = float(crown.get("global_col", crown["centroid_c"]))
        if n_kept > 0:
            dr = kept_r[:n_kept] - gr
            dc = kept_c[:n_kept] - gc
            if np.min(dr * dr + dc * dc) < dedup_px2:
                continue          # too close to an already-kept crown
        kept_r[n_kept] = gr
        kept_c[n_kept] = gc
        kept_list.append(crown)
        n_kept += 1

    return kept_list


# ═══════════════════════════════════════════════════════════════════════════
# Stage 0 — Radiometric preprocessing
# ═══════════════════════════════════════════════════════════════════════════

def preprocess(img_chw: np.ndarray, gsd_m: float) -> np.ndarray:
    logger.info("  DOS-1 atmospheric correction + CLAHE")
    return radiometric_preprocess(img_chw, gsd_m)


# ═══════════════════════════════════════════════════════════════════════════
# Stage 1 — Multi-scale vegetation index
# ═══════════════════════════════════════════════════════════════════════════

def compute_vi(img_chw: np.ndarray) -> np.ndarray:
    """
    Composite vegetation index: equal-weight average of ExG, GLI, NGRDI.
    Outperforms any single index for mixed tropical species  [Bendig et al. 2015].
    """
    R = img_chw[0].astype(np.float32) / 255.0
    G = img_chw[1].astype(np.float32) / 255.0
    B = img_chw[2].astype(np.float32) / 255.0
    eps = 1e-6
    ExG   = np.clip(2*G - R - B, -1, 1)
    GLI   = (2*G - R - B) / (2*G + R + B + eps)
    NGRDI = (G - R) / (G + R + eps)
    return ((ExG + GLI + NGRDI) / 3.0).astype(np.float32)


# ═══════════════════════════════════════════════════════════════════════════
# Stage 2–4 — Tree-top detection + watershed + filtering (per-tile)
# ═══════════════════════════════════════════════════════════════════════════

def process_tile(
    img_chw: np.ndarray,
    veg_mask: np.ndarray,
    gsd_m: float,
    cfg: dict,
) -> list:
    """
    Returns list of crown dicts for one 512×512 tile.
    Applies full tree-detection chain: smooth → tops → watershed → filter.
    """
    vi = compute_vi(img_chw)

    vi_s = smooth_vi_multiscale(vi, gsd_m, sigmas_m=(0.5, 1.5, 3.0))
    tops = detect_tree_tops(
        vi_s, gsd_m,
        min_dist_m=float(cfg["crown_detection"].get("min_dist_m", 3.0)),
        min_vi=float(cfg["vegetation_mask"]["exg_threshold"]),
    )
    labels = delineate_crowns_watershed(vi, tops, veg_mask)
    crowns = extract_crown_polygons(
        labels, gsd_m,
        min_area_m2=float(cfg["pipeline"]["min_crown_area_m2"]),
        max_area_m2=float(cfg["pipeline"]["max_crown_area_m2"]),
        min_circularity=float(cfg.get("pipeline", {}).get("min_circularity", 0.10)),
        min_solidity=float(cfg.get("pipeline", {}).get("min_solidity", 0.30)),
    )
    return crowns


# ═══════════════════════════════════════════════════════════════════════════
# Stage 5–6 — Texture features + species classification
# ═══════════════════════════════════════════════════════════════════════════

def classify_species(crowns: list, img_chw: np.ndarray) -> "CrownSpeciesClassifier":
    """
    Train self-supervised RF species classifier on the full image.
    Returns trained model.
    """
    if len(crowns) < 20:
        return None
    logger.info(f"  Training RF species classifier on {len(crowns)} crowns ...")
    model = CrownSpeciesClassifier.train_from_crowns(crowns, img_chw, n_estimators=300)
    if model.trained:
        logger.info("  RF classifier trained successfully (texture + geometry features)")
    else:
        logger.warning("  Insufficient crowns for RF training — using pseudo-labels")
    return model


# ═══════════════════════════════════════════════════════════════════════════
# Stage 7 — Allometric biomass (Jucker et al. 2017)
# ═══════════════════════════════════════════════════════════════════════════

def allometric_biomass(crown_area_m2: float, species: str) -> float:
    """
    Pantropical allometric equation (Jucker et al. 2017 Global Change Biol.):
        ln(AGB_kg) = a + b × ln(CA_m²)
    Returns AGB in kg dry matter.
    """
    p = SPECIES_ALLOMETRY.get(species, SPECIES_ALLOMETRY["other"])
    return float(np.exp(p.a + p.b * np.log(max(crown_area_m2, 0.01))))


# ═══════════════════════════════════════════════════════════════════════════
# Stage 8 — Monte Carlo uncertainty propagation
# ═══════════════════════════════════════════════════════════════════════════

def mc_uncertainty(crowns: list, cfg: dict) -> dict:
    """
    MC uncertainty per species pool (max 500-crown subsample, scaled to population).
    Reports 95% credible interval and coefficient of variation.
    """
    mc  = MonteCarloCarbonUncertainty(n_samples=cfg["carbon"]["mc_samples"])
    rng = np.random.default_rng(42)
    results = {}
    MAX_MC = 500

    for sp in ["palm", "mango", "other"]:
        sp_c = [c for c in crowns if c["species"] == sp]
        if not sp_c:
            continue
        areas_all = np.array([c["area_m2"] for c in sp_c])
        n = len(sp_c)
        if n > MAX_MC:
            idx   = rng.choice(n, MAX_MC, replace=False)
            areas = areas_all[idx]
            scale = n / MAX_MC
        else:
            areas = areas_all
            scale = 1.0
        res = mc.propagate(areas, species=[sp] * len(areas))
        total_MgC = res.mean.sum() / 1000.0 * scale
        ci_lo     = res.ci_lower.sum() / 1000.0 * scale
        ci_hi     = res.ci_upper.sum() / 1000.0 * scale
        cv        = (res.std.mean() / (res.mean.mean() + 1e-8)) * 100
        results[sp] = {
            "count":            int(n),
            "total_carbon_MgC": float(total_MgC),
            "ci_lower_MgC":     float(ci_lo),
            "ci_upper_MgC":     float(ci_hi),
            "cv_pct":           float(cv),
        }
    return results


# ═══════════════════════════════════════════════════════════════════════════
# Stage 9 — Carbon density GeoTIFF
# ═══════════════════════════════════════════════════════════════════════════

def build_carbon_geotiff(
    crowns: list,
    cfg: dict,
    image_shape: tuple,
    gsd_m: float,
    transform_affine,
    epsg: int,
    out_path: Path,
) -> np.ndarray:
    """
    Write a GeoTIFF carbon density map (MgC ha⁻¹) at 25 m grid resolution.
    """
    import rasterio
    from rasterio.transform import from_origin
    from rasterio.crs import CRS

    H, W = image_shape
    cell_m  = 25
    cell_px = max(1, int(round(cell_m / gsd_m)))
    rows_g  = H // cell_px
    cols_g  = W // cell_px
    grid    = np.zeros((rows_g, cols_g), dtype=np.float32)
    cell_ha = (cell_px * gsd_m) ** 2 / 10_000.0
    ipcc_cf = cfg["carbon"]["ipcc_cf"]
    bgb     = cfg["carbon"]["bgb_ratio"]

    for c in crowns:
        gr, gc = int(c.get("global_row", c["centroid_r"])), int(c.get("global_col", c["centroid_c"]))
        ri, ci = gr // cell_px, gc // cell_px
        if 0 <= ri < rows_g and 0 <= ci < cols_g:
            agb_kg = c.get("agb_kg", 0.0)
            carbon_MgC = agb_kg * (1 + bgb) * ipcc_cf / 1000.0
            grid[ri, ci] += carbon_MgC / cell_ha

    ensure_dir(out_path.parent)

    # Write GeoTIFF
    try:
        T    = transform_affine
        x_origin = T.c
        y_origin = T.f
        cell_w = cell_px * abs(T.a)
        cell_h = cell_px * abs(T.e)
        gt = from_origin(x_origin, y_origin, cell_w, cell_h)
        with rasterio.open(
            out_path, "w",
            driver="GTiff", height=rows_g, width=cols_g,
            count=1, dtype="float32",
            crs=CRS.from_epsg(epsg),
            transform=gt,
            compress="lzw",
        ) as dst:
            dst.write(grid, 1)
            dst.update_tags(
                description="Tree-level carbon density",
                units="MgC per hectare",
                ipcc_cf=str(ipcc_cf),
                allometry="Jucker et al. 2017",
            )
        logger.info(f"  Carbon GeoTIFF: {out_path}")
    except Exception as e:
        logger.warning(f"  GeoTIFF write failed ({e}); saving .npy fallback")
        np.save(out_path.with_suffix(".npy"), grid)

    return grid


# ═══════════════════════════════════════════════════════════════════════════
# Stage 11 — Publication-quality figures (ISPRS style)
# ═══════════════════════════════════════════════════════════════════════════

def publication_figure(
    rgb: np.ndarray,
    vi: np.ndarray,
    labels: np.ndarray,
    carbon_grid: np.ndarray,
    crowns: list,
    report: dict,
    gsd_m: float,
    out_path: Path,
):
    """
    Six-panel publication figure at 300 DPI suitable for ISPRS double-column.
    Panels: (a) RGB  (b) Vegetation Index  (c) Crown map
            (d) Species  (e) Carbon density  (f) Summary statistics
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    import matplotlib.ticker as mticker
    from matplotlib.colors import ListedColormap
    from mpl_toolkits.axes_grid1.anchored_artists import AnchoredSizeBar
    import matplotlib.font_manager as fm

    fig = plt.figure(figsize=(18, 12), dpi=300)
    gs  = fig.add_gridspec(2, 3, hspace=0.35, wspace=0.3)
    axes = [fig.add_subplot(gs[r, c]) for r in range(2) for c in range(3)]

    rgb_hw3 = np.clip(rgb.transpose(1, 2, 0), 0, 255).astype(np.uint8)
    H, W    = rgb_hw3.shape[:2]

    sp_colors = {"palm": "#E63946", "mango": "#2A9D8F", "other": "#F4A261"}

    # ── (a) RGB composite ──────────────────────────────────────────────────
    axes[0].imshow(rgb_hw3)
    axes[0].set_title("(a) RGB Composite (0.3 m GSD)", fontsize=10, fontweight="bold")
    axes[0].axis("off")
    # Scale bar: 50 m = 50/gsd_m pixels
    sb_px = 50 / gsd_m
    sb = AnchoredSizeBar(axes[0].transData, sb_px, "50 m",
                         loc="lower right", pad=0.3, color="white",
                         frameon=False, size_vertical=H*0.012,
                         fontproperties=fm.FontProperties(size=8))
    axes[0].add_artist(sb)

    # ── (b) Vegetation Index ───────────────────────────────────────────────
    im1 = axes[1].imshow(vi, cmap="RdYlGn", vmin=-0.2, vmax=0.4)
    plt.colorbar(im1, ax=axes[1], fraction=0.046, pad=0.04,
                 label="Composite VI", orientation="vertical")
    axes[1].set_title("(b) Composite Vegetation Index\n(ExG + GLI + NGRDI)", fontsize=10, fontweight="bold")
    axes[1].axis("off")

    # ── (c) Watershed crown map ────────────────────────────────────────────
    crown_vis = np.zeros((H, W, 4), dtype=np.float32)
    crown_vis[:, :, 3] = 0  # alpha
    lbl_max = labels.max() if labels is not None else 0
    if lbl_max > 0:
        from matplotlib.colors import hsv_to_rgb
        for lbl in range(1, min(lbl_max + 1, 500)):
            mask = (labels == lbl)
            if not mask.any():
                continue
            col = hsv_to_rgb([(lbl * 0.618033) % 1.0, 0.75, 0.85])
            crown_vis[mask, :3] = col
            crown_vis[mask,  3] = 0.65
    axes[2].imshow(rgb_hw3)
    axes[2].imshow(crown_vis)
    axes[2].set_title(f"(c) Watershed Crown Delineation\n({len(crowns):,} crowns)", fontsize=10, fontweight="bold")
    axes[2].axis("off")

    # ── (d) Species map ────────────────────────────────────────────────────
    axes[3].imshow(rgb_hw3, alpha=0.45)
    for c in crowns[::max(1, len(crowns)//3000)]:
        gr = int(c.get("global_row", c.get("centroid_r", 0)))
        gc = int(c.get("global_col", c.get("centroid_c", 0)))
        col = sp_colors.get(c.get("species", "other"), "#999999")
        sz  = max(0.5, min(3.0, c["area_m2"] / 25.0))
        axes[3].plot(gc, gr, ".", color=col, ms=sz, alpha=0.8)
    patches = [mpatches.Patch(color=v, label=k.capitalize()) for k, v in sp_colors.items()]
    axes[3].legend(handles=patches, loc="upper right", fontsize=8, framealpha=0.9)
    sp_counts = report.get("species_counts", {})
    axes[3].set_title(
        f"(d) Species Classification (RF)\n"
        f"Palm={sp_counts.get('palm',0):,}  Mango={sp_counts.get('mango',0):,}  Other={sp_counts.get('other',0):,}",
        fontsize=10, fontweight="bold",
    )
    axes[3].axis("off")

    # ── (e) Carbon density map ─────────────────────────────────────────────
    cmap_c = plt.cm.YlOrRd
    cmap_c.set_under("white")
    vmax_c = np.percentile(carbon_grid[carbon_grid > 0], 95) if carbon_grid.max() > 0 else 5.0
    im4 = axes[4].imshow(carbon_grid, cmap=cmap_c, vmin=0.01, vmax=vmax_c,
                         interpolation="nearest")
    plt.colorbar(im4, ax=axes[4], fraction=0.046, pad=0.04, label="MgC ha⁻¹")
    axes[4].set_title("(e) Carbon Density Map\n(25 m grid, allometric + IPCC CF=0.47)", fontsize=10, fontweight="bold")
    axes[4].axis("off")

    # ── (f) Summary statistics table ───────────────────────────────────────
    axes[5].axis("off")
    mc_sp = report.get("by_species", {})
    acc   = report.get("accuracy", {})
    dens  = acc.get("detection_density", {})
    csd   = acc.get("crown_size_distribution", {})
    area_stats = csd.get("area_m2", {})
    table_data = [
        ["Parameter", "Value", "Unit"],
        ["Study site", "GKVK Bengaluru, Karnataka", ""],
        ["Imagery", "ESRI World Imagery, zoom-19", ""],
        ["GSD (native)", f"{gsd_m:.2f}", "m px⁻¹"],
        ["Area mapped", f"{report.get('area_ha', '—'):.1f}", "ha"],
        ["Trees detected", f"{report.get('total_trees', 0):,}", ""],
        ["Density", f"{dens.get('density_trees_ha', 0):.0f}", "trees ha⁻¹"],
        ["Crown area (mean±SD)", f"{area_stats.get('mean', 0):.1f} ± {area_stats.get('std', 0):.1f}", "m²"],
        ["Total AGB", f"{report.get('total_agb_Mg', 0):.1f}", "Mg"],
        ["Total carbon", f"{report.get('total_carbon_MgC', 0):.1f}", "MgC"],
        ["C density (mean)", f"{report.get('carbon_density_mean_MgC_ha', 0):.1f}", "MgC ha⁻¹"],
        ["CO₂ equivalent", f"{report.get('total_co2e_Mg', 0):.1f}", "Mg CO₂e"],
    ]
    for sp, res in mc_sp.items():
        table_data.append([
            f"  {sp.capitalize()} carbon",
            f"{res['total_carbon_MgC']:.1f} [{res['ci_lower_MgC']:.1f}–{res['ci_upper_MgC']:.1f}]",
            "MgC (95% CI)",
        ])

    tbl = axes[5].table(
        cellText=[[r[0], r[1], r[2]] for r in table_data[1:]],
        colLabels=table_data[0],
        cellLoc="center", loc="upper center",
        bbox=[0, 0, 1, 1],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(7.5)
    for (row, col), cell in tbl.get_celld().items():
        if row == 0:
            cell.set_facecolor("#2C3E50")
            cell.set_text_props(color="white", fontweight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#EAF0F6")
    axes[5].set_title("(f) Quantitative Summary", fontsize=10, fontweight="bold")

    fig.suptitle(
        "Individual Tree Carbon Stock Estimation — Gandhi Krishi Vigyana Kendra, Bengaluru\n"
        "Sub-0.3 m VHR Imagery | Li et al. (2012) Watershed | Jucker et al. (2017) Allometry | IPCC (2006) Carbon Conversion",
        fontsize=11, fontweight="bold", y=0.98,
    )
    ensure_dir(out_path.parent)
    plt.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    logger.info(f"  Figure saved (300 DPI): {out_path}")


# ═══════════════════════════════════════════════════════════════════════════
# Stage 12 — GeoJSON crown export
# ═══════════════════════════════════════════════════════════════════════════

def export_geojson(crowns: list, transform_list: list, epsg: int, out_path: Path):
    """
    Export crown centroids as a GeoJSON FeatureCollection.
    Each feature carries all crown properties as attributes.
    """
    from rasterio.transform import Affine
    T = Affine(*transform_list[:6])
    features = []
    for c in crowns:
        gr = float(c.get("global_row", c.get("centroid_r", 0)))
        gc = float(c.get("global_col", c.get("centroid_c", 0)))
        x  = T.c + gc * T.a
        y  = T.f + gr * T.e
        feat = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(x, 2), round(y, 2)]},
            "properties": {
                "id":          c.get("id", c.get("label")),
                "species":     c.get("species", "other"),
                "area_m2":     round(c["area_m2"], 2),
                "diameter_m":  round(c["diameter_m"], 2),
                "circularity": round(c.get("circularity", 0), 3),
                "solidity":    round(c.get("solidity", 1), 3),
                "elongation":  round(c.get("elongation", 1), 3),
                "agb_kg":      round(c.get("agb_kg", 0), 2),
                "carbon_MgC":  round(c.get("carbon_MgC", 0), 4),
            },
        }
        features.append(feat)

    geojson = {
        "type": "FeatureCollection",
        "crs": {"type": "name", "properties": {"name": f"urn:ogc:def:crs:EPSG::{epsg}"}},
        "features": features,
    }
    ensure_dir(out_path.parent)
    import json
    with open(out_path, "w") as f:
        json.dump(geojson, f, indent=None, separators=(",", ":"))
    logger.info(f"  GeoJSON: {out_path} ({len(features)} features)")


# ═══════════════════════════════════════════════════════════════════════════
# Main orchestrator
# ═══════════════════════════════════════════════════════════════════════════

def main():
    ap = argparse.ArgumentParser(description="ISPRS-quality GKVK pipeline")
    ap.add_argument("--config", default="configs/gkvk_config.yaml")
    ap.add_argument("--device", default="cpu")
    args = ap.parse_args()

    with open(ROOT / args.config) as f:
        cfg = yaml.safe_load(f)

    out     = cfg["output"]
    tile_dir = ROOT / out["imagery_dir"]  / "tiles"
    mask_dir = ROOT / out["masks_dir"]
    rep_dir  = ROOT / out["reports_dir"]
    map_dir  = ROOT / out["maps_dir"]
    fig_dir  = ROOT / out["figures_dir"]
    for d in [rep_dir, map_dir, fig_dir]:
        ensure_dir(d)

    meta_path = tile_dir / "tile_meta.json"
    if not meta_path.exists():
        logger.error("Tile metadata missing. Run acquire + prepare scripts first.")
        sys.exit(1)

    tile_meta = load_json(meta_path)
    gsd_m    = float(tile_meta.get("gsd_m", cfg["site"]["pixel_size_m"]))
    epsg     = int(tile_meta.get("epsg", cfg["site"]["epsg"]))
    T_list   = tile_meta["transform"]     # 6 Affine coefficients
    n_tiles  = len(tile_meta["tiles"])

    logger.info(f"GSD={gsd_m:.3f}m  EPSG={epsg}  {n_tiles} tiles")
    logger.info(f"Resolution check: {'OK <=0.3m' if gsd_m <= 0.31 else 'WARNING >0.3m'}")

    # ── Load full image arrays ─────────────────────────────────────────────
    rgb_path  = mask_dir / "rgb.npy"
    vmask_path = mask_dir / "vegetation_mask.npy"
    if not rgb_path.exists():
        logger.error("rgb.npy missing. Run prepare_gkvk_data.py first.")
        sys.exit(1)

    t0 = time.time()
    rgb   = np.load(rgb_path)                  # (3, H, W) uint8
    vmask = np.load(vmask_path) if vmask_path.exists() else np.ones(rgb.shape[1:], np.uint8)
    H, W  = rgb.shape[1], rgb.shape[2]

    # Stage 0: Radiometric preprocessing
    logger.info("Stage 0: Radiometric preprocessing (DOS-1 + CLAHE)")
    rgb = preprocess(rgb, gsd_m)

    # Stage 1: VI
    logger.info("Stage 1: Composite vegetation index")
    vi_full = compute_vi(rgb)
    np.save(mask_dir / "vi_composite.npy", vi_full)

    # ── Process per tile ──────────────────────────────────────────────────
    logger.info("Stages 2–4: Tree-top detection + watershed (tile-wise)")
    from rasterio.transform import Affine
    T_aff = Affine(*T_list[:6])

    all_crowns = []
    all_labels_parts = []   # for assembling full label map
    full_labels = np.zeros((H, W), dtype=np.int32)
    offset = 0

    for ti in tile_meta["tiles"]:
        i   = ti["idx"]
        r0, c0, r1, c1 = ti["row_off"], ti["col_off"], ti["row_end"], ti["col_end"]
        arr = np.load(tile_dir / f"tile_{i:04d}.npy")  # (4, 512, 512)
        tile_rgb  = arr[:3]
        tile_vi   = vi_full[r0:r1, c0:c1]
        tile_mask = vmask[r0:r1, c0:c1]

        # Stage 2–4
        crowns_t = process_tile(tile_rgb, tile_mask, gsd_m, cfg)
        if not crowns_t:
            continue

        for crown in crowns_t:
            cr, cc = crown["centroid_r"], crown["centroid_c"]
            gr, gc = r0 + cr, c0 + cc
            # World coordinates
            x = T_aff.c + gc * T_aff.a
            y = T_aff.f + gr * T_aff.e
            crown["id"]         = len(all_crowns)
            crown["tile_idx"]   = i
            crown["global_row"] = float(gr)
            crown["global_col"] = float(gc)
            crown["x_m"]        = float(x)
            crown["y_m"]        = float(y)
            all_crowns.append(crown)

        if (i + 1) % 20 == 0:
            logger.info(f"  Tile {i+1}/{n_tiles} | crowns so far: {len(all_crowns):,}")

    logger.info(f"Total crowns after detection: {len(all_crowns):,}")

    # Crown NMS deduplication — remove duplicate detections from 50% tile overlap
    logger.info("NMS deduplication (cross-tile centroid NMS, 50% tile overlap)")
    all_crowns = _nms_dedup_crowns(
        all_crowns, gsd_m,
        dedup_m=float(cfg["crown_detection"].get("nms_dedup_m", 4.0)),
    )
    logger.info(f"Crowns after NMS deduplication: {len(all_crowns):,}")

    # Stage 5-6: Species classification
    logger.info("Stages 5–6: Texture feature extraction + RF species classifier")
    model = classify_species(all_crowns, rgb)

    feats_all = []
    for c in all_crowns:
        # bbox_rc is stored in TILE-LOCAL coordinates (set inside process_tile,
        # before the per-tile global offset is known). It must be translated to
        # global coordinates before indexing the global `rgb` mosaic array below
        # — indexing it directly (as this loop did previously) samples an
        # essentially unrelated patch of the mosaic for any crown not near the
        # image origin. Derive the tile offset the same way
        # extract_multimodal_features.py does: global_row/col minus the crown's
        # tile-local centroid recovers the tile's (row_off, col_off).
        r0b, c0b, r1b, c1b = c["bbox_rc"]
        tile_r0 = int(c.get("global_row", c.get("centroid_r", 0))) - int(c.get("centroid_r", 0))
        tile_c0 = int(c.get("global_col", c.get("centroid_c", 0))) - int(c.get("centroid_c", 0))
        gr0b, gc0b = r0b + tile_r0, c0b + tile_c0
        gr1b, gc1b = r1b + tile_r0, c1b + tile_c0
        patch = rgb[:, max(0,gr0b):min(H,gr1b+1), max(0,gc0b):min(W,gc1b+1)]
        if patch.size == 0:
            feats_all.append(None)
            continue
        R, G, B = patch[0]/255.0, patch[1]/255.0, patch[2]/255.0
        c["exg_mean"] = float((2*G - R - B).mean())
        feats_all.append(extract_crown_features(patch, c))

    if model and model.trained:
        valid_idx = [i for i, f in enumerate(feats_all) if f is not None]
        feat_mat  = np.stack([feats_all[i] for i in valid_idx])
        sp_preds  = model.predict(feat_mat)
        for idx, sp in zip(valid_idx, sp_preds):
            all_crowns[idx]["species"] = sp
        # Fill missing with pseudo-label
        for i in [j for j, f in enumerate(feats_all) if f is None]:
            all_crowns[i]["species"] = model.pseudo_label(all_crowns[i])
    else:
        for c in all_crowns:
            c["species"] = CrownSpeciesClassifier().pseudo_label(c)
    logger.info(f"  Species assigned to {len(all_crowns):,} crowns")

    # Stage 7: Allometric biomass
    logger.info("Stage 7: Allometric biomass (Jucker et al. 2017)")
    for c in all_crowns:
        agb_kg = allometric_biomass(c["area_m2"], c["species"])
        c["agb_kg"] = float(agb_kg)
        p = SPECIES_ALLOMETRY.get(c["species"], SPECIES_ALLOMETRY["other"])
        c["carbon_MgC"] = float(agb_kg * (1 + p.bgb_ratio) * p.cf / 1000.0)

    # Stage 8: MC uncertainty
    logger.info("Stage 8: Monte Carlo uncertainty propagation (N=10 000)")
    mc_results = mc_uncertainty(all_crowns, cfg)

    # Carbon totals
    total_agb_Mg = sum(c["agb_kg"] for c in all_crowns) / 1000.0
    total_C_MgC  = sum(c["carbon_MgC"] for c in all_crowns)
    total_co2e   = total_C_MgC * (44 / 12)
    sp_counts    = {}
    sp_agb       = {}
    for c in all_crowns:
        sp_counts[c["species"]] = sp_counts.get(c["species"], 0) + 1
        sp_agb[c["species"]]    = sp_agb.get(c["species"], 0.0) + c["agb_kg"]

    # Stage 9: Carbon density GeoTIFF
    logger.info("Stage 9: Carbon density map (GeoTIFF, 25 m grid)")
    area_ha = (H * gsd_m * W * gsd_m) / 10_000.0
    carbon_grid = build_carbon_geotiff(
        all_crowns, cfg, (H, W), gsd_m, T_aff, epsg,
        map_dir / "carbon_density_gkvk.tif",
    )
    np.save(map_dir / "carbon_density_gkvk.npy", carbon_grid)

    c_dens_mean = float(carbon_grid[carbon_grid > 0.01].mean()) if carbon_grid.max() > 0 else 0.0
    c_dens_max  = float(carbon_grid.max())

    # Stage 10: Accuracy assessment
    logger.info("Stage 10: Accuracy assessment")
    acc = full_accuracy_report(
        all_crowns, area_ha, sp_counts, c_dens_mean,
        carbon_ref_range=tuple(cfg["carbon"]["reference_range_MgC_ha"]),
        # Ramachandra et al. (2017) Indian Forester 143(4):307-320: Bengaluru
        # city-wide average (19.95 trees/ha) to IISc Bengaluru campus, the
        # closest real, field-validated analog to GKVK (127.06 trees/ha).
        # See src/evaluation/crown_accuracy.py:detection_density docstring.
        density_ref_range=(19.95, 127.06),
    )

    # Build full report
    report = {
        "site":               cfg["site"]["name"],
        "imagery":            "ESRI World Imagery zoom-19",
        "gsd_m":              float(gsd_m),
        "epsg":               epsg,
        "area_ha":            float(area_ha),
        "total_trees":        int(len(all_crowns)),
        "total_agb_Mg":       float(total_agb_Mg),
        "total_carbon_MgC":   float(total_C_MgC),
        "total_co2e_Mg":      float(total_co2e),
        "carbon_density_mean_MgC_ha": float(c_dens_mean),
        "carbon_density_max_MgC_ha":  float(c_dens_max),
        "by_species":         mc_results,
        "species_counts":     {k: int(v) for k, v in sp_counts.items()},
        "species_agb_kg":     {k: round(v, 1) for k, v in sp_agb.items()},
        "accuracy":           acc,
        "allometry_reference": "Jucker et al. (2017) Global Change Biology 23(4):1427-1438",
        "ipcc_cf_reference":   "IPCC (2006) GL vol.4 ch.4 Table 4.3",
        "detection_algorithm": "Li et al. (2012) PE&RS 78(1):75-84 (local-maxima watershed)",
    }
    save_json(report, rep_dir / "gkvk_isprs_report.json")
    save_json(all_crowns, rep_dir / "gkvk_crowns_isprs.json")

    # Stage 11: Publication figure
    logger.info("Stage 11: Publication-quality figure (300 DPI)")
    publication_figure(
        rgb, vi_full, full_labels, carbon_grid,
        all_crowns, report, gsd_m,
        fig_dir / "gkvk_isprs_results.png",
    )

    # Stage 12: GeoJSON
    logger.info("Stage 12: GeoJSON crown export")
    export_geojson(all_crowns, T_list, epsg, rep_dir / "gkvk_crowns_isprs.geojson")

    elapsed = time.time() - t0

    # ── Final console summary ──────────────────────────────────────────────
    dens_info = acc["detection_density"]
    csd_info  = acc["crown_size_distribution"].get("area_m2", {})
    sep = "=" * 70
    print(sep)
    print("GKVK BENGALURU -- ISPRS Q1 RESULTS")
    print(sep)
    print(f"Imagery   : ESRI World Imagery  GSD={gsd_m:.2f} m  EPSG:{epsg}")
    print(f"Area      : {area_ha:.2f} ha")
    print(f"TREE DETECTION  (Li et al. 2012 watershed)")
    print(f"  Total crowns  : {len(all_crowns):,}")
    print(f"  Density       : {dens_info['density_trees_ha']:.0f} trees/ha  ({dens_info['note']})")
    print(f"  Crown area    : {csd_info.get('mean',0):.1f} +/- {csd_info.get('std',0):.1f} m2  (mean +/- SD)")
    print("SPECIES COMPOSITION  (RF classifier, texture + geometry)")
    for sp, cnt in sp_counts.items():
        pct = 100*cnt/max(len(all_crowns),1)
        agb_sp = sp_agb.get(sp, 0)/1000
        print(f"  {sp:10s} : {cnt:5,} ({pct:.1f}%)   AGB={agb_sp:.1f} Mg")
    mc_sp = mc_results
    print("CARBON STOCK  (Jucker 2017 allometry + IPCC CF=0.47)")
    print(f"  Total AGB     : {total_agb_Mg:.2f} Mg dry weight")
    print(f"  Total carbon  : {total_C_MgC:.2f} MgC")
    for sp, v in mc_sp.items():
        ci_str = f"[{v['ci_lower_MgC']:.2f}-{v['ci_upper_MgC']:.2f}]"
        print(f"    {sp:8s} : {v['total_carbon_MgC']:.2f} MgC  95% CI {ci_str}  CV={v['cv_pct']:.0f}%")
    carb_plaus = acc["carbon_plausibility"]
    ref_lo = carb_plaus['reference_range_MgC_ha'][0]
    ref_hi = carb_plaus['reference_range_MgC_ha'][1]
    print(f"  CO2 equiv.    : {total_co2e:.2f} Mg CO2e")
    print(f"  C density     : {c_dens_mean:.1f} MgC/ha  (mean, 25m grid)")
    print(f"  IPCC ref.     : {ref_lo}-{ref_hi} MgC/ha  within={carb_plaus['within_reference']}")
    print("OUTPUTS")
    print("  outputs/gkvk/reports/gkvk_isprs_report.json")
    print("  outputs/gkvk/reports/gkvk_crowns_isprs.geojson")
    print("  outputs/gkvk/maps/carbon_density_gkvk.tif  (GeoTIFF)")
    print("  outputs/gkvk/figures/gkvk_isprs_results.png  (300 DPI)")
    print(f"  Time elapsed  : {elapsed:.0f}s")
    print(sep)


if __name__ == "__main__":
    main()
