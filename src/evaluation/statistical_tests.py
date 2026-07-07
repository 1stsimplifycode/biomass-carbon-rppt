"""
Statistical significance testing for model comparisons.
Paired t-test, Wilcoxon signed-rank test, McNemar's test.
"""
from typing import Dict, List, Tuple

import numpy as np
from scipy import stats

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class StatisticalTests:
    """Wrapper around scipy statistical tests with readable output."""

    @staticmethod
    def paired_ttest(
        scores_a: List[float],
        scores_b: List[float],
        model_a: str = "Model A",
        model_b: str = "Model B",
        alpha: float = 0.05,
    ) -> Dict:
        """Paired t-test comparing two models on the same CV folds."""
        scores_a = np.array(scores_a)
        scores_b = np.array(scores_b)
        stat, p_value = stats.ttest_rel(scores_a, scores_b)
        significant = p_value < alpha
        return {
            "test": "paired_t_test",
            "model_a": model_a,
            "model_b": model_b,
            "mean_a": float(scores_a.mean()),
            "mean_b": float(scores_b.mean()),
            "t_statistic": float(stat),
            "p_value": float(p_value),
            "significant": significant,
            "alpha": alpha,
            "winner": model_a if scores_a.mean() > scores_b.mean() else model_b,
        }

    @staticmethod
    def wilcoxon_test(
        scores_a: List[float],
        scores_b: List[float],
        model_a: str = "Model A",
        model_b: str = "Model B",
        alpha: float = 0.05,
    ) -> Dict:
        """Wilcoxon signed-rank test (non-parametric alternative to paired t-test)."""
        scores_a = np.array(scores_a)
        scores_b = np.array(scores_b)
        stat, p_value = stats.wilcoxon(scores_a, scores_b)
        return {
            "test": "wilcoxon_signed_rank",
            "model_a": model_a,
            "model_b": model_b,
            "median_a": float(np.median(scores_a)),
            "median_b": float(np.median(scores_b)),
            "w_statistic": float(stat),
            "p_value": float(p_value),
            "significant": p_value < alpha,
            "alpha": alpha,
        }

    @staticmethod
    def mcnemar_test(
        preds_a: np.ndarray,
        preds_b: np.ndarray,
        y_true: np.ndarray,
        alpha: float = 0.05,
    ) -> Dict:
        """McNemar's test for comparing two classifiers."""
        a_correct = (preds_a == y_true)
        b_correct = (preds_b == y_true)
        n01 = int(((~a_correct) & b_correct).sum())
        n10 = int((a_correct & (~b_correct)).sum())
        # chi-square approximation
        chi2 = (abs(n01 - n10) - 1) ** 2 / (n01 + n10 + 1e-8)
        p_value = float(stats.chi2.sf(chi2, df=1))
        return {
            "test": "mcnemar",
            "n_a_wrong_b_right": n01,
            "n_a_right_b_wrong": n10,
            "chi2": float(chi2),
            "p_value": p_value,
            "significant": p_value < alpha,
        }

    @staticmethod
    def compare_models_table(
        model_scores: Dict[str, List[float]],
        alpha: float = 0.05,
    ) -> List[Dict]:
        """
        All-pairs paired t-test for a dict of {model_name: [cv_scores]}.
        Returns list of comparison dicts.
        """
        model_names = list(model_scores.keys())
        comparisons = []
        for i in range(len(model_names)):
            for j in range(i + 1, len(model_names)):
                a, b = model_names[i], model_names[j]
                result = StatisticalTests.paired_ttest(
                    model_scores[a], model_scores[b], a, b, alpha
                )
                comparisons.append(result)
        return comparisons

    @staticmethod
    def effect_size_cohens_d(scores_a: List[float], scores_b: List[float]) -> float:
        """Cohen's d effect size for paired scores."""
        diff = np.array(scores_a) - np.array(scores_b)
        return float(diff.mean() / (diff.std() + 1e-8))

    @staticmethod
    def bootstrap_ci(
        y_true: np.ndarray,
        y_pred: np.ndarray,
        metric_fn,
        n_bootstrap: int = 2000,
        ci: float = 0.95,
        seed: int = 42,
    ) -> Tuple[float, float, float]:
        """
        Bootstrap confidence interval for any metric function.
        Returns (point_estimate, ci_lower, ci_upper).
        """
        rng = np.random.default_rng(seed)
        n = len(y_true)
        scores = []
        for _ in range(n_bootstrap):
            idx = rng.integers(0, n, size=n)
            scores.append(metric_fn(y_true[idx], y_pred[idx]))
        alpha = 1 - ci
        lower = float(np.percentile(scores, 100 * alpha / 2))
        upper = float(np.percentile(scores, 100 * (1 - alpha / 2)))
        return float(metric_fn(y_true, y_pred)), lower, upper
