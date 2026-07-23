"""
Moran's I spatial-autocorrelation check (Priority 4), recomputed on current,
post-coordinate-bug-fix data. An earlier value (I=0.1227 for Gabor residuals)
was computed in scripts/phase_analysis.py before the coordinate-indexing fix
documented in outputs/gkvk/reports/README_COORDINATE_BUG_FIX_RESOLVED.md and
was never incorporated into the manuscript. This script recomputes it now,
using k=8 nearest-neighbour contiguity (same method as phase_analysis.py), for:
  - the allometric residual itself (the target RPPT partials every feature against)
  - Gabor out-of-fold residuals (raw-AGB model)
  - VI-ensemble (15-feature) out-of-fold residuals, full sample and non-mango subgroup

All computed on real data (multimodal_features_v3.npz + gkvk_crowns_isprs.json,
n=10,483). No synthetic values.
"""
import json
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.neighbors import NearestNeighbors
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.evaluation.leakage_metrics import fit_allometric_baseline

RANDOM_STATE = 42
GABOR_IDX = list(range(9, 21))
VI15_IDX = list(range(35, 50))


def _neighbor_indices(coords, k=8):
    nbrs = NearestNeighbors(n_neighbors=k + 1, algorithm="ball_tree").fit(coords)
    _, indices = nbrs.kneighbors(coords)
    return indices[:, 1:]


def _morans_i_from_indices(values, indices):
    n = len(values)
    e = values - values.mean()
    S0 = float(indices.size)
    num = float(np.sum(e[:, None] * e[indices]))
    denom = float(np.sum(e ** 2))
    return float((n / S0) * (num / denom)) if denom > 0 else float("nan")


def morans_i(values, coords, k=8, n_perm=999, seed=RANDOM_STATE):
    """Moran's I with an analytic null and a spatial-permutation p-value.

    The permutation null holds coordinates (and therefore the k=8 contiguity
    structure) fixed and randomly reassigns the residual values across
    locations, which is the standard permutation test for spatial
    autocorrelation (Anselin 1995) and does not assume normality.
    """
    n = len(values)
    indices = _neighbor_indices(coords, k=k)
    I = _morans_i_from_indices(values, indices)
    expected = float(-1.0 / (n - 1))

    rng = np.random.default_rng(seed)
    perm_I = np.empty(n_perm, dtype=float)
    for p in range(n_perm):
        perm_vals = rng.permutation(values)
        perm_I[p] = _morans_i_from_indices(perm_vals, indices)
    null_mean = float(perm_I.mean())
    null_std = float(perm_I.std())
    p_value = float((np.sum(perm_I >= I) + 1) / (n_perm + 1)) if I >= null_mean else \
        float((np.sum(perm_I <= I) + 1) / (n_perm + 1))

    return I, expected, {
        "n_permutations": n_perm,
        "null_mean": round(null_mean, 4),
        "null_std": round(null_std, 4),
        "p_value": p_value,
    }


def main():
    t0 = time.time()
    d = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    X = d["X"].astype(float)
    agb_kg = d["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json", encoding="utf-8") as f:
        crowns = json.load(f)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)
    x_m = np.array([c["x_m"] for c in crowns], dtype=float)
    y_m = np.array([c["y_m"] for c in crowns], dtype=float)
    species = np.array([c["species"] for c in crowns])
    coords = np.column_stack([x_m, y_m])
    log_agb = np.log1p(agb_kg)

    resid, r2 = fit_allometric_baseline(area_m2, agb_kg, diam_m)
    print(f"n={len(agb_kg)}  allometric baseline R2={r2:.4f}")

    result = {"meta": {"n": int(len(agb_kg)), "k": 8, "method": "k=8 nearest-neighbour contiguity, Moran's I"}}

    I, exp, perm = morans_i(resid, coords)
    print(f"[{time.time()-t0:5.0f}s] allometric residual: Moran's I={I:.4f} (expected under null={exp:.4f}) perm p={perm['p_value']:.4f}")
    result["allometric_residual"] = {"morans_i": round(I, 4), "expected_null": round(exp, 4), "permutation": perm}

    kf = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    model = Pipeline([("s", StandardScaler()), ("m", Ridge(alpha=1.0))])

    Xg = X[:, GABOR_IDX]
    pred = cross_val_predict(model, Xg, log_agb, cv=kf)
    gabor_resid = log_agb - pred
    I, exp, perm = morans_i(gabor_resid, coords)
    print(f"[{time.time()-t0:5.0f}s] Gabor OOF prediction residual: Moran's I={I:.4f} (expected={exp:.4f}) perm p={perm['p_value']:.4f}")
    result["gabor_oof_residual"] = {"morans_i": round(I, 4), "expected_null": round(exp, 4), "permutation": perm}

    Xvi = X[:, VI15_IDX]
    pred_vi = cross_val_predict(model, Xvi, log_agb, cv=kf)
    vi_resid = log_agb - pred_vi
    I, exp, perm = morans_i(vi_resid, coords)
    print(f"[{time.time()-t0:5.0f}s] VI-ensemble-15 OOF prediction residual: Moran's I={I:.4f} (expected={exp:.4f}) perm p={perm['p_value']:.4f}")
    result["vi_ensemble_15_oof_residual_full_sample"] = {"morans_i": round(I, 4), "expected_null": round(exp, 4), "permutation": perm}

    non_mango = species != "mango"
    Xvi_nm = X[non_mango][:, VI15_IDX]
    resid_nm, _ = fit_allometric_baseline(area_m2[non_mango], agb_kg[non_mango], diam_m[non_mango])
    kf2 = KFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    pred_vi_nm = cross_val_predict(model, Xvi_nm, resid_nm, cv=kf2)
    vi_resid_nm = resid_nm - pred_vi_nm
    I, exp, perm = morans_i(vi_resid_nm, coords[non_mango])
    print(f"[{time.time()-t0:5.0f}s] VI-ensemble-15 OOF residual, non-mango subgroup: Moran's I={I:.4f} (expected={exp:.4f}) perm p={perm['p_value']:.4f}")
    result["vi_ensemble_15_oof_residual_non_mango"] = {"morans_i": round(I, 4), "expected_null": round(exp, 4), "permutation": perm}

    out_path = Path("outputs/gkvk/reports/morans_i_check.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nDone in {time.time()-t0:.0f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
