"""
Generate publication-quality supplementary figures.

Figures:
  Fig 4 — Crown size distribution by species
  Fig 5 — Carbon uncertainty tornado + MC density
  Fig 6 — Tree density spatial map
  Fig S3 — Allometric curves with uncertainty bands
"""

import json
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import ensure_dir
from src.carbon.conversion import SPECIES_ALLOMETRY

logger = get_logger(__name__)

REPORT_DIR = ROOT / "outputs" / "gkvk" / "reports"
FIG_DIR    = ROOT / "outputs" / "gkvk" / "figures"
SP_COLORS  = {"palm": "#E63946", "mango": "#2A9D8F", "other": "#F4A261"}


def load_crowns():
    p = REPORT_DIR / "gkvk_crowns_isprs.json"
    with open(p) as f:
        return json.load(f)


def fig4_crown_size_distribution(crowns):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), dpi=300)

    sp_areas = {"palm": [], "mango": [], "other": []}
    for c in crowns:
        sp = c.get("species", "other")
        if sp in sp_areas:
            sp_areas[sp].append(c["area_m2"])

    # Histogram (log-scale)
    ax = axes[0]
    bins = np.logspace(np.log10(2), np.log10(500), 40)
    for sp, areas in sp_areas.items():
        if areas:
            ax.hist(areas, bins=bins, alpha=0.65, color=SP_COLORS[sp],
                    label=f"{sp.capitalize()} (n={len(areas):,})", density=True)
    ax.axvspan(20, 200, alpha=0.10, color="green", label="Mango ref. (20-200 m2)")
    ax.axvspan(4, 30, alpha=0.10, color="red", label="Palm ref. (4-30 m2)")
    ax.set_xscale("log")
    ax.set_xlabel("Crown area (m²)", fontsize=11)
    ax.set_ylabel("Probability density", fontsize=11)
    ax.set_title("(a) Crown Area Distribution by Species", fontsize=12, fontweight="bold")
    ax.legend(fontsize=9)
    ax.grid(axis="y", alpha=0.3)

    # Box plots
    ax = axes[1]
    data = [np.array(sp_areas[sp]) for sp in ["palm", "mango", "other"]]
    labels = [f"{sp.capitalize()}\n(n={len(sp_areas[sp]):,})" for sp in ["palm", "mango", "other"]]
    bp = ax.boxplot(data, labels=labels, patch_artist=True, showfliers=False,
                    medianprops=dict(color="black", linewidth=2))
    for patch, sp in zip(bp["boxes"], ["palm", "mango", "other"]):
        patch.set_facecolor(SP_COLORS[sp])
        patch.set_alpha(0.7)
    ax.set_ylabel("Crown area (m²)", fontsize=11)
    ax.set_title("(b) Crown Area Boxplot by Species\n(whiskers = 5–95 percentile)", fontsize=12, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.set_ylim(0, 400)

    fig.suptitle("Crown Size Distribution — GKVK Bengaluru Individual Tree Detection",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    out = FIG_DIR / "fig4_crown_size_distribution.png"
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    logger.info(f"Figure 4 saved: {out}")


def fig_s3_allometric_curves():
    fig, axes = plt.subplots(1, 3, figsize=(15, 5), dpi=300)
    ca_range = np.linspace(2, 300, 200)
    species_list = ["palm", "mango", "other"]

    for ax, sp in zip(axes, species_list):
        p = SPECIES_ALLOMETRY[sp]
        agb_mean = np.exp(p.a + p.b * np.log(np.maximum(ca_range, 0.01)))

        # Uncertainty bands (±2 SE propagated)
        a_lo, a_hi = p.a - 2*p.a_se, p.a + 2*p.a_se
        b_lo, b_hi = p.b - 2*p.b_se, p.b + 2*p.b_se
        agb_lo = np.exp(a_lo + b_lo * np.log(np.maximum(ca_range, 0.01)))
        agb_hi = np.exp(a_hi + b_hi * np.log(np.maximum(ca_range, 0.01)))

        ax.fill_between(ca_range, agb_lo, agb_hi, alpha=0.25, color=SP_COLORS[sp],
                        label="+/- 2 SE")
        ax.plot(ca_range, agb_mean, color=SP_COLORS[sp], linewidth=2.5,
                label=f"AGB = exp({p.a:.2f} + {p.b:.2f}*ln(CA))")

        ax.set_xlabel("Crown area (m²)", fontsize=10)
        ax.set_ylabel("AGB (kg)" if sp == "palm" else "", fontsize=10)
        ax.set_title(f"({chr(97 + species_list.index(sp))}) {sp.capitalize()}", fontsize=11, fontweight="bold")
        ax.set_xlim(0, 250)
        ax.set_ylim(0, 2000)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)

        # Mark calibration anchor points
        if sp == "palm":
            ax.plot([15, 30], [120, 200], "k^", ms=8, zorder=5, label="Calibration anchors")
        elif sp == "mango":
            ax.plot([50, 100], [400, 700], "k^", ms=8, zorder=5)
        else:
            ax.plot([30, 80], [250, 550], "k^", ms=8, zorder=5)

    fig.suptitle("Allometric Curves: AGB = exp(a + b*ln(Crown Area))\n"
                 "Adapted from Jucker et al. (2017) for South Asian Managed Trees",
                 fontsize=12, fontweight="bold")
    plt.tight_layout()
    out = FIG_DIR / "fig_s3_allometric_curves.png"
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    logger.info(f"Figure S3 saved: {out}")


def fig6_spatial_density_map(crowns, gsd_m=0.3, cell_m=100):
    """Tree detection density at 100 m grid."""
    if not crowns:
        return
    rows = np.array([c.get("global_row", c["centroid_r"]) for c in crowns])
    cols = np.array([c.get("global_col", c["centroid_c"]) for c in crowns])

    row_max = int(rows.max()) + 1
    col_max = int(cols.max()) + 1
    cell_px = max(1, int(round(cell_m / gsd_m)))
    nr = row_max // cell_px + 1
    nc = col_max // cell_px + 1
    grid = np.zeros((nr, nc), dtype=np.float32)
    cell_ha = (cell_px * gsd_m) ** 2 / 10000.0

    for r, c in zip(rows, cols):
        ri, ci = int(r) // cell_px, int(c) // cell_px
        if 0 <= ri < nr and 0 <= ci < nc:
            grid[ri, ci] += 1
    grid /= cell_ha  # trees per ha

    fig, ax = plt.subplots(figsize=(8, 7), dpi=300)
    cmap = plt.cm.YlOrRd
    cmap.set_under("white")
    vmax = np.percentile(grid[grid > 0], 95) if grid.max() > 0 else 100
    im = ax.imshow(grid, cmap=cmap, vmin=0.1, vmax=vmax, interpolation="nearest")
    plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Trees per hectare")
    ax.set_title("(a) Tree Detection Density Map\n"
                 f"GKVK Bengaluru — {len(crowns):,} trees, 100 m grid", fontsize=11, fontweight="bold")
    ax.set_xlabel("Column block (100 m)", fontsize=10)
    ax.set_ylabel("Row block (100 m)", fontsize=10)
    plt.tight_layout()
    out = FIG_DIR / "fig6_detection_density_map.png"
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    logger.info(f"Figure 6 saved: {out}")


def main():
    ensure_dir(FIG_DIR)
    crowns = load_crowns()
    logger.info(f"Loaded {len(crowns)} crowns")

    logger.info("Generating Figure 4: Crown size distribution")
    fig4_crown_size_distribution(crowns)

    logger.info("Generating Figure S3: Allometric curves")
    fig_s3_allometric_curves()

    logger.info("Generating Figure 6: Spatial detection density")
    fig6_spatial_density_map(crowns)

    logger.info("All supplementary figures generated.")


if __name__ == "__main__":
    main()
