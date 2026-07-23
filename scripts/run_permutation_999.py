"""
Priority 4 follow-up: the manuscript cites a "999-permutation" significance test
for Gabor's residual R^2 (Results, "Gabor texture is predominantly, but
incompletely, an allometric proxy"), but run_extended_diagnostics.py's saved
output (outputs/gkvk/reports/extended_diagnostics.json) was generated with the
script's default n_perm=199, not 999. This script reruns the same label-
permutation test (same function, same model, same CV scheme) at n_perm=999 for
every group the manuscript cites a permutation p-value for, so the manuscript
number is backed by an output actually generated at that resolution.

Real data only (multimodal_features_v3.npz, n=10,483). No synthetic values.
"""
import json
import time
from pathlib import Path

import numpy as np

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from run_extended_diagnostics import (
    FEATURE_GROUPS_V3, load_data, permutation_test_r2,
)
from src.evaluation.leakage_metrics import fit_allometric_baseline

N_PERM = 999
CV_FOLDS = 5


def main():
    t0 = time.time()
    X, agb_kg, area_m2, diam_m, feat_names = load_data()
    allom_resid, allom_r2 = fit_allometric_baseline(area_m2, agb_kg, diam_m)
    print(f"n={len(agb_kg)}  allometric R2={allom_r2:.4f}")

    groups = ["gabor_all", "vi_ensemble", "vi_no_exg", "json_exg"]
    result = {"meta": {"n_samples": int(len(agb_kg)), "n_permutations": N_PERM,
                        "cv_folds": CV_FOLDS, "model": "ridge",
                        "target": "allometric_residuals"}}

    for gname in groups:
        idx = FEATURE_GROUPS_V3[gname]
        Xg = X[:, idx]
        observed, null_r2, p_value = permutation_test_r2(Xg, allom_resid, CV_FOLDS, N_PERM, model_name="ridge")
        result[gname] = {
            "r2_observed": round(float(observed), 4),
            "null_mean": round(float(null_r2.mean()), 4),
            "null_std": round(float(null_r2.std()), 4),
            "p_value": p_value,
            "n_permutations": N_PERM,
        }
        print(f"[{time.time()-t0:5.0f}s] {gname}: observed={observed:.4f} null_mean={null_r2.mean():.4f} "
              f"null_std={null_r2.std():.4f} p={p_value:.4f}")

    out_path = Path("outputs/gkvk/reports/permutation_999_gabor_vi.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
