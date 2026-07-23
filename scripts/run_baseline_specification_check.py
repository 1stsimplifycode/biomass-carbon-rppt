"""
Baseline-specification robustness check, written in response to an external
peer review (Priority 2: "evaluate additive species baseline, per-species
fitted baseline, species x geometry interactions... determine whether the
Gabor finding remains stable under all reasonable baseline specifications").

Tests both Gabor (12 features) and the 15-feature vegetation-index ensemble
under four allometric-residual baseline specifications:
  (a) area_diam                        — the manuscript's original baseline
  (b) area_diam_species_additive       — (a) + species dummy intercepts
  (c) per_species_fit                  — separate (a,b) OLS fit per species
  (d) area_diam_species_interaction    — (a) + species dummies + species:log(area)

across Ridge, ElasticNet, Random Forest, XGBoost, LightGBM, with bootstrap CIs.

All computed on real, released data. No synthetic values.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge, ElasticNet
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBRegressor
    XGB_OK = True
except ImportError:
    XGB_OK = False

try:
    from lightgbm import LGBMRegressor
    LGB_OK = True
except ImportError:
    LGB_OK = False

from src.evaluation.leakage_metrics import leakage_sensitivity_index

RANDOM_STATE = 42
GABOR_IDX = list(range(9, 21))
VI15_IDX = list(range(35, 50))


def get_model(name, seed=RANDOM_STATE):
    if name == "ridge":
        return Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])
    if name == "elasticnet":
        return Pipeline([("s", StandardScaler()),
                          ("m", ElasticNet(alpha=0.01, l1_ratio=0.5, max_iter=5000, random_state=seed))])
    if name == "rf":
        return RandomForestRegressor(n_estimators=200, random_state=seed, n_jobs=-1)
    if name == "xgboost":
        if not XGB_OK:
            return None
        return XGBRegressor(n_estimators=200, max_depth=6, learning_rate=0.1,
                             random_state=seed, n_jobs=-1, verbosity=0)
    if name == "lightgbm":
        if not LGB_OK:
            return None
        return LGBMRegressor(n_estimators=200, max_depth=6, random_state=seed, n_jobs=-1, verbosity=-1)
    raise ValueError(name)


def r2_score_np(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / (ss_tot + 1e-12)


def oof_predictions(model_name, X, y, cv_folds, seed=RANDOM_STATE):
    model = get_model(model_name, seed)
    if model is None:
        return None
    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=seed)
    return cross_val_predict(model, X, y, cv=kf, n_jobs=1)


def bootstrap_r2_ci(y_true, y_pred, n_boot=1000, seed=RANDOM_STATE):
    rng = np.random.default_rng(seed)
    n = len(y_true)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        boot[b] = r2_score_np(y_true[idx], y_pred[idx])
    return float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def bootstrap_lsi_ci(y_raw, pred_raw, y_resid, pred_resid, n_boot=1000, seed=RANDOM_STATE):
    rng = np.random.default_rng(seed)
    n = len(y_raw)
    boot = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        r2r = r2_score_np(y_raw[idx], pred_raw[idx])
        r2e = r2_score_np(y_resid[idx], pred_resid[idx])
        boot[b] = leakage_sensitivity_index(r2r, r2e)
    return float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def species_onehot(species, classes=("other", "mango", "palm")):
    return np.column_stack([(species == c).astype(float) for c in classes])


def fit_baseline_variant(variant, area_m2, agb_kg, diam_m, species):
    log_agb = np.log1p(agb_kg)
    log_area = np.log1p(area_m2)
    log_diam = np.log1p(diam_m)

    def ols_resid(Xd, y):
        Xd1 = np.column_stack([np.ones(len(y)), Xd])
        coef, _, _, _ = np.linalg.lstsq(Xd1, y, rcond=None)
        yhat = Xd1 @ coef
        resid = y - yhat
        ss_res = float(np.sum(resid ** 2))
        ss_tot = float(np.sum((y - y.mean()) ** 2))
        return resid, 1.0 - ss_res / (ss_tot + 1e-12)

    if variant == "area_diam":
        Xd = np.column_stack([log_area, log_diam])
        return ols_resid(Xd, log_agb)

    if variant == "area_diam_species_additive":
        sp_oh = species_onehot(species)[:, 1:]
        Xd = np.column_stack([log_area, log_diam, sp_oh])
        return ols_resid(Xd, log_agb)

    if variant == "per_species_fit":
        resid = np.empty_like(log_agb)
        for c in np.unique(species):
            m = species == c
            Xd = np.column_stack([log_area[m], log_diam[m]])
            r, _ = ols_resid(Xd, log_agb[m])
            resid[m] = r
        ss_res = float(np.sum(resid ** 2))
        ss_tot = float(np.sum((log_agb - log_agb.mean()) ** 2))
        return resid, 1.0 - ss_res / (ss_tot + 1e-12)

    if variant == "area_diam_species_interaction":
        sp_oh = species_onehot(species)[:, 1:]
        inter = sp_oh * log_area[:, None]
        Xd = np.column_stack([log_area, log_diam, sp_oh, inter])
        return ols_resid(Xd, log_agb)

    raise ValueError(variant)


def load_data():
    d = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = d["X"].astype(float)
    agb_kg = d["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json", encoding="utf-8") as f:
        crowns = json.load(f)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    species = np.array([c["species"] for c in crowns])
    return X, agb_kg, area_m2, diam_m, species


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--output", default="outputs/gkvk/reports/baseline_specification_check.json")
    ap.add_argument("--cv", type=int, default=5)
    args = ap.parse_args()
    n_boot = 100 if args.quick else 1000
    models_list = ["ridge", "elasticnet", "rf"] + (["xgboost"] if XGB_OK else []) + (["lightgbm"] if LGB_OK else [])

    t0 = time.time()
    X, agb_kg, area_m2, diam_m, species = load_data()
    log_agb = np.log1p(agb_kg)
    print(f"n={len(agb_kg)} models={models_list}")

    variants = ["area_diam", "area_diam_species_additive", "per_species_fit",
                "area_diam_species_interaction"]
    baselines = {}
    result = {"meta": {"n_samples": int(len(agb_kg)), "n_boot": n_boot, "models": models_list},
              "baseline_r2": {}, "groups": {"gabor": {}, "vi_ensemble_15": {}}}
    for v in variants:
        resid, r2 = fit_baseline_variant(v, area_m2, agb_kg, diam_m, species)
        baselines[v] = resid
        result["baseline_r2"][v] = round(float(r2), 5)
        print(f"baseline[{v}] R2={r2:.5f}")

    for gname, idxs in [("gabor", GABOR_IDX), ("vi_ensemble_15", VI15_IDX)]:
        Xg = X[:, idxs]
        pred_raw_cache = {}
        for mname in models_list:
            result["groups"][gname][mname] = {}
            if mname not in pred_raw_cache:
                pred_raw_cache[mname] = oof_predictions(mname, Xg, log_agb, args.cv)
            pred_raw = pred_raw_cache[mname]
            if pred_raw is None:
                continue
            r2_raw = r2_score_np(log_agb, pred_raw)
            lo_r, hi_r = bootstrap_r2_ci(log_agb, pred_raw, n_boot=n_boot)
            for v in variants:
                pred_resid = oof_predictions(mname, Xg, baselines[v], args.cv)
                r2_resid = r2_score_np(baselines[v], pred_resid)
                lsi = leakage_sensitivity_index(r2_raw, r2_resid)
                lo_e, hi_e = bootstrap_r2_ci(baselines[v], pred_resid, n_boot=n_boot)
                lo_l, hi_l = bootstrap_lsi_ci(log_agb, pred_raw, baselines[v], pred_resid, n_boot=n_boot)
                result["groups"][gname][mname][v] = {
                    "r2_raw": round(float(r2_raw), 4), "r2_raw_ci95": [round(lo_r, 4), round(hi_r, 4)],
                    "r2_resid": round(float(r2_resid), 4), "r2_resid_ci95": [round(lo_e, 4), round(hi_e, 4)],
                    "lsi": round(float(lsi), 4), "lsi_ci95": [round(lo_l, 4), round(hi_l, 4)],
                }
                print(f"[{time.time()-t0:6.0f}s] {gname:15s} [{mname:10s}] baseline={v:32s} "
                      f"R2_raw={r2_raw:.4f} R2_resid={r2_resid:.4f} LSI={lsi:.4f}")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
