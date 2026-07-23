"""
Diagnostic metrics for detecting allometric leakage in ITC AGB models.

Four metrics introduced in this paper:

    PDS  — Proxy Dependence Score       (feature level)
    RBIS — Residual Biological Info Score (feature level)
    LSI  — Leakage Sensitivity Index    (model level)
    GRI  — Geometry Reliance Index      (model level)

Reference: NOVEL_METRICS.md and FINAL_PAPER_BLUEPRINT.md (this repository).

All metrics are computable from existing data; no additional field data required.
VENDORED: byte-identical copy of src/evaluation/leakage_metrics.py from the parent
repository -- see core/VENDORED_FROM.md for provenance and drift-check instructions.
Do not hand-edit; change the source file and re-vendor instead.
"""
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

try:
    from sklearn.ensemble import RandomForestRegressor
    from sklearn.linear_model import Ridge
    from sklearn.model_selection import cross_val_score
    from sklearn.preprocessing import StandardScaler
    SKLEARN_OK = True
except ImportError:
    SKLEARN_OK = False


# ── Feature-level metrics ──────────────────────────────────────────────────

def proxy_dependence_score(
    feature: np.ndarray,
    dominant: np.ndarray,
    label: np.ndarray,
    min_label_corr: float = 0.01,
) -> float:
    """
    PDS = r²(feature, dominant) / (r²(feature, label) + min_label_corr²).

    Returns NaN when |r(feature, label)| < min_label_corr (feature is uncorrelated
    with the label for any reason) -- unchanged from the original definition.

    SMOOTH-GUARD FIX: the denominator was previously `r_lab**2 + 1e-12`, which
    creates a near-discontinuity just above the NaN cutoff -- a feature with
    r_lab=0.0101 could return an enormous PDS driven almost entirely by
    finite-sample noise in r_lab, while r_lab=0.0099 returns NaN. Verified
    directly on this project's real per-feature data: several currently-reported
    features sit at r_lab in [0.012, 0.02], giving PDS values of 0.93-5.56 that
    are highly sensitive to noise in the third decimal place of r_lab. Using
    min_label_corr**2 (the same constant already defining "uncorrelated") as the
    smoothing term, instead of an arbitrary 1e-12, bounds PDS by construction
    (PDS <= r_dom**2 / min_label_corr**2 as r_lab -> 0) and ties the smoothing
    scale to a quantity the metric's own definition already uses, rather than an
    unrelated numerical-stability constant. This changes per-feature PDS values
    only for features already near the validity boundary; no currently-cited
    headline PDS value (json_exg_mean, r_lab=0.045, well outside this region) is
    affected by this fix.

    Values > 1 mean the feature correlates more with size than with the AGB label —
    the label itself contains size-independent noise.
    """
    r_dom = float(np.corrcoef(feature, dominant)[0, 1])
    r_lab = float(np.corrcoef(feature, label)[0, 1])
    if abs(r_lab) < min_label_corr:
        return float("nan")
    return r_dom ** 2 / (r_lab ** 2 + min_label_corr ** 2)


def residual_biological_information_score(
    feature: np.ndarray,
    allometric_residuals: np.ndarray,
) -> float:
    """
    RBIS = max(r²(feature, allometric_residuals), 0).

    Measures the fraction of allometric-residual variance explained by this feature.
    RBIS > 0 means the feature carries genuine non-geometric AGB information.
    """
    r = float(np.corrcoef(feature, allometric_residuals)[0, 1])
    return max(r ** 2, 0.0)


# ── Model-level metrics ────────────────────────────────────────────────────

def leakage_sensitivity_index(r2_raw: float, r2_residual: float, eps: float = 0.001) -> float:
    """
    LSI = 1 - max(R²_residual, 0) / max(R²_raw, eps).

    LSI ≈ 1  → model R² collapses completely after geometry removal (pure proxy).
    LSI ≈ 0  → model performs equally on raw AGB and residuals (genuine signal).
    LSI < 0  → model predicts residuals *better* than raw AGB (genuine signal
               masked by allometric tautology in the raw label).

    VALIDITY GATE: LSI is defined and interpretable only when R²_raw exceeds a
    detection floor (eps). When R²_raw <= eps, the ratio's denominator would be
    the fixed floor rather than the model's actual (possibly very negative)
    raw-label performance, which mathematically forces LSI -> 1.0 whenever
    R²_residual <= 0 too, regardless of the true underlying leakage process.
    That forced value is indistinguishable from a genuine "pure proxy" collapse
    and must not be reported as one. In this regime LSI is returned as NaN
    ("undefined — R²_raw at or below detection floor").
    """
    if r2_raw <= eps:
        return float("nan")
    genuine = max(r2_residual, 0.0)
    denominator = max(r2_raw, eps)
    return float(1.0 - genuine / denominator)


def geometry_reliance_index(r2_full: float, r2_spectral_only: float) -> float:
    """
    GRI = 1 - R²_spectral_only / R²_full.

    GRI ≈ 0  → geometry features add nothing; spectral model matches full model.
    GRI ≈ 1  → geometry features are critical; spectral alone is near-useless.

    NOTE: low GRI does not mean low LSI. A spectral model can be an efficient
    geometry proxy even without explicit geometry features (as at GKVK: GRI=0.107,
    LSI=1.000 for Gabor features).

    NOTE: GRI is model-family dependent by construction (nonlinear models close
    much more of the full-vs-spectral-only gap than linear models can). Always
    report GRI together with the model family that produced it; do not compare
    GRI values across model families as if they measured the same quantity.
    """
    if r2_full <= 0:
        return float("nan")
    return float(1.0 - r2_spectral_only / r2_full)


# ── Allometric baseline ────────────────────────────────────────────────────

def fit_allometric_baseline(
    crown_area_m2: np.ndarray,
    agb_kg: np.ndarray,
    crown_diam_m: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, float]:
    """
    Fit log-log allometric regression: log(AGB) ~ a + b·log(area) [+ c·log(diam)].

    Returns:
        residuals: log(AGB) - log(AGB_predicted)  shape (n,)
        r2:        allometric R² (how much AGB variance is geometric)
    """
    log_agb = np.log1p(agb_kg)
    log_area = np.log1p(crown_area_m2)

    if crown_diam_m is not None:
        X = np.column_stack([np.ones(len(log_area)), log_area, np.log1p(crown_diam_m)])
    else:
        X = np.column_stack([np.ones(len(log_area)), log_area])

    # OLS via normal equations
    coeffs, _, _, _ = np.linalg.lstsq(X, log_agb, rcond=None)
    log_agb_hat = X @ coeffs
    residuals = log_agb - log_agb_hat

    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((log_agb - log_agb.mean()) ** 2))
    r2 = float(1.0 - ss_res / (ss_tot + 1e-12))

    return residuals, r2


# ── Cross-validated model metrics ─────────────────────────────────────────

def cv_r2(
    X: np.ndarray,
    y: np.ndarray,
    model_type: str = "rf",
    cv: int = 5,
    seed: int = 42,
) -> float:
    """
    5-fold cross-validated R² for RF or Ridge on target y.

    IMPORTANT: uses KFold with shuffle=True. Without shuffle, spatially ordered
    crown data produces severely biased splits (fold 1 = small crowns, fold 5 =
    large crowns), which causes spuriously negative R² values.

    model_type: 'rf' | 'ridge'
    """
    if not SKLEARN_OK:
        raise ImportError("scikit-learn is required for cv_r2()")

    from sklearn.model_selection import KFold
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler as _SS

    kf = KFold(n_splits=cv, shuffle=True, random_state=seed)

    if model_type == "rf":
        model = RandomForestRegressor(n_estimators=200, random_state=seed, n_jobs=-1)
    else:
        model = Pipeline([("scaler", _SS()), ("ridge", Ridge(alpha=1.0))])

    scores = cross_val_score(model, X, y, cv=kf, scoring="r2")
    return float(scores.mean())


# ── Full diagnostic for a feature group ───────────────────────────────────

def feature_group_diagnostic(
    features: np.ndarray,
    crown_area_m2: np.ndarray,
    agb_kg: np.ndarray,
    allometric_residuals: np.ndarray,
    feature_names: Optional[List[str]] = None,
    model_type: str = "rf",
    cv: int = 5,
    seed: int = 42,
) -> Dict:
    """
    Compute the full four-metric diagnostic profile for a feature group.

    Args:
        features:             (n, p) feature matrix
        crown_area_m2:        (n,) crown area
        agb_kg:               (n,) AGB labels
        allometric_residuals: (n,) residuals from allometric baseline
        feature_names:        optional list of p names
        model_type:           'rf' | 'ridge'
        cv:                   number of CV folds

    Returns:
        dict with PDS, RBIS (per-feature and group-PC1), LSI, GRI (if geometry col absent)
    """
    n, p = features.shape
    log_agb = np.log1p(agb_kg)
    log_area = np.log1p(crown_area_m2)

    # ── Per-feature PDS and RBIS ──────────────────────────────────────────
    per_feature = {}
    for i in range(p):
        fname = feature_names[i] if feature_names else f"f{i}"
        feat = features[:, i]
        per_feature[fname] = {
            "pds":  round(proxy_dependence_score(feat, log_area, log_agb), 4),
            "rbis": round(residual_biological_information_score(feat, allometric_residuals), 4),
            "r_area": round(float(np.corrcoef(feat, log_area)[0, 1]), 4),
            "r_agb":  round(float(np.corrcoef(feat, log_agb)[0, 1]), 4),
        }

    # ── Model-level LSI ───────────────────────────────────────────────────
    if SKLEARN_OK and n > cv * 2:
        r2_raw  = cv_r2(features, log_agb, model_type, cv, seed)
        r2_resid = cv_r2(features, allometric_residuals, model_type, cv, seed)
        lsi = leakage_sensitivity_index(r2_raw, r2_resid)
    else:
        r2_raw = r2_resid = lsi = float("nan")
        logger.warning("Skipped CV (sklearn unavailable or n too small)")

    return {
        "n_features": p,
        "n_samples": n,
        "model_type": model_type,
        "r2_raw_agb": round(r2_raw, 4),
        "r2_allometric_residuals": round(r2_resid, 4),
        "lsi": round(lsi, 4),
        "per_feature": per_feature,
    }


# ── Convenience: full paper diagnostic table ──────────────────────────────

def compute_diagnostic_table(
    feature_groups: Dict[str, np.ndarray],
    crown_area_m2: np.ndarray,
    agb_kg: np.ndarray,
    crown_diam_m: Optional[np.ndarray] = None,
    model_type: str = "rf",
    cv: int = 5,
    seed: int = 42,
) -> Dict:
    """
    Run the full diagnostic for multiple feature groups and return a summary dict.

    Args:
        feature_groups: {group_name: (n, p) feature matrix}
        crown_area_m2:  (n,)
        agb_kg:         (n,)
        crown_diam_m:   (n,) optional, improves allometric baseline
        model_type:     'rf' | 'ridge'

    Returns:
        {
          "allometric_baseline": {"r2": ..., "residual_std": ...},
          "gri": ...,          (computed from 'geometry' and 'spectral_only' groups if present)
          "groups": {group_name: {r2_raw, r2_residuals, lsi, per_feature}}
        }
    """
    allom_resid, allom_r2 = fit_allometric_baseline(crown_area_m2, agb_kg, crown_diam_m)
    log_agb = np.log1p(agb_kg)

    result = {
        "allometric_baseline": {
            "r2": round(allom_r2, 4),
            "residual_std_log_units": round(float(allom_resid.std()), 4),
            "note": (
                "Crown area (+diam if provided) explains this fraction of log-AGB "
                "variance via OLS allometric regression. Residuals are the genuine "
                "non-geometric AGB signal."
            ),
        },
        "groups": {},
    }

    for gname, feat_mat in feature_groups.items():
        if feat_mat.ndim == 1:
            feat_mat = feat_mat.reshape(-1, 1)
        diag = feature_group_diagnostic(
            feat_mat, crown_area_m2, agb_kg, allom_resid,
            model_type=model_type, cv=cv, seed=seed,
        )
        result["groups"][gname] = diag

    # GRI: requires both 'full' and 'spectral_only' groups
    if "full" in result["groups"] and "spectral_only" in result["groups"]:
        r2_full    = result["groups"]["full"]["r2_raw_agb"]
        r2_spec    = result["groups"]["spectral_only"]["r2_raw_agb"]
        result["gri"] = round(geometry_reliance_index(r2_full, r2_spec), 4)

    return result


def print_diagnostic_report(diag: Dict) -> None:
    """Print a human-readable diagnostic report."""
    base = diag["allometric_baseline"]
    print("\n=== ALLOMETRIC LEAKAGE DIAGNOSTIC REPORT ===")
    print(f"  Allometric R²     : {base['r2']:.4f}  "
          f"(crown geometry explains {base['r2']*100:.1f}% of AGB variance)")
    print(f"  Residual std      : {base['residual_std_log_units']:.4f} log-units  "
          f"(genuine non-geometric AGB signal)")

    if "gri" in diag:
        print(f"  Geometry Reliance : GRI = {diag['gri']:.3f}")

    print(f"\n  {'Feature Group':<22} {'R²_raw':>8} {'R²_resid':>9} {'LSI':>7}  Verdict")
    print("  " + "-" * 60)
    for gname, g in diag["groups"].items():
        lsi = g["lsi"]
        r2r = g["r2_raw_agb"]
        r2e = g["r2_allometric_residuals"]
        if np.isnan(lsi):
            verdict = "n/a"
        elif lsi >= 0.90:
            verdict = "PURE PROXY"
        elif lsi >= 0.60:
            verdict = "mostly proxy"
        elif lsi >= 0.30:
            verdict = "mixed"
        elif lsi >= 0.0:
            verdict = "mostly genuine"
        else:
            verdict = "GENUINE > PROXY"
        print(f"  {gname:<22} {r2r:>8.4f} {r2e:>9.4f} {lsi:>7.4f}  {verdict}")
    print()
