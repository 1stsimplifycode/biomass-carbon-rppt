"""
LightGBM biomass regressor — typically fastest and most memory-efficient.
"""
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
from sklearn.model_selection import KFold, cross_val_score

try:
    import lightgbm as lgb
    LGB_AVAILABLE = True
except ImportError:
    LGB_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class LightGBMBiomassModel:
    def __init__(
        self,
        n_estimators: int = 500,
        num_leaves: int = 63,
        max_depth: int = -1,
        learning_rate: float = 0.05,
        subsample: float = 0.8,
        colsample_bytree: float = 0.8,
        reg_alpha: float = 0.1,
        reg_lambda: float = 1.0,
        n_jobs: int = -1,
        random_state: int = 42,
        min_child_samples: int = 10,
    ):
        if not LGB_AVAILABLE:
            raise ImportError("lightgbm is required: pip install lightgbm")
        self.params = dict(
            n_estimators=n_estimators,
            num_leaves=num_leaves,
            max_depth=max_depth,
            learning_rate=learning_rate,
            subsample=subsample,
            colsample_bytree=colsample_bytree,
            reg_alpha=reg_alpha,
            reg_lambda=reg_lambda,
            n_jobs=n_jobs,
            random_state=random_state,
            min_child_samples=min_child_samples,
            verbose=-1,
        )
        self.model = lgb.LGBMRegressor(**self.params)
        self.feature_names: List[str] = []

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        X_val: Optional[np.ndarray] = None,
        y_val: Optional[np.ndarray] = None,
        feature_names: Optional[List[str]] = None,
    ) -> "LightGBMBiomassModel":
        if feature_names:
            self.feature_names = feature_names
        log_y = np.log1p(y)
        callbacks = [lgb.log_evaluation(100)]
        eval_set = None
        if X_val is not None and y_val is not None:
            eval_set = [(X_val, np.log1p(y_val))]
            callbacks.append(lgb.early_stopping(30, verbose=False))
        self.model.fit(
            X,
            log_y,
            eval_set=eval_set,
            callbacks=callbacks,
            feature_name=self.feature_names if self.feature_names else "auto",
        )
        logger.info(f"LightGBM trained on {X.shape[0]} samples")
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
        self.model.booster_.save_model(path)

    def load(self, path: str) -> None:
        self.model = lgb.LGBMRegressor()
        self.model._Booster = lgb.Booster(model_file=path)
