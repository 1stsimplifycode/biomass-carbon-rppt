"""
Random Forest biomass regressor.
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import cross_val_score, KFold

from src.utils.io_utils import save_pickle, load_pickle
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class RandomForestBiomassModel:
    """
    Random Forest regressor for crown-to-biomass mapping.
    """

    def __init__(
        self,
        n_estimators: int = 200,
        max_depth: Optional[int] = None,
        min_samples_split: int = 5,
        min_samples_leaf: int = 2,
        n_jobs: int = -1,
        random_state: int = 42,
    ):
        self.model = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            min_samples_split=min_samples_split,
            min_samples_leaf=min_samples_leaf,
            n_jobs=n_jobs,
            random_state=random_state,
        )
        self.feature_names: List[str] = []

    def fit(
        self,
        X: np.ndarray,
        y: np.ndarray,
        feature_names: Optional[List[str]] = None,
    ) -> "RandomForestBiomassModel":
        if feature_names:
            self.feature_names = feature_names
        log_y = np.log1p(y)
        self.model.fit(X, log_y)
        logger.info(f"Random Forest trained on {X.shape[0]} samples, {X.shape[1]} features")
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        return np.expm1(self.model.predict(X))

    def cross_validate(self, X: np.ndarray, y: np.ndarray, cv: int = 5) -> Dict[str, float]:
        log_y = np.log1p(y)
        kf = KFold(n_splits=cv, shuffle=True, random_state=42)
        r2 = cross_val_score(self.model, X, log_y, cv=kf, scoring="r2")
        rmse = np.sqrt(-cross_val_score(self.model, X, log_y, cv=kf, scoring="neg_mean_squared_error"))
        return {"r2_mean": r2.mean(), "r2_std": r2.std(), "rmse_mean": rmse.mean(), "rmse_std": rmse.std()}

    def feature_importances(self) -> Dict[str, float]:
        names = self.feature_names if self.feature_names else [f"f{i}" for i in range(len(self.model.feature_importances_))]
        return dict(zip(names, self.model.feature_importances_))

    def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        save_pickle({"model": self.model, "feature_names": self.feature_names}, path)

    def load(self, path: str) -> None:
        data = load_pickle(path)
        self.model = data["model"]
        self.feature_names = data["feature_names"]
