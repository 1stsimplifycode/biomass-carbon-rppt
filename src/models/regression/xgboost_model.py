"""
XGBoost biomass regressor with hyperparameter tuning support.
"""
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
from sklearn.model_selection import KFold, cross_val_score

try:
    import xgboost as xgb
    XGB_AVAILABLE = True
except ImportError:
    XGB_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class XGBoostBiomassModel:
    def __init__(
        self,
        n_estimators: int = 500,
        max_depth: int = 6,
        learning_rate: float = 0.05,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
        reg_alpha: float = 0.1,
        reg_lambda: float = 1.0,
        n_jobs: int = -1,
        random_state: int = 42,
    ):
        if not XGB_AVAILABLE:
            raise ImportError("xgboost is required: pip install xgboost")
        self.params = dict(
            n_estimators=n_estimators,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=subsample,
            colsample_bytree=colsample_bytree,
            reg_alpha=reg_alpha,
            reg_lambda=reg_lambda,
            n_jobs=n_jobs,
            random_state=random_state,
            tree_method="hist",
        )
        self.model = xgb.XGBRegressor(**self.params)
        self.feature_names: List[str] = []

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        eval_set=None,
        feature_names: Optional[List[str]] = None,
    ) -> "XGBoostBiomassModel":
        if feature_names:
            self.feature_names = feature_names
        log_y = np.log1p(y)
        callbacks = []
        try:
            callbacks.append(xgb.callback.EarlyStopping(rounds=30, metric_name="rmse"))
        except Exception:
            pass
        self.model.fit(
            X,
            log_y,
            eval_set=[(X, log_y)] if eval_set is None else eval_set,
            verbose=100,
        )
        logger.info(f"XGBoost trained on {X.shape[0]} samples")
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.expm1(self.model.predict(X))

    def cross_validate(self, X: np.ndarray, y: np.ndarray, cv: int = 5) -> Dict[str, float]:
        log_y = np.log1p(y)
        kf = KFold(n_splits=cv, shuffle=True, random_state=42)
        r2 = cross_val_score(self.model, X, log_y, cv=kf, scoring="r2")
        rmse = np.sqrt(-cross_val_score(self.model, X, log_y, cv=kf, scoring="neg_mean_squared_error"))
        return {"r2_mean": r2.mean(), "r2_std": r2.std(), "rmse_mean": rmse.mean()}

    def feature_importances(self) -> Dict[str, float]:
        imp = self.model.feature_importances_
        names = self.feature_names if self.feature_names else [f"f{i}" for i in range(len(imp))]
        return dict(zip(names, imp))

    def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.model.save_model(path)

    def load(self, path: str) -> None:
        self.model.load_model(path)
