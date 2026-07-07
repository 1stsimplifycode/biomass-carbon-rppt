"""
Bootstrap confidence intervals for PDS and RBIS (feature-level metrics), completing
the uncertainty quantification requested for all four diagnostic metrics (LSI and GRI
already have bootstrap CIs in extended_diagnostics.json). Real data only, n=10,483.
"""
import json
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.evaluation.leakage_metrics import (
    fit_allometric_baseline, proxy_dependence_score, residual_biological_information_score,
)

RANDOM_STATE = 42
N_BOOT = 2000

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

HEADLINE_FEATURES = {
    "gabor_0_21px": 9,
    "gabor_90_21px": 18,
    "geom_area": 21,
    "json_exg_mean": 50,
}


def main():
    data = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = data["X"].astype(float)
    agb_kg = data["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json") as f:
        crowns = json.load(f)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)

    log_agb = np.log1p(agb_kg)
    log_area = np.log1p(area_m2)
    allom_resid, _ = fit_allometric_baseline(area_m2, agb_kg, diam_m)

    n = len(agb_kg)
    rng = np.random.default_rng(RANDOM_STATE)
    result = {}

    for fname, idx in HEADLINE_FEATURES.items():
        feat = X[:, idx]
        pds_point = proxy_dependence_score(feat, log_area, log_agb)
        rbis_point = residual_biological_information_score(feat, allom_resid)

        boot_pds, boot_rbis = np.empty(N_BOOT), np.empty(N_BOOT)
        for b in range(N_BOOT):
            bidx = rng.integers(0, n, n)
            boot_pds[b] = proxy_dependence_score(feat[bidx], log_area[bidx], log_agb[bidx])
            boot_rbis[b] = residual_biological_information_score(feat[bidx], allom_resid[bidx])

        boot_pds = boot_pds[np.isfinite(boot_pds)]
        result[fname] = {
            "pds": round(float(pds_point), 4),
            "pds_ci95": [round(float(np.percentile(boot_pds, 2.5)), 4),
                         round(float(np.percentile(boot_pds, 97.5)), 4)],
            "rbis": round(float(rbis_point), 4),
            "rbis_ci95": [round(float(np.percentile(boot_rbis, 2.5)), 4),
                          round(float(np.percentile(boot_rbis, 97.5)), 4)],
        }

    out = {"meta": {"n_boot": N_BOOT, "n_samples": int(n), "random_state": RANDOM_STATE},
           "features": result}
    out_path = Path("outputs/gkvk/reports/feature_level_uncertainty.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
