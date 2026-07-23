"""
Coefficient-provenance robustness check (Priority 3 follow-up).

src/carbon/conversion.py's SPECIES_ALLOMETRY coefficients (used by
run_gkvk_isprs.py to generate every AGB label in this study) are NOT the real
Jucker et al. (2017) equation -- they are back-solved from hand-specified
per-species (crown_area, AGB) anchor points whose cited literature basis is
partly already-confirmed-misattributed (Singh et al. 2010) and partly
unverifiable (Pandey & Chaudhry 2008). See coefficient_audit.md.

This script tests whether the manuscript's core qualitative conclusions
(allometric R2 near 1, Gabor collapsing to a proxy, VI-ensemble's "genuine"
signal collapsing once mango crowns are excluded) survive if AGB is instead
computed with the REAL, single, global Jucker (2017) crown-area equation
already implemented elsewhere in this codebase
(src/validation/field_validation.py: compute_agb_jucker_crown, a=-1.803,
b=0.976), applied uniformly with no species split.

Uses Ridge and Random Forest only (not all 5 models) to keep this tractable
alongside the two other sweeps already running.
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.evaluation.leakage_metrics import (
    fit_allometric_baseline,
    leakage_sensitivity_index,
    residual_biological_information_score,
)
from src.validation.field_validation import compute_agb_jucker_crown

RANDOM_STATE = 42
GABOR_IDX = list(range(9, 21))
VI15_IDX = list(range(35, 50))


def r2_score_np(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / (ss_tot + 1e-12)


def get_model(name, seed=RANDOM_STATE):
    if name == "ridge":
        return Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])
    if name == "rf":
        return RandomForestRegressor(n_estimators=200, random_state=seed, n_jobs=-1)
    raise ValueError(name)


def oof(model_name, X, y, cv_folds=5, seed=RANDOM_STATE):
    model = get_model(model_name, seed)
    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=seed)
    return cross_val_predict(model, X, y, cv=kf, n_jobs=1)


def main():
    t0 = time.time()
    d = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = d["X"].astype(float)
    feat_names = list(d["feature_names"])
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json", encoding="utf-8") as f:
        crowns = json.load(f)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    species = np.array([c["species"] for c in crowns])
    agb_original = np.array([c["agb_kg"] for c in crowns], dtype=float)

    # Recompute AGB with the REAL, single, global Jucker (2017) crown-area equation
    agb_real_jucker = np.array([compute_agb_jucker_crown(a) for a in area_m2], dtype=float)

    print(f"n={len(area_m2)}")
    print(f"Original (SPECIES_ALLOMETRY) AGB: mean={agb_original.mean():.2f} kg, "
          f"total={agb_original.sum()/1000:.1f} Mg")
    print(f"Real Jucker (2017) AGB:           mean={agb_real_jucker.mean():.2f} kg, "
          f"total={agb_real_jucker.sum()/1000:.1f} Mg")
    print(f"Correlation between the two label definitions: "
          f"r={np.corrcoef(np.log1p(agb_original), np.log1p(agb_real_jucker))[0,1]:.4f}")

    result = {"meta": {"n": int(len(area_m2))}, "labels": {}, "gabor": {}, "vi_ensemble_15": {}}
    result["labels"]["original_species_allometry"] = {
        "mean_kg": round(float(agb_original.mean()), 2), "total_Mg": round(float(agb_original.sum()/1000), 1),
    }
    result["labels"]["real_jucker_2017"] = {
        "mean_kg": round(float(agb_real_jucker.mean()), 2), "total_Mg": round(float(agb_real_jucker.sum()/1000), 1),
        "correlation_log_scale": round(float(np.corrcoef(np.log1p(agb_original), np.log1p(agb_real_jucker))[0, 1]), 4),
    }

    non_mango = species != "mango"

    for label_name, agb in [("original", agb_original), ("real_jucker", agb_real_jucker)]:
        print(f"\n=== Label definition: {label_name} ===")
        resid, r2_baseline = fit_allometric_baseline(area_m2, agb, diam_m)
        resid_nm, r2_baseline_nm = fit_allometric_baseline(area_m2[non_mango], agb[non_mango], diam_m[non_mango])
        log_agb = np.log1p(agb)
        log_agb_nm = np.log1p(agb[non_mango])
        print(f"allometric baseline R2 = {r2_baseline:.4f}  (non-mango: {r2_baseline_nm:.4f})")

        entry = {"allometric_r2": round(float(r2_baseline), 4),
                 "allometric_r2_non_mango": round(float(r2_baseline_nm), 4),
                 "models": {}}

        for gname, idxs in [("gabor", GABOR_IDX), ("vi_ensemble_15", VI15_IDX)]:
            Xg = X[:, idxs]
            Xg_nm = X[non_mango][:, idxs]
            for mname in ["ridge", "rf"]:
                pred_raw = oof(mname, Xg, log_agb)
                pred_resid = oof(mname, Xg, resid)
                r2_raw = r2_score_np(log_agb, pred_raw)
                r2_resid = r2_score_np(resid, pred_resid)
                lsi = leakage_sensitivity_index(r2_raw, r2_resid)

                pred_raw_nm = oof(mname, Xg_nm, log_agb_nm)
                pred_resid_nm = oof(mname, Xg_nm, resid_nm)
                r2_raw_nm = r2_score_np(log_agb_nm, pred_raw_nm)
                r2_resid_nm = r2_score_np(resid_nm, pred_resid_nm)
                lsi_nm = leakage_sensitivity_index(r2_raw_nm, r2_resid_nm)

                key = f"{gname}_{mname}"
                entry.setdefault(gname, {})[mname] = {
                    "full_sample":   {"r2_raw": round(float(r2_raw), 4), "r2_resid": round(float(r2_resid), 4), "lsi": round(float(lsi), 4)},
                    "non_mango":     {"r2_raw": round(float(r2_raw_nm), 4), "r2_resid": round(float(r2_resid_nm), 4), "lsi": round(float(lsi_nm), 4)},
                }
                print(f"  [{time.time()-t0:6.0f}s] {gname:15s} [{mname:5s}] "
                      f"full: R2_raw={r2_raw:.4f} R2_resid={r2_resid:.4f} LSI={lsi:.4f}  |  "
                      f"non-mango: R2_raw={r2_raw_nm:.4f} R2_resid={r2_resid_nm:.4f} LSI={lsi_nm:.4f}")

        result[label_name] = entry

    out_path = Path("outputs/gkvk/reports/real_jucker_sensitivity_check.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
