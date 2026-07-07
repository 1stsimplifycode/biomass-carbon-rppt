"""
Phase 7: Estimate carbon stocks from predicted biomass.
Applies IPCC conversion factors and Monte Carlo uncertainty propagation.

Usage:
    python scripts/estimate_carbon.py --use_synthetic
    python scripts/estimate_carbon.py --biomass_csv outputs/tree_predictions.csv
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np
import pandas as pd

from src.carbon.conversion import CarbonConverter
from src.carbon.uncertainty import MonteCarloCarbonUncertainty
from src.carbon.aggregation import CarbonAggregator
from src.visualization.plots import plot_carbon_map, plot_uncertainty_violin
from src.utils.io_utils import ensure_dir, save_json
from src.utils.logging_utils import get_logger

logger = get_logger(__name__, "experiments/logs/carbon_estimation.log")


def generate_synthetic_tree_predictions(n_trees: int = 300) -> pd.DataFrame:
    """Simulate tree-level outputs from the full pipeline."""
    np.random.seed(42)
    species_options = ["palm", "mango", "other"]
    species = np.random.choice(species_options, n_trees, p=[0.3, 0.4, 0.3])
    crown_area_m2 = np.random.uniform(20, 250, n_trees)

    converter = CarbonConverter()
    agb_kg = converter.crown_area_to_agb(crown_area_m2, species.tolist())
    agb_kg += np.random.normal(0, agb_kg * 0.15)  # 15% noise
    agb_kg = np.maximum(agb_kg, 1.0)

    return pd.DataFrame({
        "tree_id": range(n_trees),
        "x_pixel": np.random.randint(0, 1000, n_trees),
        "y_pixel": np.random.randint(0, 1000, n_trees),
        "species": species,
        "crown_area_m2": crown_area_m2,
        "agb_kg_predicted": agb_kg,
    })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--biomass_csv", default=None)
    parser.add_argument("--use_synthetic", action="store_true")
    parser.add_argument("--biomass_rmse", type=float, default=20.0,
                        help="Biomass model RMSE in kg for uncertainty propagation")
    parser.add_argument("--n_mc_samples", type=int, default=5000,
                        help="Monte Carlo samples for uncertainty")
    parser.add_argument("--plot_area_ha", type=float, default=10.0)
    parser.add_argument("--output_dir", default="outputs")
    args = parser.parse_args()

    ensure_dir("outputs/maps")
    ensure_dir("outputs/reports")
    ensure_dir("outputs/figures")

    # Load or generate tree predictions
    if args.biomass_csv and Path(args.biomass_csv).exists() and not args.use_synthetic:
        df = pd.read_csv(args.biomass_csv)
        logger.info(f"Loaded {len(df)} tree predictions from {args.biomass_csv}")
    else:
        logger.info("Using synthetic tree predictions for carbon estimation demo")
        df = generate_synthetic_tree_predictions(n_trees=500)

    logger.info(f"Processing {len(df)} trees...")

    species = df["species"].tolist()
    crown_area_m2 = df["crown_area_m2"].values
    agb_kg = df["agb_kg_predicted"].values

    # Step 1: Biomass → Carbon conversion
    converter = CarbonConverter()
    carbon_kg = converter.biomass_to_carbon(agb_kg, species, include_bgb=True)
    df["carbon_kg"] = carbon_kg

    total_carbon_kg = carbon_kg.sum()
    carbon_density = converter.carbon_density(carbon_kg, args.plot_area_ha * 10_000)
    co2_eq = converter.carbon_to_co2_equivalent(carbon_kg).sum()

    logger.info(f"Total carbon: {total_carbon_kg / 1000:.2f} MgC")
    logger.info(f"Carbon density: {carbon_density:.2f} MgC/ha")
    logger.info(f"CO2 equivalent: {co2_eq / 1000:.2f} Mg CO2e")

    # Step 2: Monte Carlo uncertainty
    logger.info(f"Running Monte Carlo uncertainty ({args.n_mc_samples} samples)...")
    mc = MonteCarloCarbonUncertainty(n_samples=args.n_mc_samples)
    uncertainty = mc.propagate(
        crown_area_m2=crown_area_m2,
        predicted_agb_kg=agb_kg,
        biomass_rmse=args.biomass_rmse,
        species=species,
        include_bgb=True,
    )

    df["carbon_mean_kg"] = uncertainty.mean
    df["carbon_std_kg"] = uncertainty.std
    df["carbon_ci_lower_kg"] = uncertainty.ci_lower
    df["carbon_ci_upper_kg"] = uncertainty.ci_upper

    total_ci_lower = uncertainty.ci_lower.sum() / 1000  # MgC
    total_ci_upper = uncertainty.ci_upper.sum() / 1000  # MgC
    logger.info(
        f"Total carbon: {total_carbon_kg/1000:.2f} MgC "
        f"(95% CI: {total_ci_lower:.2f} – {total_ci_upper:.2f} MgC)"
    )

    # Step 3: Spatial aggregation → carbon density map
    aggregator = CarbonAggregator(pixel_size_m=1.0, grid_cell_m=50.0)
    x_coords = df["x_pixel"].values
    y_coords = df["y_pixel"].values
    extent = (0, 0, x_coords.max() + 10, y_coords.max() + 10)

    carbon_grid = aggregator.create_carbon_map(x_coords, y_coords, carbon_kg, extent)
    np.save("outputs/maps/carbon_density.npy", carbon_grid)
    logger.info(f"Carbon density map: {carbon_grid.shape}, mean={carbon_grid.mean():.1f} MgC/ha")

    # Step 4: Plot
    plot_carbon_map(carbon_grid, save_name="carbon_density_map.png")
    plot_uncertainty_violin(
        uncertainty.mean, uncertainty.ci_lower, uncertainty.ci_upper,
        species, save_name="carbon_uncertainty_violin.png"
    )

    # Step 5: Plot-level summary
    summary = aggregator.plot_summary(
        species, carbon_kg, agb_kg, plot_area_ha=args.plot_area_ha
    )

    # Step 6: Sensitivity analysis
    sp_for_sa = "mango"
    ca_for_sa = float(np.median(crown_area_m2))
    sensitivity = mc.sensitivity_analysis(ca_for_sa, species=sp_for_sa)
    logger.info(f"Sensitivity analysis ({sp_for_sa}, CA={ca_for_sa:.1f}m²): {sensitivity}")

    # Step 7: Comparison with IPCC reference
    comparison = aggregator.compare_with_reference(
        carbon_density,
        reference_range=(20.0, 120.0),
        region="tropical moist forest",
    )

    # Save comprehensive report
    report = {
        "n_trees": len(df),
        "total_carbon_MgC": round(total_carbon_kg / 1000, 3),
        "carbon_density_MgC_ha": round(carbon_density, 3),
        "total_co2_equivalent_Mg": round(co2_eq / 1000, 3),
        "uncertainty_95ci_MgC": {
            "lower": round(total_ci_lower, 3),
            "upper": round(total_ci_upper, 3),
        },
        "summary_by_species": summary,
        "sensitivity_analysis": sensitivity,
        "comparison_with_ipcc": comparison,
    }

    save_json(report, "outputs/reports/carbon_estimation_report.json")
    df.to_csv("outputs/reports/tree_carbon_estimates.csv", index=False)

    print("\n=== Carbon Estimation Results ===")
    print(f"Trees processed:         {len(df)}")
    print(f"Total AGB:               {agb_kg.sum() / 1000:.2f} Mg dry weight")
    print(f"Total carbon:            {total_carbon_kg / 1000:.2f} MgC")
    print(f"Carbon density:          {carbon_density:.2f} MgC/ha")
    print(f"CO2 equivalent:          {co2_eq / 1000:.2f} Mg CO2e")
    print(f"95% CI (total):          {total_ci_lower:.2f} – {total_ci_upper:.2f} MgC")
    print(f"Within IPCC reference:   {comparison['within_reference_range']}")
    print(f"\n[OK] Report saved to outputs/reports/carbon_estimation_report.json")
    print(f"[OK] Carbon map saved to outputs/maps/carbon_density.npy")


if __name__ == "__main__":
    main()

