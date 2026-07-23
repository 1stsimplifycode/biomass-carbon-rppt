"""
Generate the 7 manuscript figures. All data-driven panels use real, previously
computed values (outputs/gkvk/reports/extended_diagnostics.json,
robustness_checks.json, neon_external_validation.json) or freshly regenerated
real out-of-fold predictions using the same protocol (Ridge, 5-fold KFold,
shuffle=True, seed=42) already reported in Table II. No synthetic or illustrative
data values are plotted; only Figures 1 and 2 are schematic (workflow/taxonomy
diagrams), and they are labeled as such — they do not plot any numeric data.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.evaluation.leakage_metrics import fit_allometric_baseline

OUT = Path("outputs/paper_figures")
OUT.mkdir(parents=True, exist_ok=True)

SUBMISSION_OUT = Path("outputs/submission/iforest/figures")
SUBMISSION_OUT.mkdir(parents=True, exist_ok=True)


def savefig_submission(fig, png_path):
    """Save the manuscript-repo PNG (existing behaviour) plus a vector PDF in
    outputs/submission/iforest/figures/ for the actual iForest submission,
    which prefers EPS/PDF for diagrams over PNG (Authors Guidelines,
    https://iforest.sisef.org/users/?id=authors)."""
    fig.savefig(png_path)
    fig.savefig(SUBMISSION_OUT / (Path(png_path).stem + ".pdf"))

plt.rcParams.update({
    # iForest figure spec (Authors Guidelines, https://iforest.sisef.org/users/?id=authors):
    # sans-serif labels, no gridlines, >=300 dpi, closely cropped, >=18 cm width (all
    # figsize widths below are >=8 in = 20.3 cm).
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

FEATURE_GROUPS_V3 = {
    "gabor_all":     list(range(9, 21)),
    "vi_ensemble":   list(range(35, 51)),
    "vi_no_exg":     list(range(35, 50)),
    "json_exg":      [50],
    "geometry":      list(range(21, 29)),
    "spectral_only": list(range(0, 21)) + list(range(29, 51)),
    "full":          list(range(0, 51)),
}
FEATURE_NAMES_V3 = (
    [f"cs_{i}" for i in range(9)] +
    ["gabor_0_21px", "gabor_0_3px", "gabor_0_8px",
     "gabor_135_21px", "gabor_135_3px", "gabor_135_8px",
     "gabor_45_21px", "gabor_45_3px", "gabor_45_8px",
     "gabor_90_21px", "gabor_90_3px", "gabor_90_8px"] +
    ["geom_area", "geom_circ", "geom_diam", "geom_elong",
     "geom_axis1", "geom_axis2", "geom_perim", "geom_solid"] +
    [f"rgb_{i}" for i in range(6)] +
    [f"vi_{i}" for i in range(14)] +
    ["vi_extra", "json_exg_mean"]
)


def load_extended():
    with open("outputs/gkvk/reports/extended_diagnostics.json") as f:
        return json.load(f)


def load_neon():
    with open("outputs/gkvk/reports/neon_external_validation.json") as f:
        return json.load(f)


def load_gkvk_raw():
    data = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = data["X"].astype(float)
    agb_kg = data["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json") as f:
        crowns = json.load(f)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    return X, agb_kg, area_m2, diam_m


# ── Figure 1: RPPT workflow diagram (schematic) ─────────────────────────────
def fig1_workflow():
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.axis("off")
    boxes = [
        (0.03, "Crown geometry\n(area, diameter)"),
        (0.22, "Allometric\nequation\n(e.g. Jucker 2017)"),
        (0.41, "AGB label\nlog(AGB)"),
        (0.62, "OLS log-log\nregression on\ngeometry"),
        (0.81, "Allometric\nresiduals ε"),
    ]
    y = 0.62
    for x, label in boxes:
        ax.add_patch(FancyBboxPatch((x, y), 0.15, 0.18, boxstyle="round,pad=0.01",
                                     fc="#dbe4f0", ec="#2c3e50", lw=1.2))
        ax.text(x + 0.075, y + 0.09, label, ha="center", va="center", fontsize=8.5)
    for (x0, _), (x1, _) in zip(boxes[:-1], boxes[1:]):
        ax.annotate("", xy=(x1, y + 0.09), xytext=(x0 + 0.15, y + 0.09),
                     arrowprops=dict(arrowstyle="->", lw=1.3, color="#2c3e50"))

    fbox_x = 0.03
    ax.add_patch(FancyBboxPatch((fbox_x, 0.20), 0.15, 0.18, boxstyle="round,pad=0.01",
                                 fc="#f0e0d0", ec="#8a4b08", lw=1.2))
    ax.text(fbox_x + 0.075, 0.29, "Feature group F\n(e.g. Gabor,\nVI ensemble)", ha="center",
            va="center", fontsize=8.5)
    for target_x, label, ycoord in [(0.41, "Model$_{raw}$: F → log(AGB)\n→ R²$_{raw}$", 0.20),
                                     (0.81, "Model$_{resid}$: F → ε\n→ R²$_{resid}$", 0.20)]:
        ax.add_patch(FancyBboxPatch((target_x, ycoord), 0.15, 0.18, boxstyle="round,pad=0.01",
                                     fc="#f0e0d0", ec="#8a4b08", lw=1.2))
        ax.text(target_x + 0.075, ycoord + 0.09, label, ha="center", va="center", fontsize=8)
        ax.annotate("", xy=(target_x + 0.02, ycoord + 0.18), xytext=(fbox_x + 0.13, 0.29),
                     arrowprops=dict(arrowstyle="->", lw=1.1, color="#8a4b08",
                                      connectionstyle="arc3,rad=0.15"))

    ax.add_patch(FancyBboxPatch((0.35, 0.02), 0.3, 0.13, boxstyle="round,pad=0.01",
                                 fc="#e8d5e8", ec="#5c1a5c", lw=1.4))
    ax.text(0.5, 0.085, "LSI = 1 − max(R²$_{resid}$,0) / max(R²$_{raw}$,ε)",
            ha="center", va="center", fontsize=9, fontweight="bold")
    ax.annotate("", xy=(0.44, 0.15), xytext=(0.44, 0.20),
                arrowprops=dict(arrowstyle="->", lw=1.1, color="#5c1a5c"))
    ax.annotate("", xy=(0.56, 0.15), xytext=(0.85, 0.20),
                arrowprops=dict(arrowstyle="->", lw=1.1, color="#5c1a5c"))

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.9)
    ax.set_title("Figure 1. RPPT workflow (schematic — illustrates the real protocol\n"
                  "defined in Section IV-A/B; not a data plot)", fontsize=10)
    savefig_submission(fig, OUT / "fig1_rppt_workflow.png")
    plt.close(fig)


# ── Figure 2: Leakage taxonomy diagram (schematic) ──────────────────────────
def fig2_taxonomy():
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.axis("off")
    ax.text(0.5, 0.95, "Taxonomy of Leakage in Remote Sensing Models (Section III-A)",
            ha="center", fontsize=11, fontweight="bold")

    center = (0.5, 0.55)
    ax.add_patch(mpatches.Circle(center, 0.16, fc="#fdf3d0", ec="#8a6d08", lw=1.5))
    ax.text(*center, "Target leakage\n(general)\n[category 2]", ha="center", va="center",
            fontsize=8.5)

    satellites = [
        (0.5, 0.85, "Spatial leakage\n[category 1]\n(train/test split)", "#dbe4f0", "#2c3e50"),
        (0.20, 0.62, "Allometric leakage\n[category 3]\n→ RPPT (this paper)", "#d7f0db", "#0e6b1f"),
        (0.20, 0.30, "Annotation leakage\n[category 4]\n→ subgroup exclusion\n(this paper, Sec. V-E)",
         "#f0d7d7", "#8a0e0e"),
        (0.80, 0.30, "Shortcut learning\n[category 5]\n(learned model\nrepresentation)", "#e8d5e8",
         "#5c1a5c"),
    ]
    for x, y, label, fc, ec in satellites:
        ax.add_patch(FancyBboxPatch((x - 0.14, y - 0.09), 0.28, 0.18, boxstyle="round,pad=0.01",
                                     fc=fc, ec=ec, lw=1.3))
        ax.text(x, y, label, ha="center", va="center", fontsize=8)
        ax.annotate("", xy=(x + 0.11 * np.sign(center[0] - x + 1e-9), y),
                     xytext=center, arrowprops=dict(arrowstyle="->", lw=1.0, color="gray",
                                                      connectionstyle="arc3,rad=0.1"))

    ax.text(0.5, 0.05,
            "Allometric and annotation leakage (green, red) are named subtypes of general\n"
            "target leakage (center). Spatial leakage and shortcut learning (blue, purple)\n"
            "act on a different channel (the split / the learned model) and are complementary,\n"
            "not substitutable — this paper tests all three tested categories (1, 3, 4) together.",
            ha="center", va="center", fontsize=8.2, style="italic")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    savefig_submission(fig, OUT / "fig2_leakage_taxonomy.png")
    plt.close(fig)


# ── Figure 3: raw vs residual prediction scatterplots (REAL data) ──────────
def fig3_scatter():
    X, agb_kg, area_m2, diam_m = load_gkvk_raw()
    log_agb = np.log1p(agb_kg)
    allom_resid, _ = fit_allometric_baseline(area_m2, agb_kg, diam_m)

    fig, axes = plt.subplots(2, 2, figsize=(9, 8))
    groups = {"gabor_all": "Gabor (all scales)", "vi_ensemble": "VI ensemble"}
    kf = KFold(n_splits=5, shuffle=True, random_state=42)
    for col, (gname, gtitle) in enumerate(groups.items()):
        Xg = X[:, FEATURE_GROUPS_V3[gname]]
        model = Pipeline([("s", StandardScaler()), ("r", Ridge(alpha=1.0))])
        pred_raw = cross_val_predict(model, Xg, log_agb, cv=kf)
        pred_resid = cross_val_predict(model, Xg, allom_resid, cv=kf)

        ax = axes[0, col]
        ax.scatter(log_agb, pred_raw, s=3, alpha=0.15, color="#2c3e50")
        lims = [log_agb.min(), log_agb.max()]
        ax.plot(lims, lims, "r--", lw=1, label="1:1")
        r2 = 1 - np.sum((log_agb - pred_raw) ** 2) / np.sum((log_agb - log_agb.mean()) ** 2)
        ax.set_title(f"{gtitle}: raw AGB\nR²={r2:.3f} (Ridge, out-of-fold)")
        ax.set_xlabel("True log(AGB)")
        ax.set_ylabel("Predicted log(AGB)")
        ax.legend(fontsize=7)

        ax = axes[1, col]
        ax.scatter(allom_resid, pred_resid, s=3, alpha=0.15, color="#8a4b08")
        lims = [allom_resid.min(), allom_resid.max()]
        ax.plot(lims, lims, "r--", lw=1, label="1:1")
        r2r = 1 - np.sum((allom_resid - pred_resid) ** 2) / np.sum((allom_resid - allom_resid.mean()) ** 2)
        ax.set_title(f"{gtitle}: allometric residual\nR²={r2r:.3f} (Ridge, out-of-fold)")
        ax.set_xlabel("True residual ε")
        ax.set_ylabel("Predicted residual ε")
        ax.legend(fontsize=7)

    fig.suptitle("Figure 3. Real out-of-fold predictions: raw AGB collapses to noise on\n"
                  "residuals for Gabor but not for VI ensemble (n=10,483, 5-fold CV)", y=1.01)
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig3_raw_vs_residual_scatter.png")
    plt.close(fig)


# ── Figure 4: LSI comparison across models/groups with 95% CI (REAL) ───────
def fig4_lsi_comparison():
    d = load_extended()
    groups = ["gabor_all", "vi_ensemble", "vi_no_exg", "json_exg", "geometry",
              "spectral_only", "full"]
    models = ["ridge", "elasticnet", "rf", "xgboost", "lightgbm"]
    colors = {"ridge": "#2c3e50", "elasticnet": "#5b7fa6", "rf": "#0e6b1f",
              "xgboost": "#8a6d08", "lightgbm": "#8a0e0e"}

    fig, ax = plt.subplots(figsize=(11, 5.5))
    n_groups = len(groups)
    n_models = len(models)
    width = 0.15
    x = np.arange(n_groups)
    for i, m in enumerate(models):
        lsis, lo, hi = [], [], []
        for g in groups:
            entry = d["multi_model_benchmark"].get(g, {}).get(m)
            if entry is None:
                lsis.append(np.nan); lo.append(0); hi.append(0)
                continue
            lsi = entry["lsi"]
            ci = entry["lsi_ci95"]
            lsis.append(np.clip(lsi, -3, 3))
            lo.append(np.clip(lsi, -3, 3) - np.clip(ci[0], -3, 3))
            hi.append(np.clip(ci[1], -3, 3) - np.clip(lsi, -3, 3))
        ax.bar(x + i * width, lsis, width, yerr=[np.abs(lo), np.abs(hi)],
               label=m, color=colors[m], capsize=2, error_kw={"linewidth": 0.8})
    ax.axhline(0, color="black", lw=0.8)
    ax.axhline(1, color="gray", lw=0.6, ls=":")
    ax.set_xticks(x + width * (n_models - 1) / 2)
    ax.set_xticklabels(groups, rotation=20, ha="right")
    ax.set_ylabel("LSI (clipped to [-3, 3] for display; json_exg's true\nCI is far wider — see Table II)")
    ax.set_title("Figure 4. LSI by feature group and model, with 95% bootstrap CI\n"
                  "(real data, n=10,483; note VI-ensemble sign flip between linear and tree models)")
    ax.legend(ncol=5, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig4_lsi_comparison.png")
    plt.close(fig)


# ── Figure 5: cross-site (NEON) validation plot (REAL) ──────────────────────
def load_reforestree():
    with open("outputs/gkvk/reports/reforestree_real_validation.json") as f:
        return json.load(f)


def fig5_cross_site():
    neon = load_neon()
    rt = load_reforestree()
    labels = ["GKVK\n(area, Jucker AGB,\nsame-measurement label)\nn=10,483",
              "NEON all sites\n(diam, D²H structural,\nindependent label)\nn=6,937",
              "NEON GUAN\n(diam, Chave AGB,\nindependent label)\nn=71",
              "ReforesTree\n(UAV bbox area, field AGB,\nindependent label)\nn=2,621"]
    values = [0.9964,
              neon["structural_tautology_all_sites"]["r2_log_crown_diam_vs_log_D2H"],
              neon["agb_tautology_guan_tropical"]["r2_log_crown_diam_vs_log_chave_agb"],
              rt["main_test"]["r2_log_bbox_area_vs_log_AGB"]]
    colors = ["#2c3e50", "#0e6b1f", "#8a6d08", "#8a0e0e"]

    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    bars = ax.bar(labels, values, color=colors, width=0.6)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.02, f"{v:.4f}", ha="center", fontsize=9)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("R² (log crown-size measure vs. log AGB label)")
    ax.set_title("Figure 5. Cross-site allometric tautology across three independent real\n"
                  "datasets: R² collapses when the label is not constructed from the\n"
                  "tested measurement (GKVK vs. NEON/ReforesTree), and further depends on\n"
                  "measurement quality (NEON field calipers vs. ReforesTree UAV detection)")
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig5_cross_site_validation.png")
    plt.close(fig)


# ── Figure 6: allometric baseline decomposition (REAL) ──────────────────────
def fig6_baseline_decomposition():
    X, agb_kg, area_m2, diam_m = load_gkvk_raw()
    log_agb = np.log1p(agb_kg)
    log_area = np.log1p(area_m2)
    allom_resid, allom_r2 = fit_allometric_baseline(area_m2, agb_kg, diam_m)
    fitted = log_agb - allom_resid

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    ax = axes[0]
    ax.scatter(log_area, log_agb, s=3, alpha=0.12, color="#2c3e50", label="Observed")
    order = np.argsort(log_area)
    ax.plot(log_area[order], fitted[order], color="#c0392b", lw=1.5,
            label=f"OLS log-log fit (R²={allom_r2:.4f})")
    ax.set_xlabel("log(crown area + 1)")
    ax.set_ylabel("log(AGB + 1)")
    ax.set_title("(a) AGB label is near-deterministic\nin crown area (GKVK, n=10,483)")
    ax.legend(fontsize=8)

    ax = axes[1]
    ax.hist(allom_resid, bins=80, color="#8a4b08", alpha=0.85)
    ax.axvline(0, color="black", lw=1)
    ax.set_xlabel("Allometric residual ε (log-units)")
    ax.set_ylabel("Count")
    ax.set_title(f"(b) Residual distribution: σ={allom_resid.std():.4f} log-units\n"
                 f"(the genuine, non-geometric AGB signal RPPT targets)")

    fig.suptitle("Figure 6. Allometric baseline decomposition (real data)", y=1.03)
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig6_allometric_baseline_decomposition.png")
    plt.close(fig)


# ── Figure 7: feature-space proxy map (REAL per-feature PDS/RBIS) ──────────
def fig7_proxy_map():
    with open("outputs/gkvk/reports/leakage_diagnostics_rf.json") as f:
        diag = json.load(f)

    group_feature_idx = {
        "gabor_3px":    [10, 13, 16, 19],
        "gabor_8px":    [11, 14, 17, 20],
        "gabor_21px":   [9, 12, 15, 18],
        "vi_ensemble":  list(range(35, 51)),
        "geometry":     list(range(21, 29)),
        "rgb_colour":   list(range(29, 35)),
        "colour_space": list(range(0, 9)),
    }
    color_map = {
        "gabor_3px": "#2c3e50", "gabor_8px": "#5b7fa6", "gabor_21px": "#8ec6e6",
        "vi_ensemble": "#0e6b1f", "geometry": "#8a6d08", "rgb_colour": "#c0392b",
        "colour_space": "#5c1a5c",
    }

    fig, ax = plt.subplots(figsize=(8, 6.5))
    for gname, idxs in group_feature_idx.items():
        if gname not in diag["groups"]:
            continue
        per_feat = diag["groups"][gname]["per_feature"]
        pds_vals, rbis_vals = [], []
        for fkey in sorted(per_feat.keys()):
            pds = per_feat[fkey]["pds"]
            rbis = per_feat[fkey]["rbis"]
            if pds is None or (isinstance(pds, float) and np.isnan(pds)):
                continue
            pds_vals.append(np.clip(pds, 0, 2))
            rbis_vals.append(rbis)
        label = gname if gname == "json_exg" else gname
        ax.scatter(pds_vals, rbis_vals, label=gname, color=color_map.get(gname, "gray"),
                   s=45, alpha=0.85, edgecolor="white", linewidth=0.5)

    # json_exg_mean plotted separately (full-sample values from Table III)
    ax.scatter([0.000], [0.243], color="#e74c3c", s=140, marker="*",
               label="json_exg_mean (full sample — see mango-exclusion, Sec. V-E)",
               edgecolor="black", linewidth=0.6, zorder=5)

    ax.axvline(0.80, color="gray", ls="--", lw=0.8, label="PDS=0.80 (proxy-flag threshold)")
    ax.set_xlabel("PDS (Proxy Dependence Score) — clipped to [0, 2]")
    ax.set_ylabel("RBIS (Residual Biological Information Score)")
    ax.set_title("Figure 7. Feature-space proxy map: real per-feature PDS/RBIS\n"
                 "(n=10,483; Gabor features cluster at high-PDS/zero-RBIS;\n"
                 "json_exg_mean's apparent outlier position reverses under mango exclusion)")
    ax.legend(fontsize=7, loc="upper right")
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig7_feature_space_proxy_map.png")
    plt.close(fig)


# ── Figure 8: GKVK vs ReforesTree Gabor generalization test (REAL, 2 sites) ─
def load_reforestree_gabor():
    with open("outputs/gkvk/reports/reforestree_gabor_validation.json") as f:
        return json.load(f)


def load_reforestree_gabor_site2():
    with open("outputs/gkvk/reports/reforestree_gabor_validation_site2.json") as f:
        return json.load(f)


def fig8_gabor_generalization():
    rt1 = load_reforestree_gabor()
    rt2 = load_reforestree_gabor_site2()
    same1 = rt1["gabor_rppt"]["same_pixel_kernels_3_8_21px"]
    crm1 = rt1["gabor_rppt"]["crown_relative_matched_kernels_18_49_128px"]
    same2 = rt2["gabor_rppt"]["same_pixel_kernels_3_8_21px"]
    crm2_key = [k for k in rt2["gabor_rppt"] if k.startswith("crown_relative")][0]
    crm2 = rt2["gabor_rppt"][crm2_key]

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    ax = axes[0]
    labels = ["GKVK\n(Ridge, n=10,483)",
              "Site 1\nsame-px (n=100)", "Site 1\ncrown-rel (n=100)",
              "Site 2\nsame-px (n=82)", "Site 2\ncrown-rel (n=82)"]
    r2_raw = [0.2221, same1["r2_raw"], crm1["r2_raw"], same2["r2_raw"], crm2["r2_raw"]]
    r2_resid = [-0.0009, same1["r2_resid"], crm1["r2_resid"], same2["r2_resid"], crm2["r2_resid"]]
    x = np.arange(5)
    width = 0.35
    b1 = ax.bar(x - width / 2, r2_raw, width, label="R²_raw", color="#2c3e50")
    b2 = ax.bar(x + width / 2, r2_resid, width, label="R²_resid", color="#8a4b08")
    for b in list(b1) + list(b2):
        v = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, v + (0.01 if v >= 0 else -0.03),
                f"{v:.3f}", ha="center", fontsize=7)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7)
    ax.set_ylabel("R²")
    ax.set_title("(a) Gabor R²: GKVK vs. two independent real ReforesTree sites\n"
                  "(all four ReforesTree R² are negative — no detectable\n"
                  "signal at either site; LSI is undefined there, not 1.0)")
    ax.legend(fontsize=8)

    ax = axes[1]
    cats = ["Crown density\n(trees/ha)", "Median crown\ndiameter (m)"]
    gkvk_vals = [57.5, 10.0]
    rt1_vals = [rt1["additional_analyses"]["crown_density_per_ha"], 2.4]
    rt2_vals = [None, rt2["meta"]["median_crown_diameter_m"]]
    x2 = np.arange(2)
    w3 = 0.25
    ax.bar(x2 - w3, gkvk_vals, w3, label="GKVK", color="#2c3e50")
    ax.bar(x2, rt1_vals, w3, label="ReforesTree Site 1", color="#0e6b1f")
    ax.bar(x2 + w3, [0 if v is None else v for v in rt2_vals], w3,
           label="ReforesTree Site 2", color="#5a9e6f")
    for i, g in enumerate(gkvk_vals):
        ax.text(i - w3, g + 8, f"{g:.1f}", ha="center", fontsize=7)
    for i, r in enumerate(rt1_vals):
        ax.text(i, r + 8, f"{r:.1f}", ha="center", fontsize=7)
    for i, r in enumerate(rt2_vals):
        if r is not None:
            ax.text(i + w3, r + 8, f"{r:.1f}", ha="center", fontsize=7)
    ax.set_xticks(x2)
    ax.set_xticklabels(cats, fontsize=9)
    ax.set_title("(b) Real crown-structure differences between sites\n"
                  "(ReforesTree crowns are smaller — young agroforestry\n"
                  "crops, not mature campus trees; density not computed for Site 2)")
    ax.legend(fontsize=7)

    fig.suptitle("Figure 8. Real Gabor-proxy generalization test at two independent ReforesTree sites", y=1.03)
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig8_gabor_generalization.png")
    plt.close(fig)


# ── Figure 9: VI-ensemble LSI under three annotation-leakage corrections (REAL) ──
def load_full_sweep():
    with open("outputs/gkvk/reports/annotation_leakage_full_sweep.json") as f:
        return json.load(f)


def load_baseline_spec():
    with open("outputs/gkvk/reports/baseline_specification_check.json") as f:
        return json.load(f)


def load_real_jucker():
    with open("outputs/gkvk/reports/real_jucker_sensitivity_check.json") as f:
        return json.load(f)


def fig9_vi_ensemble_corrections():
    sweep = load_full_sweep()
    bspec = load_baseline_spec()
    rjuck = load_real_jucker()

    models = ["ridge", "elasticnet", "rf", "xgboost", "lightgbm"]
    labels = {"ridge": "Ridge", "elasticnet": "Elastic Net", "rf": "Random Forest",
              "xgboost": "XGBoost", "lightgbm": "LightGBM"}
    colors = {"ridge": "#2c3e50", "elasticnet": "#5b7fa6", "rf": "#0e6b1f",
              "xgboost": "#8a6d08", "lightgbm": "#8a0e0e"}

    def bar_panel(ax, values, cis, title):
        x = np.arange(len(models))
        vals = [values.get(m, np.nan) for m in models]
        lo = [values.get(m, 0) - cis.get(m, [values.get(m, 0)] * 2)[0] if m in values else 0 for m in models]
        hi = [cis.get(m, [values.get(m, 0)] * 2)[1] - values.get(m, 0) if m in values else 0 for m in models]
        bar_colors = [colors[m] for m in models]
        ax.bar(x, vals, color=bar_colors, width=0.6,
               yerr=[np.abs(lo), np.abs(hi)], capsize=3, error_kw={"linewidth": 0.8})
        ax.axhline(0, color="black", lw=0.8)
        ax.axhline(1, color="gray", lw=0.6, ls=":")
        ax.set_xticks(x)
        ax.set_xticklabels([labels[m] for m in models], rotation=20, ha="right", fontsize=8)
        ax.set_ylim(-1.2, 1.15)
        ax.set_title(title, fontsize=9)

    fig, axes = plt.subplots(2, 2, figsize=(9.5, 8.5))

    # (a) full sample, area+diameter baseline
    vals_a = {m: sweep["group_level"]["full_sample"][m]["lsi"] for m in models if m in sweep["group_level"]["full_sample"]}
    cis_a = {m: sweep["group_level"]["full_sample"][m]["lsi_ci95"] for m in vals_a}
    bar_panel(axes[0, 0], vals_a, cis_a, "(a) Full sample, area+diameter baseline")

    # (b) non-mango subgroup, same baseline
    vals_b = {m: sweep["group_level"]["non_mango_subgroup"][m]["lsi"] for m in models if m in sweep["group_level"]["non_mango_subgroup"]}
    cis_b = {m: sweep["group_level"]["non_mango_subgroup"][m]["lsi_ci95"] for m in vals_b}
    bar_panel(axes[0, 1], vals_b, cis_b, "(b) Non-mango subgroup, area+diameter baseline")

    # (c) full sample, per-species-fit baseline
    vals_c, cis_c = {}, {}
    for m in models:
        entry = bspec["groups"]["vi_ensemble_15"].get(m, {}).get("per_species_fit")
        if entry is not None:
            vals_c[m] = entry["lsi"]
            cis_c[m] = entry["lsi_ci95"]
    bar_panel(axes[1, 0], vals_c, cis_c, "(c) Full sample, per-species-fitted baseline")

    # (d) full sample, real Jucker (2017) label (Ridge + RF only — see Methods)
    vals_d, cis_d = {}, {}
    for m in ["ridge", "rf"]:
        entry = rjuck["real_jucker"]["vi_ensemble_15"].get(m, {}).get("full_sample")
        if entry is not None:
            vals_d[m] = entry["lsi"]
            cis_d[m] = [entry["lsi"], entry["lsi"]]  # no bootstrap CI computed for this sensitivity check
    bar_panel(axes[1, 1], vals_d, cis_d, "(d) Full sample, real Jucker et al. (2017) label\n(Ridge + Random Forest only; see Methods)")
    axes[1, 1].set_xlim(-0.7, 4.7)

    fig.suptitle("Figure 9. Vegetation-index ensemble LSI under three independent corrections\n"
                  "for the mango-labeling annotation-leakage channel (real data, n=10,483)", y=1.0)
    fig.tight_layout()
    savefig_submission(fig, OUT / "fig9_vi_ensemble_corrections.png")
    plt.close(fig)


if __name__ == "__main__":
    fig1_workflow()
    print("fig1 done")
    fig2_taxonomy()
    print("fig2 done")
    fig3_scatter()
    print("fig3 done")
    fig4_lsi_comparison()
    print("fig4 done")
    fig5_cross_site()
    print("fig5 done")
    fig6_baseline_decomposition()
    print("fig6 done")
    fig7_proxy_map()
    print("fig7 done")
    fig8_gabor_generalization()
    print("fig8 done")
    fig9_vi_ensemble_corrections()
    print("fig9 done")
    print(f"\nAll figures saved to {OUT}/")
