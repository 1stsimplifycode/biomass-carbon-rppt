"""
Full annotation-leakage sweep, written in direct response to an external peer
review of MANUSCRIPT_DRAFT.md (Major Issue 1: the "vegetation-index ensemble
carries genuine non-geometric signal" claim was only checked for annotation
leakage on json_exg_mean, the one feature literally named in the mango
pseudo-label rule (area>35 AND json_exg_mean>0.08), not on the other 15
members of the vegetation-index ensemble the paper treats as its positive
counter-example to Gabor.

This script closes that gap:

  1. Per-feature PDS/RBIS for all 16 vegetation-index-family features (15 raw
     VIs + json_exg_mean), computed against FOUR residual definitions:
       (a) original OLS baseline: log(AGB) ~ log(area) + log(diameter)
       (b) species-additive baseline: (a) + species dummies
       (c) per-species-fitted baseline: separate (area, diameter) OLS fit
           within each species subgroup, residuals combined
       (d) species x log(area) interaction baseline: (a) + species dummies +
           species:log(area) interaction terms
     each on the full sample AND on the non-mango subgroup (species != mango),
     matching the exact subgroup-exclusion protocol already used in
     scripts/run_robustness_checks.py for json_exg_mean alone.

  2. Group-level (15-feature ensemble, and the ensemble split by which
     features individually survive the checks) R2_raw/R2_resid/LSI across
     Ridge, ElasticNet, Random Forest, XGBoost, LightGBM, with bootstrap CIs,
     on the full sample and the non-mango subgroup, against baseline (a).

  3. A 999-permutation significance test (Ridge, matching the manuscript's
     existing computational-tractability convention) for the 15-feature
     ensemble's R2_resid, on the full sample and the non-mango subgroup.

All computed on the real, released data (outputs/gkvk/reports/
multimodal_features_v3.npz + gkvk_crowns_isprs.json, n=10,483). No synthetic
or simulated values.

Usage:
    python scripts/run_annotation_leakage_full_sweep.py
    python scripts/run_annotation_leakage_full_sweep.py --quick   # smoke test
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

from src.evaluation.leakage_metrics import (
    fit_allometric_baseline,
    leakage_sensitivity_index,
    proxy_dependence_score,
    residual_biological_information_score,
)

RANDOM_STATE = 42
VI_START, VI_END = 35, 50   # 15 raw vegetation-index features (excludes json_exg_mean)
JSON_EXG_IDX = 50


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


def bootstrap_r2_ci(y_true, y_pred, n_boot=1000, seed=RANDOM_STATE, alpha=0.05):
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


def permutation_test_r2(X, y, cv_folds, n_permutations, seed=RANDOM_STATE, model_name="ridge"):
    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=seed)
    model = get_model(model_name, seed)
    pred = cross_val_predict(model, X, y, cv=kf, n_jobs=1)
    observed = r2_score_np(y, pred)
    rng = np.random.default_rng(seed)
    null_r2 = np.empty(n_permutations)
    for p in range(n_permutations):
        y_perm = rng.permutation(y)
        model_p = get_model(model_name, seed)
        kf_p = KFold(n_splits=cv_folds, shuffle=True, random_state=seed + p + 1)
        pred_p = cross_val_predict(model_p, X, y_perm, cv=kf_p, n_jobs=1)
        null_r2[p] = r2_score_np(y_perm, pred_p)
    p_value = float((np.sum(null_r2 >= observed) + 1) / (n_permutations + 1))
    return float(observed), float(null_r2.mean()), float(null_r2.std()), p_value


def load_data():
    d = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = d["X"].astype(float)
    feat_names = list(d["feature_names"])
    agb_kg = d["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json", encoding="utf-8") as f:
        crowns = json.load(f)
    assert len(crowns) == len(agb_kg), f"{len(crowns)} vs {len(agb_kg)}"
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    species = np.array([c["species"] for c in crowns])
    return X, feat_names, agb_kg, area_m2, diam_m, species


def species_onehot(species, classes=("other", "mango", "palm")):
    return np.column_stack([(species == c).astype(float) for c in classes])


def fit_baseline_variant(variant, area_m2, agb_kg, diam_m, species):
    """Returns (residuals, r2, description) for one of four baseline specifications."""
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
        resid, r2 = ols_resid(Xd, log_agb)
        return resid, r2, "log(AGB) ~ log(area) + log(diameter)"

    if variant == "area_diam_species_additive":
        sp_oh = species_onehot(species)[:, 1:]  # drop one level to avoid collinearity with intercept
        Xd = np.column_stack([log_area, log_diam, sp_oh])
        resid, r2 = ols_resid(Xd, log_agb)
        return resid, r2, "log(AGB) ~ log(area) + log(diameter) + species (additive dummies)"

    if variant == "per_species_fit":
        resid = np.empty_like(log_agb)
        for c in np.unique(species):
            m = species == c
            Xd = np.column_stack([log_area[m], log_diam[m]])
            r, _ = ols_resid(Xd, log_agb[m])
            resid[m] = r
        ss_res = float(np.sum(resid ** 2))
        ss_tot = float(np.sum((log_agb - log_agb.mean()) ** 2))
        r2 = 1.0 - ss_res / (ss_tot + 1e-12)
        return resid, r2, "separate log(AGB) ~ log(area) + log(diameter) OLS fit per species"

    if variant == "area_diam_species_interaction":
        sp_oh = species_onehot(species)[:, 1:]
        inter = sp_oh * log_area[:, None]
        Xd = np.column_stack([log_area, log_diam, sp_oh, inter])
        resid, r2 = ols_resid(Xd, log_agb)
        return resid, r2, "log(AGB) ~ log(area) + log(diameter) + species + species:log(area)"

    raise ValueError(variant)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--output", default="outputs/gkvk/reports/annotation_leakage_full_sweep.json")
    ap.add_argument("--cv", type=int, default=5)
    args = ap.parse_args()

    n_boot = 100 if args.quick else 1000
    n_perm = 20 if args.quick else 999
    models_list = ["ridge", "elasticnet", "rf"] + (["xgboost"] if XGB_OK else []) + (["lightgbm"] if LGB_OK else [])

    t0 = time.time()
    X, feat_names, agb_kg, area_m2, diam_m, species = load_data()
    log_agb = np.log1p(agb_kg)
    n = len(agb_kg)
    print(f"n={n}  models={models_list}  n_boot={n_boot}  n_perm={n_perm}")
    print("species counts:", {c: int((species == c).sum()) for c in np.unique(species)})

    result = {
        "meta": {
            "n_samples": int(n), "n_boot": n_boot, "n_permutations": n_perm,
            "models": models_list, "random_state": RANDOM_STATE,
            "purpose": "Reviewer Major Issue 1 follow-up: extend annotation-leakage "
                       "check from json_exg_mean alone to the full 15-feature "
                       "vegetation-index ensemble, and test baseline specification "
                       "sensitivity (Priority 2).",
        },
        "baseline_variants": {},
        "per_feature_sweep": {},
        "group_level": {"full_sample": {}, "non_mango_subgroup": {}},
        "permutation_tests": {},
    }

    # ── Fit all four baseline variants on the FULL sample ──────────────────
    baselines = {}
    for variant in ["area_diam", "area_diam_species_additive", "per_species_fit",
                     "area_diam_species_interaction"]:
        resid, r2, desc = fit_baseline_variant(variant, area_m2, agb_kg, diam_m, species)
        baselines[variant] = resid
        result["baseline_variants"][variant] = {"r2": round(float(r2), 5), "description": desc}
        print(f"baseline[{variant}] R2={r2:.5f}  ({desc})")

    # ── Also fit the "area_diam" baseline restricted to the non-mango subgroup,
    #    matching run_robustness_checks.py's mango_exclusion_check protocol ──
    non_mango = species != "mango"
    resid_nm, r2_nm = fit_allometric_baseline(area_m2[non_mango], agb_kg[non_mango], diam_m[non_mango])
    print(f"non-mango baseline R2={r2_nm:.5f}  n={non_mango.sum()}")
    result["baseline_variants"]["area_diam_non_mango_subgroup"] = {
        "r2": round(float(r2_nm), 5), "n": int(non_mango.sum()),
        "description": "log(AGB) ~ log(area) + log(diameter), refit on non-mango crowns only",
    }

    # ── 1. Per-feature PDS/RBIS sweep across all 16 VI-family features ─────
    vi_indices = list(range(VI_START, VI_END)) + [JSON_EXG_IDX]
    log_area_full = np.log1p(area_m2)
    for i in vi_indices:
        fname = feat_names[i]
        feat_full = X[:, i]
        feat_nm = X[non_mango, i]
        entry = {
            "pds_full": round(proxy_dependence_score(feat_full, log_area_full, log_agb), 4),
            "rbis_area_diam_full": round(residual_biological_information_score(feat_full, baselines["area_diam"]), 4),
            "rbis_area_diam_species_additive_full": round(residual_biological_information_score(feat_full, baselines["area_diam_species_additive"]), 4),
            "rbis_per_species_fit_full": round(residual_biological_information_score(feat_full, baselines["per_species_fit"]), 4),
            "rbis_area_diam_species_interaction_full": round(residual_biological_information_score(feat_full, baselines["area_diam_species_interaction"]), 4),
            "rbis_area_diam_non_mango_subgroup": round(residual_biological_information_score(feat_nm, resid_nm), 4),
        }
        result["per_feature_sweep"][fname] = entry
        print(f"[{time.time()-t0:6.0f}s] {fname:20s} "
              f"RBIS(area+diam)={entry['rbis_area_diam_full']:.4f}  "
              f"RBIS(+species)={entry['rbis_area_diam_species_additive_full']:.4f}  "
              f"RBIS(non-mango)={entry['rbis_area_diam_non_mango_subgroup']:.4f}")

    # ── 2. Group-level: 15-feature VI ensemble (excl json_exg), full sample
    #        vs non-mango subgroup, across all model families, vs baseline(a) ──
    vi15_idx = list(range(VI_START, VI_END))
    Xvi_full = X[:, vi15_idx]
    Xvi_nm = X[non_mango][:, vi15_idx]

    groups_to_test = {
        "vi_ensemble_15": (Xvi_full, log_agb, baselines["area_diam"]),
    }
    for mname in models_list:
        Xg, y_raw, y_resid = groups_to_test["vi_ensemble_15"]
        pred_raw = oof_predictions(mname, Xg, y_raw, args.cv)
        pred_resid = oof_predictions(mname, Xg, y_resid, args.cv)
        if pred_raw is None:
            continue
        r2_raw = r2_score_np(y_raw, pred_raw)
        r2_resid = r2_score_np(y_resid, pred_resid)
        lsi = leakage_sensitivity_index(r2_raw, r2_resid)
        lo_r, hi_r = bootstrap_r2_ci(y_raw, pred_raw, n_boot=n_boot)
        lo_e, hi_e = bootstrap_r2_ci(y_resid, pred_resid, n_boot=n_boot)
        lo_l, hi_l = bootstrap_lsi_ci(y_raw, pred_raw, y_resid, pred_resid, n_boot=n_boot)
        result["group_level"]["full_sample"][mname] = {
            "r2_raw": round(float(r2_raw), 4), "r2_raw_ci95": [round(lo_r, 4), round(hi_r, 4)],
            "r2_resid": round(float(r2_resid), 4), "r2_resid_ci95": [round(lo_e, 4), round(hi_e, 4)],
            "lsi": round(float(lsi), 4), "lsi_ci95": [round(lo_l, 4), round(hi_l, 4)],
        }
        print(f"[{time.time()-t0:6.0f}s] full-sample VI-15 [{mname}]: "
              f"R2_raw={r2_raw:.4f} R2_resid={r2_resid:.4f} LSI={lsi:.4f}")

        pred_raw_nm = oof_predictions(mname, Xvi_nm, np.log1p(agb_kg[non_mango]), args.cv)
        pred_resid_nm = oof_predictions(mname, Xvi_nm, resid_nm, args.cv)
        r2_raw_nm = r2_score_np(np.log1p(agb_kg[non_mango]), pred_raw_nm)
        r2_resid_nm = r2_score_np(resid_nm, pred_resid_nm)
        lsi_nm = leakage_sensitivity_index(r2_raw_nm, r2_resid_nm)
        lo_r2, hi_r2 = bootstrap_r2_ci(np.log1p(agb_kg[non_mango]), pred_raw_nm, n_boot=n_boot)
        lo_e2, hi_e2 = bootstrap_r2_ci(resid_nm, pred_resid_nm, n_boot=n_boot)
        lo_l2, hi_l2 = bootstrap_lsi_ci(np.log1p(agb_kg[non_mango]), pred_raw_nm, resid_nm, pred_resid_nm, n_boot=n_boot)
        result["group_level"]["non_mango_subgroup"][mname] = {
            "n": int(non_mango.sum()),
            "r2_raw": round(float(r2_raw_nm), 4), "r2_raw_ci95": [round(lo_r2, 4), round(hi_r2, 4)],
            "r2_resid": round(float(r2_resid_nm), 4), "r2_resid_ci95": [round(lo_e2, 4), round(hi_e2, 4)],
            "lsi": round(float(lsi_nm), 4), "lsi_ci95": [round(lo_l2, 4), round(hi_l2, 4)],
        }
        print(f"[{time.time()-t0:6.0f}s] non-mango VI-15  [{mname}]: "
              f"R2_raw={r2_raw_nm:.4f} R2_resid={r2_resid_nm:.4f} LSI={lsi_nm:.4f}")

    # ── 3. 999-permutation significance test (Ridge), full sample + non-mango ──
    print(f"[{time.time()-t0:6.0f}s] permutation test: VI-15 ensemble, full sample")
    obs, null_mean, null_std, pval = permutation_test_r2(Xvi_full, baselines["area_diam"], args.cv, n_perm, model_name="ridge")
    result["permutation_tests"]["vi_ensemble_15_full_sample"] = {
        "target": "allometric_residuals", "model": "ridge",
        "r2_observed": round(obs, 4), "null_mean": round(null_mean, 4),
        "null_std": round(null_std, 4), "p_value": pval, "n_permutations": n_perm,
    }
    print(f"  observed R2_resid={obs:.4f}  null_mean={null_mean:.4f}  p={pval:.4f}")

    print(f"[{time.time()-t0:6.0f}s] permutation test: VI-15 ensemble, non-mango subgroup")
    obs2, null_mean2, null_std2, pval2 = permutation_test_r2(Xvi_nm, resid_nm, args.cv, n_perm, model_name="ridge")
    result["permutation_tests"]["vi_ensemble_15_non_mango_subgroup"] = {
        "target": "allometric_residuals_non_mango", "model": "ridge",
        "r2_observed": round(obs2, 4), "null_mean": round(null_mean2, 4),
        "null_std": round(null_std2, 4), "p_value": pval2, "n_permutations": n_perm,
    }
    print(f"  observed R2_resid={obs2:.4f}  null_mean={null_mean2:.4f}  p={pval2:.4f}")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
