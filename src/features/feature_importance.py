"""
Feature importance analysis for multi-modal biomass estimation.

Methods:
  1. Random Forest permutation importance (sklearn)
  2. SHAP TreeExplainer (Shapley Additive Explanations)
  3. Mutual Information (sklearn.feature_selection)
  4. Ablation study: leave-one-modality-out cross-validation

References:
  Lundberg S.M. & Lee S.I. (2017) "A Unified Approach to Interpreting Model
      Predictions." NIPS 2017. arXiv:1705.07874.
  Breiman L. (2001) "Random Forests." Machine Learning 45(1):5-32.
  Kraskov A. et al. (2004) "Estimating mutual information." Physical Review E.
  Gregorutti B. et al. (2017) "Correlation and variable importance in random
      forests." Statistics and Computing 27(3):659-678.
"""

from __future__ import annotations

import warnings
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.feature_selection import mutual_info_classif, mutual_info_regression
from sklearn.model_selection import KFold, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.inspection import permutation_importance


def compute_rf_importance(
    X: np.ndarray,
    y: np.ndarray,
    feature_names: List[str],
    task: str = "regression",
    n_estimators: int = 300,
    seed: int = 42,
) -> List[Dict]:
    """
    Compute built-in RF feature importance (Gini impurity) and permutation
    importance (val set). Returns list of dicts sorted by mean importance.

    Args:
        X:             (N, F) feature matrix
        y:             (N,) target (continuous or class labels)
        feature_names: F feature names
        task:          "regression" or "classification"
        n_estimators:  number of RF trees
        seed:          random seed

    Returns:
        List of {name, gini_importance, permutation_mean, permutation_std}
    """
    if task == "regression":
        model = RandomForestRegressor(
            n_estimators=n_estimators, max_depth=12, n_jobs=-1, random_state=seed
        )
    else:
        model = RandomForestClassifier(
            n_estimators=n_estimators, max_depth=12, n_jobs=-1, random_state=seed,
            class_weight="balanced",
        )

    scaler = StandardScaler()
    X_s = scaler.fit_transform(X)

    kf = KFold(n_splits=5, shuffle=True, random_state=seed)
    all_perm = np.zeros((5, X.shape[1]))

    for fold, (tr, te) in enumerate(kf.split(X_s)):
        model.fit(X_s[tr], y[tr])
        pi = permutation_importance(model, X_s[te], y[te], n_repeats=10, random_state=seed)
        all_perm[fold] = pi.importances_mean

    model.fit(X_s, y)
    gini = model.feature_importances_
    perm_mean = all_perm.mean(axis=0)
    perm_std = all_perm.std(axis=0)

    results = []
    for i, name in enumerate(feature_names):
        results.append({
            "name": name,
            "gini_importance": float(gini[i]),
            "permutation_mean": float(perm_mean[i]),
            "permutation_std": float(perm_std[i]),
            "rank_gini": 0,
            "rank_permutation": 0,
        })

    results.sort(key=lambda x: -x["gini_importance"])
    for rank, r in enumerate(results):
        r["rank_gini"] = rank + 1

    results.sort(key=lambda x: -x["permutation_mean"])
    for rank, r in enumerate(results):
        r["rank_permutation"] = rank + 1

    results.sort(key=lambda x: x["rank_gini"] + x["rank_permutation"])
    return results


def compute_shap_importance(
    X: np.ndarray,
    y: np.ndarray,
    feature_names: List[str],
    task: str = "regression",
    n_estimators: int = 200,
    max_samples: int = 2000,
    seed: int = 42,
) -> Tuple[np.ndarray, List[Dict]]:
    """
    Compute SHAP values using TreeExplainer on a RandomForest.

    Args:
        X:             (N, F) feature matrix
        y:             (N,) target
        feature_names: F feature names
        task:          "regression" or "classification"
        max_samples:   subsample X for speed (SHAP is O(N * T * D))
        seed:          random seed

    Returns:
        (shap_values [N, F], importance_list)
        importance_list: list of {name, shap_mean_abs, rank}
    """
    try:
        import shap
    except ImportError:
        warnings.warn("shap not installed: pip install shap")
        return np.zeros((len(X), X.shape[1])), []

    if task == "regression":
        model = RandomForestRegressor(
            n_estimators=n_estimators, max_depth=10, n_jobs=-1, random_state=seed
        )
    else:
        model = RandomForestClassifier(
            n_estimators=n_estimators, max_depth=10, n_jobs=-1, random_state=seed,
            class_weight="balanced",
        )

    scaler = StandardScaler()
    X_s = scaler.fit_transform(X)
    model.fit(X_s, y)

    # Subsample for SHAP efficiency
    rng = np.random.default_rng(seed)
    if len(X_s) > max_samples:
        idx = rng.choice(len(X_s), max_samples, replace=False)
        X_explain = X_s[idx]
    else:
        X_explain = X_s

    explainer = shap.TreeExplainer(model)
    shap_values = explainer.shap_values(X_explain)

    # For classification, shap_values is a list of arrays; take mean across classes
    if isinstance(shap_values, list):
        shap_arr = np.abs(np.array(shap_values)).mean(axis=0)
    else:
        shap_arr = np.abs(shap_values)

    mean_abs_shap = shap_arr.mean(axis=0)

    results = []
    for i, name in enumerate(feature_names):
        results.append({
            "name": name,
            "shap_mean_abs": float(mean_abs_shap[i]),
            "rank": 0,
        })
    results.sort(key=lambda x: -x["shap_mean_abs"])
    for rank, r in enumerate(results):
        r["rank"] = rank + 1

    # Return full shap array (unexpanded) for plotting
    return shap_arr, results


def compute_mutual_information(
    X: np.ndarray,
    y: np.ndarray,
    feature_names: List[str],
    task: str = "regression",
    seed: int = 42,
) -> List[Dict]:
    """
    Compute mutual information between each feature and the target.
    MI is non-parametric and captures non-linear relationships.
    """
    if task == "regression":
        mi = mutual_info_regression(X, y, random_state=seed)
    else:
        mi = mutual_info_classif(X, y.astype(int), random_state=seed)

    results = []
    for i, name in enumerate(feature_names):
        results.append({"name": name, "mutual_info": float(mi[i])})
    results.sort(key=lambda x: -x["mutual_info"])
    for rank, r in enumerate(results):
        r["rank"] = rank + 1
    return results


def ablation_study(
    modality_features: Dict[str, np.ndarray],
    y: np.ndarray,
    cv_folds: int = 5,
    task: str = "regression",
    seed: int = 42,
) -> Dict:
    """
    Leave-one-modality-out ablation: trains with all modalities except one,
    measures R² drop. Also trains with one modality only.

    Returns dict with:
      full_r2:          R² with all modalities
      leave_one_out:    {modality: delta_r2}  (positive = modality helps)
      single_modality:  {modality: r2}
    """
    if task == "regression":
        model_cls = RandomForestRegressor
        scoring = "r2"
    else:
        model_cls = RandomForestClassifier
        scoring = "balanced_accuracy"

    kf = KFold(n_splits=cv_folds, shuffle=True, random_state=seed)
    scaler = StandardScaler()

    X_all = np.hstack(list(modality_features.values()))
    X_all_s = scaler.fit_transform(X_all)

    model = model_cls(n_estimators=200, max_depth=12, n_jobs=-1, random_state=seed)
    full_scores = cross_val_score(model, X_all_s, y, cv=kf, scoring=scoring)
    full_r2 = float(full_scores.mean())

    leave_one_out = {}
    for omit_mod in modality_features:
        X_minus = np.hstack([v for k, v in modality_features.items() if k != omit_mod])
        X_minus_s = StandardScaler().fit_transform(X_minus)
        scores = cross_val_score(model, X_minus_s, y, cv=kf, scoring=scoring)
        leave_one_out[omit_mod] = {
            "r2_without": float(scores.mean()),
            "r2_std": float(scores.std()),
            "delta_r2": float(full_r2 - scores.mean()),
        }

    single = {}
    for mod, X_mod in modality_features.items():
        X_s = StandardScaler().fit_transform(X_mod)
        scores = cross_val_score(model, X_s, y, cv=kf, scoring=scoring)
        single[mod] = {
            "r2": float(scores.mean()),
            "r2_std": float(scores.std()),
        }

    return {
        "full_r2": full_r2,
        "full_r2_std": float(full_scores.std()),
        "leave_one_out": leave_one_out,
        "single_modality": single,
        "scoring": scoring,
    }


def rank_features_combined(
    rf_results: List[Dict],
    shap_results: List[Dict],
    mi_results: List[Dict],
    top_k: int = 20,
) -> List[Dict]:
    """
    Combine RF Gini, SHAP, and MI rankings into a consensus importance score.
    Uses Borda count: consensus_score = sum of (n_features - rank_i) across methods.
    """
    n = max(len(rf_results), len(shap_results), len(mi_results))
    combined: Dict[str, Dict] = {}

    for r in rf_results:
        combined[r["name"]] = {
            "name": r["name"],
            "rank_gini": r.get("rank_gini", n),
            "rank_permutation": r.get("rank_permutation", n),
            "gini_importance": r["gini_importance"],
        }

    for r in shap_results:
        if r["name"] not in combined:
            combined[r["name"]] = {"name": r["name"], "rank_gini": n, "rank_permutation": n}
        combined[r["name"]]["rank_shap"] = r.get("rank", n)
        combined[r["name"]]["shap_mean_abs"] = r["shap_mean_abs"]

    for r in mi_results:
        if r["name"] not in combined:
            combined[r["name"]] = {"name": r["name"], "rank_gini": n, "rank_permutation": n}
        combined[r["name"]]["rank_mi"] = r.get("rank", n)
        combined[r["name"]]["mutual_info"] = r["mutual_info"]

    # Borda score
    for name, d in combined.items():
        borda = (
            (n - d.get("rank_gini", n))
            + (n - d.get("rank_permutation", n))
            + (n - d.get("rank_shap", n))
            + (n - d.get("rank_mi", n))
        )
        d["borda_score"] = int(borda)

    ranked = sorted(combined.values(), key=lambda x: -x["borda_score"])
    for rank, r in enumerate(ranked):
        r["consensus_rank"] = rank + 1
    return ranked[:top_k]
