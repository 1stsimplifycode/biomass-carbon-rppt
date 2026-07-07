"""
Mitigation demonstration: train the spectral/texture model on allometric
RESIDUALS instead of raw AGB, then add back the explicit allometric baseline
prediction, rather than letting a single model implicitly rediscover geometry
through spectral/texture proxies (the failure mode this paper diagnoses).

This directly answers the "diagnosis without a proposed fix" gap flagged in
external review: it demonstrates a training strategy that is leakage-transparent
by construction (the geometric component is an explicit, auditable regression
term, not smuggled in via Gabor/VI proxies) and reports whether it costs
predictive accuracy relative to the naive "train directly on raw AGB" approach.

Real data only (multimodal_features_v3.npz, n=10,483). No synthetic values.
"""
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.evaluation.leakage_metrics import fit_allometric_baseline, leakage_sensitivity_index

RANDOM_STATE = 42


def r2(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / (ss_tot + 1e-12)


def get_model(name):
    if name == "ridge":
        return Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])
    if name == "rf":
        return RandomForestRegressor(n_estimators=200, random_state=RANDOM_STATE, n_jobs=-1)
    raise ValueError(name)


def main():
    data = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = data["X"]
    feat_names = list(data["feature_names"])
    y_agb = data["y_agb"]
    log_agb = np.log1p(y_agb)

    crowns = json.load(open("outputs/gkvk/reports/gkvk_crowns_isprs.json"))
    area = np.array([c["area_m2"] for c in crowns])
    diam = np.array([c["diameter_m"] for c in crowns])
    resid, allom_r2 = fit_allometric_baseline(area, y_agb, diam)
    baseline_pred_logagb = log_agb - resid  # the allometric model's own log-AGB prediction

    # Exclude explicit geometry columns from the "spectral/texture" feature set
    # used for the residual model -- the whole point is the model should not
    # need geometry columns to do well, since the baseline already supplies them.
    geom_idx = [i for i, n in enumerate(feat_names) if n.startswith("geom_")]
    nongeom_idx = [i for i in range(X.shape[1]) if i not in geom_idx]
    X_nongeom = X[:, nongeom_idx]

    kf = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    result = {"allometric_baseline_r2": round(float(allom_r2), 4), "models": {}}

    for model_name in ["ridge", "rf"]:
        model = get_model(model_name)

        # (A) Naive approach: predict raw log-AGB directly from spectral/texture
        # features alone (no explicit geometry) -- this is the failure-mode-prone
        # approach: the model may implicitly reconstruct geometry through texture
        # proxies (exactly what Table II's "spectral_only" row already shows for RF).
        pred_naive = cross_val_predict(model, X_nongeom, log_agb, cv=kf)
        r2_naive = r2(log_agb, pred_naive)

        # (B) Mitigation: predict allometric RESIDUALS from the same non-geometry
        # features, then ADD BACK the explicit baseline prediction. The geometry
        # contribution is now an auditable regression term, not something the
        # spectral model has to (or can) rediscover.
        pred_resid = cross_val_predict(get_model(model_name), X_nongeom, resid, cv=kf)
        pred_combined_logagb = baseline_pred_logagb + pred_resid
        r2_combined = r2(log_agb, pred_combined_logagb)
        r2_resid_component = r2(resid, pred_resid)

        # LSI of the residual-only component: since this model is trained ONLY
        # on the residual target, r2_raw (vs raw log_agb, using the same
        # nongeom features but WITHOUT the baseline) is r2_naive above, and
        # r2_resid is r2_resid_component -- report both for transparency, but
        # note this framing is different from Table II (there, LSI diagnoses an
        # existing model; here, the model is trained to predict residuals
        # directly, so a low LSI is true by construction, not a post-hoc finding).
        lsi_of_naive = leakage_sensitivity_index(r2_naive, r2_resid_component)

        kg_rmse_naive = float(np.sqrt(np.mean((y_agb - (np.expm1(pred_naive))) ** 2)))
        kg_rmse_combined = float(np.sqrt(np.mean((y_agb - np.expm1(pred_combined_logagb)) ** 2)))

        result["models"][model_name] = {
            "naive_direct_prediction": {
                "description": "Model trained directly on raw log(AGB) using non-geometry features only",
                "r2_log_agb": round(float(r2_naive), 4),
                "rmse_kg": round(kg_rmse_naive, 2),
                "lsi_vs_residual_target": round(float(lsi_of_naive), 4) if not np.isnan(lsi_of_naive) else None,
            },
            "mitigation_residual_plus_baseline": {
                "description": "Explicit allometric baseline + model trained on residuals using the same non-geometry features",
                "r2_log_agb": round(float(r2_combined), 4),
                "rmse_kg": round(kg_rmse_combined, 2),
                "r2_residual_component_alone": round(float(r2_resid_component), 4),
                "accuracy_cost_vs_naive_r2": round(float(r2_naive - r2_combined), 4),
            },
        }

    out_path = Path("outputs/gkvk/reports/residual_mitigation.json")
    out_path.write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
