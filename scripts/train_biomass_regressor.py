"""
Phase 6: Train biomass regression models (RF, XGBoost, LightGBM).
Also generates crown metrics and spectral features from detections.

Usage:
    python scripts/train_biomass_regressor.py --use_synthetic
    python scripts/train_biomass_regressor.py --csv data/processed/tree_features.csv
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score, KFold
from sklearn.preprocessing import StandardScaler

from src.models.regression.random_forest import RandomForestBiomassModel
from src.models.regression.xgboost_model import XGBoostBiomassModel
from src.models.regression.lightgbm_model import LightGBMBiomassModel
from src.evaluation.metrics import RegressionMetrics
from src.visualization.plots import (
    plot_feature_importances,
    plot_regression_scatter,
    plot_training_history,
)
from src.utils.io_utils import ensure_dir, save_json
from src.utils.logging_utils import get_logger

logger = get_logger(__name__, "experiments/logs/biomass_regression.log")

FEATURE_COLS = [
    "area_m2", "diameter_m", "circularity", "compactness", "elongation",
    "ndvi_mean", "ndvi_std", "evi_mean", "exg_mean",
    "species_id",
]
TARGET_COL = "agb_kg"


def load_or_generate_data(csv_path: str, use_synthetic: bool):
    path = Path(csv_path)
    if path.exists() and not use_synthetic:
        df = pd.read_csv(path)
        logger.info(f"Loaded {len(df)} samples from {csv_path}")
    else:
        logger.info("Generating synthetic biomass data...")
        from scripts.generate_synthetic_data import save_biomass_table
        save_biomass_table("data/samples/biomass", n_trees=800)
        df = pd.read_csv("data/samples/biomass/biomass_features.csv")

    feat_cols = [c for c in FEATURE_COLS if c in df.columns]
    X = df[feat_cols].values.astype(np.float32)
    y = df[TARGET_COL].values.astype(np.float32)
    return X, y, feat_cols


def evaluate_model(model, X_train, y_train, X_test, y_test, feature_names, model_name):
    model.fit(X_train, y_train, feature_names=feature_names)
    y_pred = model.predict(X_test)
    metrics = RegressionMetrics.compute_all(y_test, y_pred)
    logger.info(f"[{model_name}] R²={metrics['r2']:.4f} | RMSE={metrics['rmse']:.2f} | MAE={metrics['mae']:.2f}")

    # Scatter plot
    plot_regression_scatter(
        y_test, y_pred,
        metric_str=f"R²={metrics['r2']:.3f}, RMSE={metrics['rmse']:.1f} kg",
        save_name=f"biomass_scatter_{model_name}.png",
    )

    # Feature importances
    try:
        importances = model.feature_importances()
        plot_feature_importances(importances, save_name=f"feature_importance_{model_name}.png")
    except Exception:
        pass

    # Cross-validation
    cv_results = model.cross_validate(X_train, y_train, cv=5)
    logger.info(f"[{model_name}] CV R²: {cv_results['r2_mean']:.4f} ± {cv_results['r2_std']:.4f}")

    return {**metrics, **{f"cv_{k}": v for k, v in cv_results.items()}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/samples/biomass/biomass_features.csv")
    parser.add_argument("--use_synthetic", action="store_true")
    parser.add_argument("--test_size", type=float, default=0.2)
    parser.add_argument("--output_dir", default="outputs/models")
    args = parser.parse_args()

    ensure_dir(args.output_dir)
    ensure_dir("outputs/reports")
    ensure_dir("outputs/figures")

    X, y, feature_names = load_or_generate_data(args.csv, args.use_synthetic)
    logger.info(f"Dataset: {X.shape[0]} trees, {X.shape[1]} features")
    logger.info(f"AGB range: {y.min():.1f} – {y.max():.1f} kg, mean={y.mean():.1f} kg")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=42
    )

    all_results = {}

    # 1. Random Forest
    logger.info("=== Random Forest ===")
    rf = RandomForestBiomassModel(n_estimators=200)
    results_rf = evaluate_model(rf, X_train, y_train, X_test, y_test, feature_names, "random_forest")
    rf.save(f"{args.output_dir}/random_forest_biomass.pkl")
    all_results["random_forest"] = results_rf

    # 2. XGBoost
    logger.info("=== XGBoost ===")
    try:
        xgb = XGBoostBiomassModel(n_estimators=300)
        results_xgb = evaluate_model(xgb, X_train, y_train, X_test, y_test, feature_names, "xgboost")
        xgb.save(f"{args.output_dir}/xgboost_biomass.json")
        all_results["xgboost"] = results_xgb
    except Exception as e:
        logger.error(f"XGBoost failed: {e}")

    # 3. LightGBM
    logger.info("=== LightGBM ===")
    try:
        lgbm = LightGBMBiomassModel(n_estimators=300)
        results_lgbm = evaluate_model(lgbm, X_train, y_train, X_test, y_test, feature_names, "lightgbm")
        lgbm.save(f"{args.output_dir}/lightgbm_biomass.txt")
        all_results["lightgbm"] = results_lgbm
    except Exception as e:
        logger.error(f"LightGBM failed: {e}")

    save_json(all_results, "outputs/reports/biomass_regression_results.json")

    print("\n=== Biomass Regression Model Comparison ===")
    print(f"{'Model':<20} {'R²':>8} {'RMSE':>10} {'MAE':>10} {'MAPE%':>10}")
    print("-" * 62)
    for model_name, r in all_results.items():
        print(
            f"{model_name:<20} "
            f"{r.get('r2', 0):>8.4f} "
            f"{r.get('rmse', 0):>10.2f} "
            f"{r.get('mae', 0):>10.2f} "
            f"{r.get('mape_pct', 0):>10.1f}"
        )

    best_model = max(all_results.items(), key=lambda x: x[1].get("r2", 0))
    print(f"\n[OK] Best model: {best_model[0]} (R²={best_model[1]['r2']:.4f})")
    print(f"[OK] Results saved to outputs/reports/biomass_regression_results.json")


if __name__ == "__main__":
    main()

