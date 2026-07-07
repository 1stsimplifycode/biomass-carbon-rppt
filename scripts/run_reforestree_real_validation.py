"""
Real ReforesTree external validation — replaces the synthetic comparison removed
earlier in this revision (Section V-G).

Data provenance: Reiersen G. et al. (2022), "ReforesTree: A Dataset for Estimating
Tropical Forest Carbon Stock with Deep Learning and Aerial Imagery," Zenodo record
6813783, CC BY 4.0. We downloaded ONLY the small tabular files (~22 MB total) via
remote partial-zip access (the `remotezip` package reads the ZIP central directory
over HTTP range requests without downloading the full 7.5 GB archive, which includes
UAV orthomosaic TIFFs and a trained DeepForest model checkpoint not needed for this
analysis):
  - mapping/final_dataset.csv (n=4,663): UAV-detected bounding boxes (crown geometry)
    joined to field-measured DBH, height, species group, and AGB/carbon.
  - field_data.csv, annotations/*.csv, wwf_ecuador/Final_Trees/*.shp: supporting files,
    not directly used in this script but retained for provenance/verification.

Design (avoiding the domain-transfer error already flagged for GKVK's Jucker-on-palm
use, Section VI-F item 2): this script does NOT invent or reuse externally-sourced
Jucker (2017) coefficients for ReforesTree (doing so without independently verifying
those coefficients against the published equation would itself be a fabrication risk).
Instead, it tests the RPPT-relevant question directly: does UAV-detected crown
bounding-box area (imagery-derived geometry, analogous to GKVK's crown area) explain
AGB that was NOT constructed from that bounding box (field-measured DBH+height+wood
density, computed by the original ReforesTree authors and provided in the dataset's
own 'AGB' column)? This is the same design as the NEON external validation
(Section V-H) — an independent-label test — but using real UAV bounding-box geometry
instead of NEON's field-measured crown diameter, and is a closer analogue to GKVK's
own Table I test (imagery-derived geometry) than the NEON check was.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd


def r2_ols_loglog(x, y):
    logx = np.log1p(x)
    logy = np.log1p(y)
    X = np.column_stack([np.ones(len(logx)), logx])
    coeffs, _, _, _ = np.linalg.lstsq(X, logy, rcond=None)
    yhat = X @ coeffs
    resid = logy - yhat
    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((logy - logy.mean()) ** 2))
    r2 = 1.0 - ss_res / (ss_tot + 1e-12)
    return float(r2), resid


def bootstrap_ci(x, y, n_boot=2000, seed=42):
    rng = np.random.default_rng(seed)
    n = len(x)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        boot[b], _ = r2_ols_loglog(x[idx], y[idx])
    return float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def main():
    df = pd.read_csv("outputs/reforestree_real/mapping/final_dataset.csv")
    n_total = len(df)

    df["bbox_w"] = df["xmax"] - df["xmin"]
    df["bbox_h"] = df["ymax"] - df["ymin"]
    df["bbox_area_px"] = df["bbox_w"] * df["bbox_h"]

    # Data-quality check performed before filtering (see script docstring / commit notes):
    # AGB for diameter==0 rows has only 19 unique values across 2,042 rows (clearly
    # group-mean imputed for trees without an individual field measurement), while
    # diameter>0 rows have 884 unique AGB values across 2,621 rows with a real
    # diameter-AGB correlation (r=0.24) — consistent with genuine individual field
    # measurements. We therefore filter on diameter>0 as the real-individual-measurement
    # criterion; height is NOT filtered on or used, since it is populated for only 230 of
    # 4,663 rows and is not part of this test's regression.
    valid = df[
        (df["bbox_area_px"] > 0) &
        (df["AGB"] > 0) &
        (df["diameter"] > 0)
    ].copy()

    result = {
        "meta": {
            "data_source": "ReforesTree (Reiersen et al. 2022), Zenodo 6813783, real "
                            "data, tabular files only (~22MB) via remotezip partial access",
            "n_total_dataset": int(n_total),
            "n_valid_after_filtering": int(len(valid)),
            "filter_criteria": "bbox_area>0, AGB>0, diameter>0 (diameter>0 selects "
                                "real individually-measured trees; verified that "
                                "diameter==0 rows have only 19 unique AGB values "
                                "across 2,042 rows, i.e. group-mean imputed, vs. 884 "
                                "unique AGB values across 2,621 diameter>0 rows)",
            "note": "AGB column is the original ReforesTree authors' field-measured "
                    "(DBH+height+species-group based) AGB, NOT constructed from the "
                    "UAV bounding box tested here. No Jucker/Chave coefficients were "
                    "invented or reused in this script.",
        }
    }

    # ── Main test: bbox area (imagery geometry) vs field AGB (independent label) ──
    r2_main, resid_main = r2_ols_loglog(valid["bbox_area_px"].values, valid["AGB"].values)
    ci_lo, ci_hi = bootstrap_ci(valid["bbox_area_px"].values, valid["AGB"].values)
    result["main_test"] = {
        "n": int(len(valid)),
        "r2_log_bbox_area_vs_log_AGB": round(r2_main, 4),
        "r2_ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "comparison_to_gkvk": {
            "gkvk_r2_log_area_vs_log_jucker_agb": 0.9964,
            "reforestree_r2_log_bbox_area_vs_log_field_agb": round(r2_main, 4),
            "note": "GKVK's AGB is constructed directly from crown area (Jucker "
                    "equation) -> near-total tautology. ReforesTree's AGB is NOT "
                    "constructed from the UAV bounding box -> this tests whether "
                    "imagery-derived crown geometry explains independently-labeled "
                    "AGB, the same design logic as the NEON check (Section V-H) but "
                    "with real UAV-detected (not field-measured) crown geometry.",
        },
    }

    # ── Per species-group breakdown (real, matches dataset's own species groups) ──
    result["per_group"] = {}
    for grp, sub in valid.groupby("group"):
        if len(sub) < 20:
            continue
        r2_g, _ = r2_ols_loglog(sub["bbox_area_px"].values, sub["AGB"].values)
        result["per_group"][grp] = {"n": int(len(sub)), "r2": round(r2_g, 4)}

    # ── Cross-check against GKVK-style Gabor-proxy logic is not possible here ──
    result["scope_note"] = (
        "This validates the allometric-tautology premise using real UAV-detected "
        "crown geometry, extending the NEON field-only check (Section V-H). It does "
        "NOT replicate the Gabor-texture RPPT protocol itself, since re-deriving "
        "Gabor texture features would require downloading and processing the full "
        "orthomosaic TIFFs (~850MB+ per site, not attempted given remaining disk "
        "constraints)."
    )

    out_path = Path("outputs/gkvk/reports/reforestree_real_validation.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(json.dumps(result, indent=2, default=str))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
