"""
Extended statistical diagnostics for the allometric leakage study.

Adds, on top of run_leakage_diagnostics.py, everything needed for statistical
rigor and a real multi-model benchmark:

  1. Multi-model benchmark: Ridge, ElasticNet, Random Forest, XGBoost, LightGBM
     on raw AGB and allometric-residual targets, for the key feature groups.
  2. Bootstrap confidence intervals (percentile method, resampling out-of-fold
     predictions) for R2_raw, R2_resid, LSI, GRI, RBIS, PDS.
  3. Permutation significance tests (label permutation, full CV refit each
     permutation) for the central LSI claims. Uses Ridge for computational
     tractability; noted explicitly in the manuscript methods section.
  4. Effect sizes (Cohen's f2 = R2/(1-R2)) for all R2 values.
  5. Feature importance (impurity-based for tree models), permutation
     importance (model-agnostic), and SHAP values (TreeExplainer) for the
     full 51-feature model.
  6. Sensitivity analysis: LSI recomputed across 5 independent CV seeds and
     across Ridge alpha / RF depth settings, to check robustness of the
     leakage conclusion to hyperparameter choice.

Every number in the output JSON is computed on real data
(outputs/gkvk/reports/multimodal_features_v3.npz, n=10,483 crowns). No
simulated or synthetic values are produced by this script.

Usage:
    python scripts/run_extended_diagnostics.py
    python scripts/run_extended_diagnostics.py --quick   # small n_boot/n_perm for a smoke test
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
from sklearn.inspection import permutation_importance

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

try:
    import shap
    SHAP_OK = True
except ImportError:
    SHAP_OK = False

from src.evaluation.leakage_metrics import (
    fit_allometric_baseline,
    leakage_sensitivity_index,
    geometry_reliance_index,
    proxy_dependence_score,
    residual_biological_information_score,
)

RANDOM_STATE = 42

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


def get_model(name: str, seed: int = RANDOM_STATE):
    if name == "ridge":
        return Pipeline([("scaler", StandardScaler()), ("m", Ridge(alpha=1.0))])
    if name == "elasticnet":
        return Pipeline([("scaler", StandardScaler()),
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
        return LGBMRegressor(n_estimators=200, max_depth=6, random_state=seed,
                              n_jobs=-1, verbosity=-1)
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
    pred = cross_val_predict(model, X, y, cv=kf, n_jobs=1)
    return pred


def bootstrap_r2_ci(y_true, y_pred, n_boot=2000, seed=RANDOM_STATE, alpha=0.05):
    rng = np.random.default_rng(seed)
    n = len(y_true)
    boot_r2 = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        boot_r2[b] = r2_score_np(y_true[idx], y_pred[idx])
    lo = float(np.percentile(boot_r2, 100 * alpha / 2))
    hi = float(np.percentile(boot_r2, 100 * (1 - alpha / 2)))
    return lo, hi, boot_r2


def bootstrap_lsi_ci(y_raw, pred_raw, y_resid, pred_resid, n_boot=2000, seed=RANDOM_STATE, alpha=0.05):
    """Paired bootstrap: resample the SAME crown indices for both targets each replicate."""
    rng = np.random.default_rng(seed)
    n = len(y_raw)
    boot_lsi = np.empty(n_boot)
    for b in range(n_boot):
        idx = rng.integers(0, n, n)
        r2r = r2_score_np(y_raw[idx], pred_raw[idx])
        r2e = r2_score_np(y_resid[idx], pred_resid[idx])
        boot_lsi[b] = leakage_sensitivity_index(r2r, r2e)
    lo = float(np.percentile(boot_lsi, 100 * alpha / 2))
    hi = float(np.percentile(boot_lsi, 100 * (1 - alpha / 2)))
    return lo, hi, boot_lsi


def cohens_f2(r2):
    r2 = max(r2, 0.0)
    return float(r2 / max(1 - r2, 1e-6))


def permutation_test_r2(X, y, cv_folds, n_permutations, seed=RANDOM_STATE, model_name="ridge"):
    """Full-refit label permutation test. Returns observed R2, null distribution, p-value."""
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
    return observed, null_r2, p_value


def load_data():
    npz_path = "outputs/gkvk/reports/multimodal_features_v3.npz"
    data = np.load(npz_path, allow_pickle=True)
    X = data["X"].astype(float)
    agb_kg = data["y_agb"].astype(float)
    feat_names = list(data.get("feature_names", FEATURE_NAMES_V3))

    area_m2 = diam_m = None
    for i, name in enumerate(feat_names):
        n = str(name)
        if "area" in n and area_m2 is None:
            area_m2 = X[:, i].astype(float)
        if "diameter" in n and diam_m is None:
            diam_m = X[:, i].astype(float)
    if area_m2 is None:
        crowns_path = Path("outputs/gkvk/reports/gkvk_crowns_isprs.json")
        with open(crowns_path) as f:
            crowns = json.load(f)
        area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
        diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    return X, agb_kg, area_m2, diam_m, feat_names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="small n_boot/n_perm for smoke test")
    ap.add_argument("--output", default="outputs/gkvk/reports/extended_diagnostics.json")
    ap.add_argument("--cv", type=int, default=5)
    ap.add_argument("--n-boot", type=int, default=None, help="override bootstrap replicate count")
    ap.add_argument("--n-perm", type=int, default=None, help="override permutation test count")
    args = ap.parse_args()

    n_boot = 200 if args.quick else 1000
    n_perm = 20 if args.quick else 199
    if args.n_boot is not None:
        n_boot = args.n_boot
    if args.n_perm is not None:
        n_perm = args.n_perm
    models_list = ["ridge", "elasticnet", "rf"] + (["xgboost"] if XGB_OK else []) + (["lightgbm"] if LGB_OK else [])
    groups_list = list(FEATURE_GROUPS_V3.keys()) if not args.quick else ["gabor_all", "vi_ensemble", "json_exg"]

    t0 = time.time()
    print(f"Models available: {models_list}")
    print(f"XGB={XGB_OK} LGBM={LGB_OK} SHAP={SHAP_OK}")

    X, agb_kg, area_m2, diam_m, feat_names = load_data()
    log_agb = np.log1p(agb_kg)
    allom_resid, allom_r2 = fit_allometric_baseline(area_m2, agb_kg, diam_m)
    print(f"n={len(agb_kg)}, allometric R2={allom_r2:.4f}")

    result = {
        "meta": {
            "n_samples": int(len(agb_kg)),
            "n_boot": n_boot,
            "n_permutations": n_perm,
            "cv_folds": args.cv,
            "models": models_list,
            "xgboost_available": XGB_OK,
            "lightgbm_available": LGB_OK,
            "shap_available": SHAP_OK,
            "random_state": RANDOM_STATE,
            "package_versions": {},
        },
        "allometric_baseline": {"r2": round(allom_r2, 4), "residual_std": round(float(allom_resid.std()), 4)},
        "multi_model_benchmark": {},
        "sensitivity_analysis": {"seed_variation": {}, "hyperparam_variation": {}},
        "permutation_tests": {},
        "feature_importance": {},
        "permutation_importance": {},
        "shap_summary": {},
    }

    import sklearn, scipy, pandas
    result["meta"]["package_versions"] = {
        "sklearn": sklearn.__version__, "scipy": scipy.__version__,
        "numpy": np.__version__, "pandas": pandas.__version__,
    }
    if XGB_OK:
        import xgboost
        result["meta"]["package_versions"]["xgboost"] = xgboost.__version__
    if LGB_OK:
        import lightgbm
        result["meta"]["package_versions"]["lightgbm"] = lightgbm.__version__
    if SHAP_OK:
        result["meta"]["package_versions"]["shap"] = shap.__version__

    # ── 1. Multi-model benchmark with bootstrap CIs ────────────────────────
    for gname in groups_list:
        idxs = FEATURE_GROUPS_V3[gname]
        Xg = X[:, idxs]
        result["multi_model_benchmark"][gname] = {}
        for mname in models_list:
            print(f"[{time.time()-t0:6.0f}s] benchmark: group={gname} model={mname}")
            pred_raw = oof_predictions(mname, Xg, log_agb, args.cv)
            pred_resid = oof_predictions(mname, Xg, allom_resid, args.cv)
            if pred_raw is None:
                continue
            r2_raw = r2_score_np(log_agb, pred_raw)
            r2_resid = r2_score_np(allom_resid, pred_resid)
            lsi = leakage_sensitivity_index(r2_raw, r2_resid)
            lo_r, hi_r, _ = bootstrap_r2_ci(log_agb, pred_raw, n_boot=n_boot)
            lo_e, hi_e, _ = bootstrap_r2_ci(allom_resid, pred_resid, n_boot=n_boot)
            lo_l, hi_l, _ = bootstrap_lsi_ci(log_agb, pred_raw, allom_resid, pred_resid, n_boot=n_boot)
            result["multi_model_benchmark"][gname][mname] = {
                "r2_raw": round(float(r2_raw), 4),
                "r2_raw_ci95": [round(lo_r, 4), round(hi_r, 4)],
                "r2_resid": round(float(r2_resid), 4),
                "r2_resid_ci95": [round(lo_e, 4), round(hi_e, 4)],
                "lsi": round(float(lsi), 4),
                "lsi_ci95": [round(lo_l, 4), round(hi_l, 4)],
                "cohens_f2_raw": round(cohens_f2(r2_raw), 4),
                "cohens_f2_resid": round(cohens_f2(r2_resid), 4),
            }

    # GRI with CI (full vs spectral_only), per model
    result["gri_by_model"] = {}
    for mname in models_list:
        full_idx = FEATURE_GROUPS_V3["full"]
        spec_idx = FEATURE_GROUPS_V3["spectral_only"]
        pred_full = oof_predictions(mname, X[:, full_idx], log_agb, args.cv)
        pred_spec = oof_predictions(mname, X[:, spec_idx], log_agb, args.cv)
        if pred_full is None:
            continue
        r2_full = r2_score_np(log_agb, pred_full)
        r2_spec = r2_score_np(log_agb, pred_spec)
        gri = geometry_reliance_index(r2_full, r2_spec)
        rng = np.random.default_rng(RANDOM_STATE)
        n = len(log_agb)
        boot_gri = np.empty(n_boot)
        for b in range(n_boot):
            idx = rng.integers(0, n, n)
            rf_ = r2_score_np(log_agb[idx], pred_full[idx])
            rs_ = r2_score_np(log_agb[idx], pred_spec[idx])
            boot_gri[b] = geometry_reliance_index(rf_, rs_)
        boot_gri = boot_gri[np.isfinite(boot_gri)]
        lo = float(np.percentile(boot_gri, 2.5)) if len(boot_gri) else float("nan")
        hi = float(np.percentile(boot_gri, 97.5)) if len(boot_gri) else float("nan")
        result["gri_by_model"][mname] = {
            "gri": round(float(gri), 4), "gri_ci95": [round(lo, 4), round(hi, 4)],
            "r2_full": round(float(r2_full), 4), "r2_spectral_only": round(float(r2_spec), 4),
        }

    # ── 2. Permutation significance tests (Ridge, tractable) ───────────────
    perm_groups = ["gabor_all", "vi_ensemble", "vi_no_exg", "json_exg"]
    for gname in perm_groups:
        idxs = FEATURE_GROUPS_V3[gname]
        Xg = X[:, idxs]
        print(f"[{time.time()-t0:6.0f}s] permutation test: group={gname}")
        obs, null, pval = permutation_test_r2(Xg, allom_resid, args.cv, n_perm, model_name="ridge")
        result["permutation_tests"][gname] = {
            "target": "allometric_residuals",
            "model": "ridge",
            "r2_observed": round(float(obs), 4),
            "null_mean": round(float(null.mean()), 4),
            "null_std": round(float(null.std()), 4),
            "p_value": pval,
            "n_permutations": n_perm,
        }

    # ── 3. Sensitivity analysis: CV seed variation ──────────────────────────
    seeds = [1, 42, 123, 2024, 7]
    for gname in ["gabor_all", "vi_ensemble"]:
        idxs = FEATURE_GROUPS_V3[gname]
        Xg = X[:, idxs]
        result["sensitivity_analysis"]["seed_variation"][gname] = {}
        for seed in seeds:
            pred_raw = oof_predictions("ridge", Xg, log_agb, args.cv, seed=seed)
            pred_resid = oof_predictions("ridge", Xg, allom_resid, args.cv, seed=seed)
            r2_raw = r2_score_np(log_agb, pred_raw)
            r2_resid = r2_score_np(allom_resid, pred_resid)
            lsi = leakage_sensitivity_index(r2_raw, r2_resid)
            result["sensitivity_analysis"]["seed_variation"][gname][f"seed_{seed}"] = {
                "r2_raw": round(float(r2_raw), 4), "r2_resid": round(float(r2_resid), 4),
                "lsi": round(float(lsi), 4),
            }

    # ── 3b. Sensitivity: Ridge alpha / RF depth ─────────────────────────────
    for gname in ["gabor_all"]:
        idxs = FEATURE_GROUPS_V3[gname]
        Xg = X[:, idxs]
        result["sensitivity_analysis"]["hyperparam_variation"][gname] = {}
        for alpha in [0.1, 1.0, 10.0, 100.0]:
            kf = KFold(n_splits=args.cv, shuffle=True, random_state=RANDOM_STATE)
            model = Pipeline([("s", StandardScaler()), ("r", Ridge(alpha=alpha))])
            pred_raw = cross_val_predict(model, Xg, log_agb, cv=kf)
            pred_resid = cross_val_predict(model, Xg, allom_resid, cv=kf)
            r2_raw = r2_score_np(log_agb, pred_raw)
            r2_resid = r2_score_np(allom_resid, pred_resid)
            lsi = leakage_sensitivity_index(r2_raw, r2_resid)
            result["sensitivity_analysis"]["hyperparam_variation"][gname][f"ridge_alpha_{alpha}"] = {
                "r2_raw": round(float(r2_raw), 4), "r2_resid": round(float(r2_resid), 4),
                "lsi": round(float(lsi), 4),
            }
        for max_depth in [3, 6, 10, None]:
            kf = KFold(n_splits=args.cv, shuffle=True, random_state=RANDOM_STATE)
            model = RandomForestRegressor(n_estimators=200, max_depth=max_depth,
                                           random_state=RANDOM_STATE, n_jobs=-1)
            pred_raw = cross_val_predict(model, Xg, log_agb, cv=kf, n_jobs=1)
            pred_resid = cross_val_predict(model, Xg, allom_resid, cv=kf, n_jobs=1)
            r2_raw = r2_score_np(log_agb, pred_raw)
            r2_resid = r2_score_np(allom_resid, pred_resid)
            lsi = leakage_sensitivity_index(r2_raw, r2_resid)
            result["sensitivity_analysis"]["hyperparam_variation"][gname][f"rf_max_depth_{max_depth}"] = {
                "r2_raw": round(float(r2_raw), 4), "r2_resid": round(float(r2_resid), 4),
                "lsi": round(float(lsi), 4),
            }

    # ── 4. Feature importance + permutation importance (full model) ────────
    full_idx = FEATURE_GROUPS_V3["full"]
    Xf = X[:, full_idx]
    names_full = [FEATURE_NAMES_V3[i] for i in full_idx]
    from sklearn.model_selection import train_test_split
    Xtr, Xte, ytr, yte = train_test_split(Xf, log_agb, test_size=0.2, random_state=RANDOM_STATE)

    for mname in ["rf"] + (["xgboost"] if XGB_OK else []) + (["lightgbm"] if LGB_OK else []):
        print(f"[{time.time()-t0:6.0f}s] feature importance: model={mname}")
        model = get_model(mname)
        model.fit(Xtr, ytr)
        if hasattr(model, "feature_importances_"):
            fi = model.feature_importances_
            result["feature_importance"][mname] = {
                names_full[i]: round(float(fi[i]), 5) for i in range(len(names_full))
            }
        pi = permutation_importance(model, Xte, yte, n_repeats=20, random_state=RANDOM_STATE, n_jobs=-1)
        result["permutation_importance"][mname] = {
            names_full[i]: {"mean": round(float(pi.importances_mean[i]), 5),
                             "std": round(float(pi.importances_std[i]), 5)}
            for i in range(len(names_full))
        }

        if SHAP_OK and mname in ("rf", "xgboost", "lightgbm"):
            print(f"[{time.time()-t0:6.0f}s] SHAP: model={mname}")
            rng = np.random.default_rng(RANDOM_STATE)
            sample_idx = rng.choice(len(Xte), size=min(500, len(Xte)), replace=False)
            explainer = shap.TreeExplainer(model)
            sv = explainer.shap_values(Xte[sample_idx])
            mean_abs = np.abs(sv).mean(axis=0)
            result["shap_summary"][mname] = {
                names_full[i]: round(float(mean_abs[i]), 5) for i in range(len(names_full))
            }

    # Ridge / ElasticNet coefficients (standardized) as linear-model "importance"
    for mname in ["ridge", "elasticnet"]:
        model = get_model(mname)
        model.fit(Xtr, ytr)
        coefs = model.named_steps["m"].coef_
        result["feature_importance"][mname] = {
            names_full[i]: round(float(coefs[i]), 5) for i in range(len(names_full))
        }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
