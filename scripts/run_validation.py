"""
Phase 8: Comprehensive validation — k-fold CV, ablation studies, statistical tests.

Usage:
    python scripts/run_validation.py --use_synthetic
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from sklearn.model_selection import KFold

from src.models.regression.random_forest import RandomForestBiomassModel
from src.models.regression.xgboost_model import XGBoostBiomassModel
from src.models.regression.lightgbm_model import LightGBMBiomassModel
from src.evaluation.metrics import RegressionMetrics
from src.evaluation.ablation import AblationStudy
from src.evaluation.statistical_tests import StatisticalTests
from src.visualization.plots import plot_ablation_bar
from src.utils.io_utils import ensure_dir, save_json
from src.utils.logging_utils import get_logger

logger = get_logger(__name__, "experiments/logs/validation.log")


FEATURE_COLS = [
    "area_m2", "diameter_m", "circularity", "compactness", "elongation",
    "ndvi_mean", "ndvi_std", "evi_mean", "exg_mean",
    "species_id",
]


def load_data(csv_path: str, use_synthetic: bool):
    if use_synthetic or not Path(csv_path).exists():
        from scripts.generate_synthetic_data import save_biomass_table
        save_biomass_table("data/samples/biomass", n_trees=600)
        csv_path = "data/samples/biomass/biomass_features.csv"
    df = pd.read_csv(csv_path)
    feat_cols = [c for c in FEATURE_COLS if c in df.columns]
    return df[feat_cols].values.astype(np.float32), df["agb_kg"].values.astype(np.float32), feat_cols


def kfold_cv(X, y, cv=5):
    """Run k-fold CV on all three regressors and collect per-fold scores."""
    kf = KFold(n_splits=cv, shuffle=True, random_state=42)
    cv_scores = {
        "random_forest": [],
        "xgboost": [],
        "lightgbm": [],
    }

    for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
        X_tr, X_val = X[train_idx], X[val_idx]
        y_tr, y_val = y[train_idx], y[val_idx]

        rf = RandomForestBiomassModel()
        rf.fit(X_tr, y_tr)
        cv_scores["random_forest"].append(
            RegressionMetrics.compute_all(y_val, rf.predict(X_val))["r2"]
        )

        try:
            xgb = XGBoostBiomassModel()
            xgb.fit(X_tr, y_tr)
            cv_scores["xgboost"].append(
                RegressionMetrics.compute_all(y_val, xgb.predict(X_val))["r2"]
            )
        except Exception:
            cv_scores["xgboost"].append(np.nan)

        try:
            lgbm = LightGBMBiomassModel()
            lgbm.fit(X_tr, y_tr)
            cv_scores["lightgbm"].append(
                RegressionMetrics.compute_all(y_val, lgbm.predict(X_val))["r2"]
            )
        except Exception:
            cv_scores["lightgbm"].append(np.nan)

        logger.info(f"Fold {fold+1}/{cv}: RF={cv_scores['random_forest'][-1]:.4f}")

    return cv_scores


def run_ablation(X, y, feature_names):
    ablation = AblationStudy(
        metric_fn=lambda yt, yp: RegressionMetrics.compute_all(yt, yp)["r2"],
        higher_is_better=True,
    )

    ablations = {
        "full_model": [],
        "no_species": ["species_"],
        "no_spectral": ["ndvi_", "evi_", "exg_"],
        "geometry_only": ["ndvi_", "evi_", "exg_", "species_"],
    }

    results = ablation.run(
        X, y, feature_names,
        model_class=RandomForestBiomassModel,
        ablations=ablations,
        cv=5,
    )

    print("\n" + ablation.report())
    print("\nDelta from full model:", ablation.delta_table())
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/samples/biomass/biomass_features.csv")
    parser.add_argument("--use_synthetic", action="store_true")
    parser.add_argument("--cv", type=int, default=5)
    args = parser.parse_args()

    ensure_dir("outputs/reports")
    ensure_dir("outputs/figures")

    X, y, feature_names = load_data(args.csv, args.use_synthetic)
    logger.info(f"Validation dataset: {X.shape[0]} samples, {X.shape[1]} features")

    # 1. K-fold cross-validation
    logger.info(f"=== {args.cv}-Fold Cross-Validation ===")
    cv_scores = kfold_cv(X, y, cv=args.cv)

    cv_summary = {}
    print(f"\n=== {args.cv}-Fold CV Results (R²) ===")
    print(f"{'Model':<20} {'Mean':>8} {'Std':>8} {'Min':>8} {'Max':>8}")
    print("-" * 55)
    for model_name, scores in cv_scores.items():
        scores_arr = np.array([s for s in scores if not np.isnan(s)])
        if len(scores_arr) > 0:
            summary = {
                "mean": float(scores_arr.mean()),
                "std": float(scores_arr.std()),
                "min": float(scores_arr.min()),
                "max": float(scores_arr.max()),
                "scores": scores_arr.tolist(),
            }
            cv_summary[model_name] = summary
            print(f"{model_name:<20} {summary['mean']:>8.4f} {summary['std']:>8.4f} "
                  f"{summary['min']:>8.4f} {summary['max']:>8.4f}")

    # 2. Ablation study
    logger.info("=== Ablation Study ===")
    ablation_results = run_ablation(X, y, feature_names)
    plot_ablation_bar(ablation_results, metric_name="R²", save_name="ablation_study.png")

    # 3. Statistical tests (pairwise comparisons of CV scores)
    logger.info("=== Statistical Significance Tests ===")
    model_names = list(cv_scores.keys())
    stat_results = []
    for i in range(len(model_names)):
        for j in range(i + 1, len(model_names)):
            a, b = model_names[i], model_names[j]
            sa = [s for s in cv_scores[a] if not np.isnan(s)]
            sb = [s for s in cv_scores[b] if not np.isnan(s)]
            if len(sa) >= 2 and len(sb) >= 2 and len(sa) == len(sb):
                result = StatisticalTests.paired_ttest(sa, sb, a, b)
                stat_results.append(result)
                sig = "* significant" if result["significant"] else "not significant"
                logger.info(
                    f"{a} vs {b}: p={result['p_value']:.4f} ({sig}), "
                    f"winner={result['winner']}"
                )

    # 4. Bootstrap CI for best model
    rf_full = RandomForestBiomassModel()
    rf_full.fit(X[:int(0.8 * len(X))], y[:int(0.8 * len(X))])
    y_pred_test = rf_full.predict(X[int(0.8 * len(X)):])
    y_test = y[int(0.8 * len(X)):]

    from sklearn.metrics import r2_score
    point, lower, upper = StatisticalTests.bootstrap_ci(
        y_test, y_pred_test,
        metric_fn=r2_score,
        n_bootstrap=2000,
    )
    logger.info(f"Bootstrap R² CI (95%): {point:.4f} [{lower:.4f}, {upper:.4f}]")

    # Save all results
    validation_report = {
        "kfold_cv": cv_summary,
        "ablation_study": ablation_results,
        "statistical_tests": stat_results,
        "bootstrap_r2": {"point": point, "lower_95": lower, "upper_95": upper},
    }
    save_json(validation_report, "outputs/reports/validation_report.json")

    print(f"\n[OK] Full validation report saved to outputs/reports/validation_report.json")
    print(f"[OK] Ablation plot saved to outputs/figures/ablation_study.png")


if __name__ == "__main__":
    main()

