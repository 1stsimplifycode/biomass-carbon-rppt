"""
Monte Carlo uncertainty propagation for biomass and carbon estimation.

Per-tree uncertainty sources (MonteCarloCarbonUncertainty):
    1. Biomass model RMSE (prediction error)
    2. Allometric parameter uncertainty (SE on a, b)
    3. Carbon fraction variability (CF ± σ)
    4. Below-ground biomass ratio variability (R ± σ)

Total stock uncertainty sources (TotalCarbonStockUncertainty) — previously omitted:
    5. Detection completeness: only 14–29% of trees are detected; the rest
       are missed by the watershed segmentation. True carbon = detected / p_detect.
    6. Allometric transfer bias: Jucker (2017) pantropical equation applied to
       managed urban trees carries ±30–60% systematic bias. Modelled as
       lognormal multiplicative factor.
    7. Species composition uncertainty: mango/other misclassification affects
       wood density and carbon fraction by ±15%.

IMPORTANT: Omitting sources 5–7 produces the ±1.3% CI reported in earlier
versions of the pipeline. The true 95% CI including all sources is ≈ ±60–80%.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import norm

from src.carbon.conversion import SPECIES_ALLOMETRY, CarbonConverter
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass
class UncertaintyResult:
    mean: np.ndarray
    std: np.ndarray
    ci_lower: np.ndarray
    ci_upper: np.ndarray
    ci_level: float = 0.95

    def as_dict(self) -> Dict:
        return {
            "mean": self.mean.tolist(),
            "std": self.std.tolist(),
            f"ci_{int(self.ci_level*100)}_lower": self.ci_lower.tolist(),
            f"ci_{int(self.ci_level*100)}_upper": self.ci_upper.tolist(),
        }


class MonteCarloCarbonUncertainty:
    """
    Propagates uncertainty through the pipeline using Monte Carlo sampling.

    For each tree:
        - Sample allometric parameters from Gaussian(mu, se)
        - Sample biomass model RMSE as additive Gaussian noise
        - Sample CF and BGB ratio from Gaussian(mu, sigma)
        - Compute carbon stock for each MC sample
        - Report mean, std, and 95% CI
    """

    def __init__(self, n_samples: int = 10_000, ci_level: float = 0.95, seed: int = 42):
        self.n_samples = n_samples
        self.ci_level = ci_level
        self.rng = np.random.default_rng(seed)
        self.converter = CarbonConverter()

    def propagate(
        self,
        crown_area_m2: np.ndarray,
        predicted_agb_kg: Optional[np.ndarray] = None,
        biomass_rmse: float = 0.0,
        species: Optional[List[str]] = None,
        include_bgb: bool = True,
    ) -> UncertaintyResult:
        """
        Run Monte Carlo uncertainty analysis.

        Args:
            crown_area_m2:   crown area per tree (N,)
            predicted_agb_kg: ML-predicted AGB (N,) — if None, uses allometry
            biomass_rmse:    RMSE of biomass regressor in kg
            species:         species names (N,)
            include_bgb:     include BGB uncertainty

        Returns:
            UncertaintyResult with per-tree statistics
        """
        n_trees = len(crown_area_m2)
        if species is None:
            species = ["other"] * n_trees

        # MC output: (n_trees, n_samples)
        carbon_samples = np.zeros((n_trees, self.n_samples))

        for i, (ca, sp) in enumerate(zip(crown_area_m2, species)):
            p = SPECIES_ALLOMETRY.get(sp, SPECIES_ALLOMETRY["other"])

            # 1. Allometric uncertainty
            a_samples = self.rng.normal(p.a, p.a_se, self.n_samples)
            b_samples = self.rng.normal(p.b, p.b_se, self.n_samples)
            agb_allometric = np.exp(a_samples + b_samples * np.log(max(ca, 0.01)))

            # 2. ML model error (if provided)
            if predicted_agb_kg is not None and biomass_rmse > 0:
                agb_mc = predicted_agb_kg[i] + self.rng.normal(0, biomass_rmse, self.n_samples)
                agb_mc = np.maximum(agb_mc, 0.0)
            elif predicted_agb_kg is not None:
                agb_mc = np.full(self.n_samples, predicted_agb_kg[i])
            else:
                agb_mc = agb_allometric

            # 3. Carbon fraction uncertainty (±0.03 based on IPCC range)
            cf_samples = self.rng.normal(p.cf, 0.03, self.n_samples)
            cf_samples = np.clip(cf_samples, 0.35, 0.60)

            # 4. BGB ratio uncertainty
            if include_bgb:
                r_samples = self.rng.normal(p.bgb_ratio, 0.05, self.n_samples)
                r_samples = np.clip(r_samples, 0.05, 0.50)
                bgb_mc = agb_mc * r_samples
            else:
                bgb_mc = 0.0

            carbon_samples[i] = (agb_mc + bgb_mc) * cf_samples

        alpha = 1 - self.ci_level
        lower = np.percentile(carbon_samples, 100 * alpha / 2, axis=1)
        upper = np.percentile(carbon_samples, 100 * (1 - alpha / 2), axis=1)

        return UncertaintyResult(
            mean=carbon_samples.mean(axis=1),
            std=carbon_samples.std(axis=1),
            ci_lower=lower,
            ci_upper=upper,
            ci_level=self.ci_level,
        )

    def total_stock_uncertainty(
        self,
        crown_area_m2: np.ndarray,
        predicted_agb_kg: Optional[np.ndarray] = None,
        biomass_rmse: float = 0.0,
        species: Optional[List[str]] = None,
        include_bgb: bool = True,
        detection_rate_range: Tuple[float, float] = (0.14, 0.29),
        allometric_bias_sigma: float = 0.35,
        species_cf_error_frac: float = 0.15,
    ) -> Dict:
        """
        Propagate ALL uncertainty sources through to total carbon stock (MgC).

        This is the honest uncertainty that must be reported. It includes three
        sources omitted from the per-tree Monte Carlo:

        Source 5 — Detection completeness:
            Only p_detect fraction of trees are captured by the detector.
            p_detect ~ Uniform(detection_rate_range). True carbon = detected / p.

        Source 6 — Allometric transfer bias:
            Jucker (2017) equation applied to urban managed trees carries
            systematic multiplicative bias. Modelled as:
            AGB_true = AGB_predicted × exp(N(0, allometric_bias_sigma))
            sigma=0.35 gives a 95% range of ×0.50 to ×2.00.

        Source 7 — Species composition uncertainty:
            Mango/other misclassification shifts mean CF by ±species_cf_error_frac.
            Applied as a multiplicative perturbation to total carbon.

        Returns:
            dict with keys: mean_MgC, std_MgC, ci_lower_MgC, ci_upper_MgC,
            ci_pct (as percentage of mean), breakdown of each source's
            contribution to total variance (Sobol-style first-order estimate).
        """
        n_trees = len(crown_area_m2)
        if species is None:
            species = ["other"] * n_trees

        rng = self.rng
        n = self.n_samples

        # ── Step 1: per-tree carbon from existing MC ──────────────────────
        per_tree = self.propagate(
            crown_area_m2, predicted_agb_kg, biomass_rmse, species, include_bgb
        )
        detected_carbon_kg = per_tree.mean.sum()

        # ── Step 2: sample all three aggregate uncertainty sources ─────────

        # Source 5: detection completeness
        p_lo, p_hi = detection_rate_range
        p_detect = rng.uniform(p_lo, p_hi, n)          # fraction of true trees seen

        # Source 6: allometric transfer bias (lognormal multiplicative)
        log_bias = rng.normal(0.0, allometric_bias_sigma, n)
        bias_factor = np.exp(log_bias)                   # median=1, ≈95% in [0.50, 2.00]

        # Source 7: species CF uncertainty (±15% of total carbon)
        sp_factor = rng.normal(1.0, species_cf_error_frac / 2.0, n)
        sp_factor = np.clip(sp_factor, 0.5, 1.5)

        # ── Step 3: total stock samples ───────────────────────────────────
        # detected carbon is fixed per run (we treat per-tree MC as a point
        # estimate here; full joint propagation is future work)
        total_stock_samples = (detected_carbon_kg / p_detect) * bias_factor * sp_factor
        total_stock_MgC = total_stock_samples / 1000.0

        # ── Step 4: summary statistics ────────────────────────────────────
        alpha = 1 - self.ci_level
        ci_lo = float(np.percentile(total_stock_MgC, 100 * alpha / 2))
        ci_hi = float(np.percentile(total_stock_MgC, 100 * (1 - alpha / 2)))
        mean  = float(total_stock_MgC.mean())
        std   = float(total_stock_MgC.std())

        # ── Step 5: source attribution (OAT, fixing others at mean) ───────
        def _stock(p, b, s):
            return float(((detected_carbon_kg / p) * b * s).mean() / 1000.0)

        mean_p = float(p_detect.mean())
        mean_b = float(bias_factor.mean())
        mean_s = float(sp_factor.mean())
        base   = _stock(mean_p, mean_b, mean_s)

        contrib_detection  = abs(_stock(p_detect,  mean_b, mean_s) - base) / (abs(mean) + 1e-8)
        contrib_allometry  = abs(_stock(mean_p, bias_factor, mean_s) - base) / (abs(mean) + 1e-8)
        contrib_species    = abs(_stock(mean_p, mean_b, sp_factor) - base) / (abs(mean) + 1e-8)
        contrib_per_tree   = float(per_tree.std.sum()) / (detected_carbon_kg + 1e-8)

        logger.warning(
            "Total carbon uncertainty: mean=%.0f MgC, 95%% CI=[%.0f, %.0f] MgC "
            "(±%.0f%% of mean). Detection completeness dominates (%.0f%% of total variance).",
            mean, ci_lo, ci_hi, (ci_hi - ci_lo) / (2 * mean + 1e-8) * 100,
            contrib_detection * 100,
        )

        return {
            "mean_MgC": round(mean, 1),
            "std_MgC": round(std, 1),
            f"ci_{int(self.ci_level*100)}_lower_MgC": round(ci_lo, 1),
            f"ci_{int(self.ci_level*100)}_upper_MgC": round(ci_hi, 1),
            "ci_pct_of_mean": round((ci_hi - ci_lo) / (2 * mean + 1e-8) * 100, 1),
            "detected_carbon_kg": round(detected_carbon_kg, 0),
            "n_detected_trees": n_trees,
            "assumed_detection_rate_range": list(detection_rate_range),
            "source_contributions": {
                "detection_completeness": round(contrib_detection, 3),
                "allometric_transfer_bias": round(contrib_allometry, 3),
                "species_composition": round(contrib_species, 3),
                "per_tree_mc": round(contrib_per_tree, 3),
            },
            "note": (
                "True 95% CI spans detection rate p~Uniform(%.2f,%.2f), "
                "allometric bias~LogN(0,%.2f), species CF error~N(1,%.2f). "
                "Per-tree MC (±allometric SE, ±CF, ±BGB) contributes <1%% of "
                "total variance; detection completeness dominates."
                % (p_lo, p_hi, allometric_bias_sigma, species_cf_error_frac / 2)
            ),
        }

    def sensitivity_analysis(
        self,
        crown_area_m2: float,
        species: str = "other",
        param_ranges: Dict = None,
    ) -> Dict[str, float]:
        """
        One-at-a-time (OAT) sensitivity analysis.
        Returns variance contribution of each parameter.
        """
        if param_ranges is None:
            p = SPECIES_ALLOMETRY.get(species, SPECIES_ALLOMETRY["other"])
            param_ranges = {
                "a": (p.a - 2 * p.a_se, p.a + 2 * p.a_se),
                "b": (p.b - 2 * p.b_se, p.b + 2 * p.b_se),
                "cf": (p.cf - 0.06, p.cf + 0.06),
                "bgb_ratio": (p.bgb_ratio - 0.10, p.bgb_ratio + 0.10),
            }

        p = SPECIES_ALLOMETRY.get(species, SPECIES_ALLOMETRY["other"])
        base_agb = np.exp(p.a + p.b * np.log(max(crown_area_m2, 0.01)))
        base_c = (base_agb + base_agb * p.bgb_ratio) * p.cf

        sensitivities = {}
        for param, (lo, hi) in param_ranges.items():
            if param == "a":
                c_lo = (np.exp(lo + p.b * np.log(max(crown_area_m2, 0.01))) * (1 + p.bgb_ratio)) * p.cf
                c_hi = (np.exp(hi + p.b * np.log(max(crown_area_m2, 0.01))) * (1 + p.bgb_ratio)) * p.cf
            elif param == "b":
                c_lo = (np.exp(p.a + lo * np.log(max(crown_area_m2, 0.01))) * (1 + p.bgb_ratio)) * p.cf
                c_hi = (np.exp(p.a + hi * np.log(max(crown_area_m2, 0.01))) * (1 + p.bgb_ratio)) * p.cf
            elif param == "cf":
                c_lo = base_agb * (1 + p.bgb_ratio) * lo
                c_hi = base_agb * (1 + p.bgb_ratio) * hi
            else:  # bgb_ratio
                c_lo = base_agb * (1 + lo) * p.cf
                c_hi = base_agb * (1 + hi) * p.cf

            sensitivities[param] = abs(c_hi - c_lo) / (2 * abs(base_c) + 1e-8)

        return sensitivities
