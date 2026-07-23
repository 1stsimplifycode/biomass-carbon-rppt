"""
Three summary figures, parameterized versions of
scripts/generate_paper_figures.py's fig3_scatter / fig6_baseline_decomposition
/ fig7_proxy_map patterns -- the three that compute directly from
compute_diagnostic_table()'s output + the allometric-baseline residual with
no bootstrap/permutation/multi-model/multi-site dependency, and so are fast
enough for an on-demand plugin run (see core/VENDORED_FROM.md).

fig4 (multi-model bootstrap bars), fig5/fig8 (cross-site comparison), and
fig9 (multi-correction sweep) are deliberately NOT reproduced here -- they
need data this plugin does not have (other sites, other models, bootstrap
resamples) and are out of scope for a single on-demand run.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def baseline_decomposition_figure(
    log_area: np.ndarray,
    log_agb: np.ndarray,
    allom_resid: np.ndarray,
    allom_r2: float,
    out_path: Path,
) -> None:
    fitted = log_agb - allom_resid
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))

    ax = axes[0]
    ax.scatter(log_area, log_agb, s=4, alpha=0.25, color="#2c3e50", label="crowns")
    order = np.argsort(log_area)
    ax.plot(log_area[order], fitted[order], color="#c0392b", lw=1.5,
            label=f"OLS log-log fit (R2={allom_r2:.3f})")
    ax.set_xlabel("log(crown area + 1)")
    ax.set_ylabel("log(AGB + 1)")
    ax.set_title("(a) Allometric baseline")
    ax.legend(fontsize=8)

    ax = axes[1]
    ax.hist(allom_resid, bins=min(60, max(10, len(allom_resid) // 20)), color="#8a4b08", alpha=0.85)
    ax.axvline(0, color="black", lw=1)
    ax.set_xlabel("Allometric residual (log-units)")
    ax.set_ylabel("Count")
    ax.set_title(f"(b) Residual distribution (sd={allom_resid.std():.3f})")

    fig.suptitle("Allometric baseline decomposition", y=1.02)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def raw_vs_residual_scatter_figure(
    log_agb: np.ndarray,
    pred_raw: np.ndarray,
    allom_resid: np.ndarray,
    pred_resid: np.ndarray,
    group_name: str,
    r2_raw: float,
    r2_resid: float,
    out_path: Path,
) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(8, 4))

    ax = axes[0]
    ax.scatter(log_agb, pred_raw, s=4, alpha=0.25, color="#2c3e50")
    lims = [float(log_agb.min()), float(log_agb.max())]
    ax.plot(lims, lims, "r--", lw=1, label="1:1")
    ax.set_xlabel("True log(AGB)")
    ax.set_ylabel("Predicted log(AGB)")
    ax.set_title(f"(a) {group_name}: raw AGB (R2={r2_raw:.3f})")
    ax.legend(fontsize=7)

    ax = axes[1]
    ax.scatter(allom_resid, pred_resid, s=4, alpha=0.25, color="#8a4b08")
    lims = [float(allom_resid.min()), float(allom_resid.max())]
    ax.plot(lims, lims, "r--", lw=1, label="1:1")
    ax.set_xlabel("True allometric residual")
    ax.set_ylabel("Predicted allometric residual")
    ax.set_title(f"(b) {group_name}: residual (R2={r2_resid:.3f})")
    ax.legend(fontsize=7)

    fig.suptitle(f"Out-of-fold predictions: {group_name}", y=1.02)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def proxy_map_figure(diag_groups: Dict, out_path: Path, highlight_group: Optional[str] = None) -> None:
    fig, ax = plt.subplots(figsize=(6.5, 5.5))
    colors = plt.cm.tab10(np.linspace(0, 1, max(len(diag_groups), 1)))
    for (gname, gdiag), color in zip(diag_groups.items(), colors):
        per_feat = gdiag.get("per_feature", {})
        pds_vals, rbis_vals = [], []
        for fkey in sorted(per_feat.keys()):
            pds = per_feat[fkey]["pds"]
            rbis = per_feat[fkey]["rbis"]
            if pds is None or (isinstance(pds, float) and np.isnan(pds)):
                continue
            pds_vals.append(np.clip(pds, 0, 2))
            rbis_vals.append(rbis)
        if not pds_vals:
            continue
        marker = "*" if gname == highlight_group else "o"
        size = 110 if gname == highlight_group else 40
        ax.scatter(pds_vals, rbis_vals, label=gname, color=color, s=size,
                   alpha=0.85, edgecolor="white", linewidth=0.5, marker=marker)

    ax.axvline(0.80, color="gray", ls="--", lw=0.8, label="PDS=0.80 (proxy-flag threshold)")
    ax.set_xlabel("PDS (Proxy Dependence Score, clipped to [0, 2])")
    ax.set_ylabel("RBIS (Residual Biological Information Score)")
    ax.set_title("Feature-space proxy map")
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)
