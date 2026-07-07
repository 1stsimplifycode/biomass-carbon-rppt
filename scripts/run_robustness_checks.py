"""
Robustness checks added directly in response to the simulated three-reviewer
critique (REVIEWER_SIMULATION_2026.md, Reviewer 3 major concerns 1-2, Reviewer 2
major concern 3):

  1. Spatially blocked cross-validation: does LSI survive when train/test folds are
     built from disjoint spatial blocks instead of random shuffling? Random KFold
     lets adjacent, spatially autocorrelated crowns leak across folds; this is a
     second, independent leakage channel on top of the allometric one this paper
     studies.
  2. Nonlinear-baseline residualization sensitivity: are RBIS/LSI conclusions
     (especially the json_exg_mean "pure biological signal" claim) stable if the
     allometric baseline is fit with a flexible Random Forest instead of log-log
     OLS? If OLS leaves unmodeled nonlinear geometric structure in its residuals,
     some "biological signal" could actually be residual geometry.
  3. Mango-subgroup exclusion: re-derive the json_exg_mean RBIS/LSI restricted to
     non-mango crowns only, to check whether the finding survives once crowns whose
     species label was partly assigned via an ExG threshold rule are removed
     (removing the annotation-leakage confound noted in Section V-C).

All computed on real data (outputs/gkvk/reports/multimodal_features_v3.npz +
gkvk_crowns_isprs.json, n=10,483). No synthetic values.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_val_predict, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.evaluation.leakage_metrics import (
    fit_allometric_baseline,
    leakage_sensitivity_index,
    residual_biological_information_score,
)

RANDOM_STATE = 42

FEATURE_GROUPS = {
    "gabor_all":   list(range(9, 21)),
    "vi_ensemble": list(range(35, 51)),
    "json_exg":    [50],
}


def r2_score_np(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / (ss_tot + 1e-12)


def load_data():
    data = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = data["X"].astype(float)
    agb_kg = data["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json") as f:
        crowns = json.load(f)
    assert len(crowns) == len(agb_kg)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    x_m = np.array([c["x_m"] for c in crowns], dtype=float)
    y_m = np.array([c["y_m"] for c in crowns], dtype=float)
    species = np.array([c["species"] for c in crowns])
    return X, agb_kg, area_m2, diam_m, x_m, y_m, species


def spatial_blocks(x_m, y_m, n_blocks_per_side=4):
    """Assign each crown to a spatial grid block for GroupKFold (leave-block-out)."""
    x_bins = np.linspace(x_m.min(), x_m.max() + 1e-6, n_blocks_per_side + 1)
    y_bins = np.linspace(y_m.min(), y_m.max() + 1e-6, n_blocks_per_side + 1)
    xi = np.digitize(x_m, x_bins) - 1
    yi = np.digitize(y_m, y_bins) - 1
    block_id = xi * n_blocks_per_side + yi
    return block_id


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default="outputs/gkvk/reports/robustness_checks.json")
    args = ap.parse_args()

    t0 = time.time()
    X, agb_kg, area_m2, diam_m, x_m, y_m, species = load_data()
    log_agb = np.log1p(agb_kg)
    n = len(agb_kg)
    print(f"n={n}")

    result = {"meta": {"n_samples": int(n), "random_state": RANDOM_STATE}}

    # ── 1. Spatial block CV ─────────────────────────────────────────────────
    block_id = spatial_blocks(x_m, y_m, n_blocks_per_side=4)
    n_blocks = len(np.unique(block_id))
    print(f"Spatial blocks: {n_blocks} unique blocks "
          f"(sizes: min={np.bincount(block_id).min()}, max={np.bincount(block_id).max()})")
    allom_resid, allom_r2 = fit_allometric_baseline(area_m2, agb_kg, diam_m)

    result["spatial_block_cv"] = {"n_blocks": int(n_blocks), "groups": {}}
    gkf = GroupKFold(n_splits=min(5, n_blocks))
    for gname, idxs in FEATURE_GROUPS.items():
        Xg = X[:, idxs]
        print(f"[{time.time()-t0:6.0f}s] spatial-block CV: group={gname}")
        for target_name, target in [("raw", log_agb), ("resid", allom_resid)]:
            model = Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])
            pred = cross_val_predict(model, Xg, target, cv=gkf, groups=block_id)
            r2 = r2_score_np(target, pred)
            result["spatial_block_cv"]["groups"].setdefault(gname, {})[f"r2_{target_name}_spatial_cv"] = round(float(r2), 4)
            # also compute matched random-CV r2 for direct comparison
            kf = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
            pred_r = cross_val_predict(model, Xg, target, cv=kf)
            r2r = r2_score_np(target, pred_r)
            result["spatial_block_cv"]["groups"][gname][f"r2_{target_name}_random_cv"] = round(float(r2r), 4)
        rr = result["spatial_block_cv"]["groups"][gname]
        rr["lsi_spatial_cv"] = round(leakage_sensitivity_index(rr["r2_raw_spatial_cv"], rr["r2_resid_spatial_cv"]), 4)
        rr["lsi_random_cv"] = round(leakage_sensitivity_index(rr["r2_raw_random_cv"], rr["r2_resid_random_cv"]), 4)

    # ── 2. Nonlinear allometric baseline (RF) ───────────────────────────────
    print(f"[{time.time()-t0:6.0f}s] fitting nonlinear (RF) allometric baseline")
    geom_X = np.column_stack([np.log1p(area_m2), np.log1p(diam_m)])
    kf = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    rf_baseline = RandomForestRegressor(n_estimators=300, random_state=RANDOM_STATE, n_jobs=-1)
    rf_pred = cross_val_predict(rf_baseline, geom_X, log_agb, cv=kf, n_jobs=1)
    rf_resid = log_agb - rf_pred
    rf_r2 = r2_score_np(log_agb, rf_pred)
    result["nonlinear_baseline"] = {
        "rf_allometric_r2_cv": round(float(rf_r2), 4),
        "ols_allometric_r2": round(float(allom_r2), 4),
        "groups": {},
    }
    for gname, idxs in FEATURE_GROUPS.items():
        Xg = X[:, idxs]
        model = Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])
        pred_raw = cross_val_predict(model, Xg, log_agb, cv=kf)
        pred_resid_rf = cross_val_predict(model, Xg, rf_resid, cv=kf)
        pred_resid_ols = cross_val_predict(model, Xg, allom_resid, cv=kf)
        r2_raw = r2_score_np(log_agb, pred_raw)
        r2_resid_rf = r2_score_np(rf_resid, pred_resid_rf)
        r2_resid_ols = r2_score_np(allom_resid, pred_resid_ols)
        result["nonlinear_baseline"]["groups"][gname] = {
            "r2_raw": round(float(r2_raw), 4),
            "r2_resid_ols_baseline": round(float(r2_resid_ols), 4),
            "r2_resid_rf_baseline": round(float(r2_resid_rf), 4),
            "lsi_ols_baseline": round(leakage_sensitivity_index(r2_raw, r2_resid_ols), 4),
            "lsi_rf_baseline": round(leakage_sensitivity_index(r2_raw, r2_resid_rf), 4),
        }

    # ── 3. Mango-subgroup exclusion (json_exg circularity check) ───────────
    print(f"[{time.time()-t0:6.0f}s] mango-exclusion check")
    non_mango = species != "mango"
    Xj = X[non_mango][:, FEATURE_GROUPS["json_exg"]]
    agb_nm = agb_kg[non_mango]
    log_agb_nm = np.log1p(agb_nm)
    area_nm = area_m2[non_mango]
    diam_nm = diam_m[non_mango]
    resid_nm, r2_nm = fit_allometric_baseline(area_nm, agb_nm, diam_nm)
    kf_nm = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    model = Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])
    pred_raw_nm = cross_val_predict(model, Xj, log_agb_nm, cv=kf_nm)
    pred_resid_nm = cross_val_predict(model, Xj, resid_nm, cv=kf_nm)
    r2_raw_nm = r2_score_np(log_agb_nm, pred_raw_nm)
    r2_resid_nm = r2_score_np(resid_nm, pred_resid_nm)
    rbis_nm = residual_biological_information_score(Xj[:, 0], resid_nm)
    result["mango_exclusion_check"] = {
        "n_excluded_mango": int((~non_mango).sum()),
        "n_remaining": int(non_mango.sum()),
        "allometric_r2_non_mango": round(float(r2_nm), 4),
        "json_exg_r2_raw": round(float(r2_raw_nm), 4),
        "json_exg_r2_resid": round(float(r2_resid_nm), 4),
        "json_exg_lsi": round(leakage_sensitivity_index(r2_raw_nm, r2_resid_nm), 4),
        "json_exg_rbis": round(float(rbis_nm), 4),
        "note": "Compare json_exg_rbis here to the full-sample RBIS=0.243 reported in "
                "Table III. If this remains substantially > 0, the 'genuine biological "
                "signal' claim is not solely an artifact of the mango labeling rule.",
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
