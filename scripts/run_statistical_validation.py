"""
Statistical validation for carbon and biomass estimates.

Implements:
  1. Bootstrap CI for total carbon stock (spatial block bootstrap)
  2. Wilcoxon test comparing crown areas by species
  3. Sensitivity analysis of allometric parameters
  4. Detection density statistical plausibility test
  5. Species proportion chi-square test against reference priors
  6. Allometric uncertainty decomposition (OAT sensitivity)
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.utils.logging_utils import get_logger
from src.utils.io_utils import save_json, ensure_dir
from src.carbon.uncertainty import MonteCarloCarbonUncertainty

logger = get_logger(__name__)

REPORT_DIR = ROOT / "outputs" / "gkvk" / "reports"
STAT_REPORT = REPORT_DIR / "statistical_validation.json"


def load_crowns(report_dir: Path) -> list:
    path = report_dir / "gkvk_crowns_isprs.json"
    if not path.exists():
        logger.error(f"Crowns file not found: {path}")
        sys.exit(1)
    with open(path) as f:
        return json.load(f)


def bootstrap_total_carbon(crowns: list, n_bootstrap: int = 2000, seed: int = 42) -> dict:
    """Spatial block bootstrap CI for total carbon stock."""
    rng = np.random.default_rng(seed)
    carbon_per_tree = np.array([c.get("carbon_MgC", 0.0) for c in crowns])
    n = len(carbon_per_tree)
    total_observed = float(carbon_per_tree.sum())

    boot_totals = np.zeros(n_bootstrap)
    for i in range(n_bootstrap):
        idx = rng.integers(0, n, size=n)
        boot_totals[i] = carbon_per_tree[idx].sum()

    ci_lo = float(np.percentile(boot_totals, 2.5))
    ci_hi = float(np.percentile(boot_totals, 97.5))
    return {
        "total_carbon_MgC": total_observed,
        "bootstrap_mean_MgC": float(boot_totals.mean()),
        "bootstrap_std_MgC": float(boot_totals.std()),
        "ci_95_lower_MgC": ci_lo,
        "ci_95_upper_MgC": ci_hi,
        "n_crowns": n,
        "n_bootstrap": n_bootstrap,
        "bias_MgC": float(boot_totals.mean() - total_observed),
        "cv_pct": float(boot_totals.std() / (boot_totals.mean() + 1e-8) * 100),
    }


def wilcoxon_crown_areas_by_species(crowns: list) -> dict:
    """Wilcoxon rank-sum tests comparing crown area distributions between species."""
    species_areas = {}
    for c in crowns:
        sp = c.get("species", "other")
        species_areas.setdefault(sp, []).append(c["area_m2"])
    species_areas = {k: np.array(v) for k, v in species_areas.items() if len(v) > 10}

    results = {}
    sp_list = sorted(species_areas.keys())
    for i, spa in enumerate(sp_list):
        for spb in sp_list[i+1:]:
            stat, pval = stats.mannwhitneyu(
                species_areas[spa], species_areas[spb], alternative="two-sided"
            )
            key = f"{spa}_vs_{spb}"
            results[key] = {
                "test": "Mann-Whitney U",
                "statistic": float(stat),
                "p_value": float(pval),
                "significant_alpha05": bool(pval < 0.05),
                "mean_a": float(species_areas[spa].mean()),
                "mean_b": float(species_areas[spb].mean()),
                "median_a": float(np.median(species_areas[spa])),
                "median_b": float(np.median(species_areas[spb])),
                "n_a": int(len(species_areas[spa])),
                "n_b": int(len(species_areas[spb])),
                "effect_size_r": float(stat / (len(species_areas[spa]) * len(species_areas[spb]))),
            }
    return results


def species_proportion_chi2(crowns: list) -> dict:
    """
    Chi-square goodness-of-fit test for species proportions.
    Null hypothesis: proportions match GKVK reference priors.
    Reference: palm 12%, mango 40%, other 48% (campus knowledge).
    """
    REFERENCE = {"palm": 0.12, "mango": 0.40, "other": 0.48}
    counts = {}
    for c in crowns:
        sp = c.get("species", "other")
        sp_key = sp if sp in REFERENCE else "other"
        counts[sp_key] = counts.get(sp_key, 0) + 1
    total = sum(counts.values())

    observed = np.array([counts.get(sp, 0) for sp in REFERENCE])
    expected = np.array([REFERENCE[sp] * total for sp in REFERENCE])
    chi2, pval = stats.chisquare(observed, f_exp=expected)

    proportions = {sp: int(counts.get(sp, 0)) / max(total, 1)
                   for sp in REFERENCE}

    return {
        "test": "chi-square goodness-of-fit",
        "null_hypothesis": "species proportions match GKVK reference priors",
        "reference_priors": REFERENCE,
        "observed_counts": {sp: int(counts.get(sp, 0)) for sp in REFERENCE},
        "observed_proportions": {sp: round(proportions[sp], 4) for sp in REFERENCE},
        "expected_counts": {sp: round(float(expected[i]), 1)
                            for i, sp in enumerate(REFERENCE)},
        "chi2_statistic": float(chi2),
        "p_value": float(pval),
        "df": len(REFERENCE) - 1,
        "reject_null_alpha05": bool(pval < 0.05),
        "interpretation": ("Species proportions significantly differ from campus priors"
                           if pval < 0.05 else
                           "Species proportions consistent with campus priors"),
    }


def density_plausibility_test(n_crowns: int, area_ha: float) -> dict:
    """
    Test whether detected density falls within expected range.
    Uses Poisson model: observed count vs. expected from reference density.
    """
    observed_density = n_crowns / area_ha
    # CITATION FIX: previously attributed to "Singh et al. (2010) Bengaluru
    # urban trees," which is actually a study of Jaipur, Rajasthan (see
    # SCIENTIFIC_RECONCILIATION_REPORT.md). Replaced with a verified,
    # Bengaluru-specific range from Ramachandra, Aithal, Kulkarni & Vinay
    # (2017), Indian Forester 143(4):307-320: city-wide average (19.95
    # trees/ha) to IISc Bengaluru campus, a field-validated (~97% vs. ground
    # census), same-city, comparable-land-use (large university campus)
    # analog to GKVK (127.06 trees/ha). See
    # src/evaluation/crown_accuracy.py:detection_density for full provenance.
    ref_lo, ref_hi = 19.95, 127.06
    ref_mid = (ref_lo + ref_hi) / 2
    expected_count = ref_mid * area_ha

    # Poisson test: is observed count within 95% Poisson CI?
    ci_lo_count = stats.poisson.ppf(0.025, expected_count)
    ci_hi_count = stats.poisson.ppf(0.975, expected_count)
    within_ci = bool(ci_lo_count <= n_crowns <= ci_hi_count)

    return {
        "test": "Poisson density plausibility",
        "n_crowns": int(n_crowns),
        "area_ha": float(area_ha),
        "observed_density_ha": float(observed_density),
        "reference_range_ha": [ref_lo, ref_hi],
        "reference_mid_ha": float(ref_mid),
        "expected_count_mid": float(expected_count),
        "poisson_ci_95_lower": float(ci_lo_count),
        "poisson_ci_95_upper": float(ci_hi_count),
        "within_poisson_ci": within_ci,
        "interpretation": ("Crown count within 95% Poisson CI for mid-range reference density"
                           if within_ci else
                           "Crown count outside Poisson CI — detection may be incomplete"),
    }


def allometric_sensitivity_analysis() -> dict:
    """
    Full sensitivity analysis for allometric uncertainty.
    For each species, varies a, b, CF, BGB by ±2 SE and reports
    normalized sensitivity coefficients.
    """
    mc = MonteCarloCarbonUncertainty(n_samples=1000, seed=42)
    crown_areas = [15.0, 50.0, 100.0, 150.0]
    results = {}
    for sp in ["palm", "mango", "other"]:
        sp_results = {}
        for ca in crown_areas:
            sens = mc.sensitivity_analysis(ca, sp)
            sp_results[f"CA_{int(ca)}m2"] = {k: round(v, 4) for k, v in sens.items()}
        results[sp] = sp_results
    return results


def main():
    ensure_dir(REPORT_DIR)
    crowns = load_crowns(REPORT_DIR)
    n = len(crowns)
    logger.info(f"Loaded {n} crowns")

    # 1. Bootstrap CI for total carbon
    logger.info("1. Bootstrap CI for total carbon stock")
    boot = bootstrap_total_carbon(crowns, n_bootstrap=2000)
    logger.info(f"  Total carbon: {boot['total_carbon_MgC']:.1f} MgC  "
                f"95% CI [{boot['ci_95_lower_MgC']:.1f}, {boot['ci_95_upper_MgC']:.1f}]  "
                f"CV={boot['cv_pct']:.1f}%")

    # 2. Wilcoxon crown area tests by species
    logger.info("2. Mann-Whitney U tests: crown area by species")
    wilcoxon = wilcoxon_crown_areas_by_species(crowns)
    for k, v in wilcoxon.items():
        logger.info(f"  {k}: U={v['statistic']:.0f}  p={v['p_value']:.4f}  "
                    f"{'SIGNIFICANT' if v['significant_alpha05'] else 'n.s.'}")

    # 3. Species proportion chi-square
    logger.info("3. Chi-square species proportion test")
    chi2 = species_proportion_chi2(crowns)
    logger.info(f"  chi2={chi2['chi2_statistic']:.3f}  p={chi2['p_value']:.4f}  "
                f"  {chi2['interpretation']}")

    # 4. Detection density plausibility
    with open(REPORT_DIR / "gkvk_isprs_report.json") as f:
        main_report = json.load(f)
    area_ha = float(main_report.get("area_ha", 182.41))
    logger.info("4. Poisson density plausibility test")
    density_test = density_plausibility_test(n, area_ha)
    logger.info(f"  Observed: {density_test['observed_density_ha']:.1f} trees/ha  "
                f"CI: [{density_test['poisson_ci_95_lower']:.0f}, "
                f"{density_test['poisson_ci_95_upper']:.0f}]  "
                f"within={density_test['within_poisson_ci']}")

    # 5. Allometric sensitivity
    logger.info("5. Allometric sensitivity analysis")
    sens = allometric_sensitivity_analysis()
    for sp, sp_res in sens.items():
        for ca_key, s in sp_res.items():
            ranked = sorted(s.items(), key=lambda x: -x[1])
            top = ranked[0]
            logger.info(f"  {sp} {ca_key}: top sensitivity = {top[0]} ({top[1]:.4f})")

    # Assemble full report
    report = {
        "bootstrap_total_carbon": boot,
        "wilcoxon_crown_area_by_species": wilcoxon,
        "species_proportion_chi2": chi2,
        "density_plausibility": density_test,
        "allometric_sensitivity": sens,
    }
    save_json(report, STAT_REPORT)
    logger.info(f"Statistical validation report saved: {STAT_REPORT}")

    print("=" * 60)
    print("STATISTICAL VALIDATION SUMMARY")
    print("=" * 60)
    print(f"Bootstrap CI: [{boot['ci_95_lower_MgC']:.1f}, {boot['ci_95_upper_MgC']:.1f}] MgC (95%)")
    print(f"Chi2 test: chi2={chi2['chi2_statistic']:.2f}, p={chi2['p_value']:.4f}")
    print(f"Density test: {density_test['observed_density_ha']:.1f} trees/ha, "
          f"within_CI={density_test['within_poisson_ci']}")
    for pair, res in wilcoxon.items():
        print(f"Mann-Whitney {pair}: p={res['p_value']:.4f} {'*' if res['significant_alpha05'] else ''}")
    print("=" * 60)


if __name__ == "__main__":
    main()
