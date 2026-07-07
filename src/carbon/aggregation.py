"""
Spatial aggregation of tree-level carbon estimates into gridded maps and summaries.
"""
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

try:
    import geopandas as gpd
    from shapely.geometry import Point, box
    GEOPANDAS_AVAILABLE = True
except ImportError:
    GEOPANDAS_AVAILABLE = False

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


class CarbonAggregator:
    """
    Aggregates per-tree carbon estimates into spatial summaries.

    Outputs:
        - Grid-based carbon density map (MgC/ha)
        - Plot-level summary table
        - District/region summary
    """

    def __init__(self, pixel_size_m: float = 1.0, grid_cell_m: float = 100.0):
        """
        Args:
            pixel_size_m: native pixel resolution in metres
            grid_cell_m:  output grid cell size in metres for density map
        """
        self.pixel_size_m = pixel_size_m
        self.grid_cell_m = grid_cell_m

    def create_carbon_map(
        self,
        x_coords: np.ndarray,
        y_coords: np.ndarray,
        carbon_kg: np.ndarray,
        extent: Tuple[float, float, float, float],
    ) -> np.ndarray:
        """
        Rasterize tree-level carbon into a grid of carbon density (MgC/ha).

        Args:
            x_coords:  pixel x coordinate of each tree crown centroid
            y_coords:  pixel y coordinate of each tree crown centroid
            carbon_kg: carbon stock per tree (kg C)
            extent:    (x_min, y_min, x_max, y_max) in pixels

        Returns:
            grid: 2D array of MgC/ha per cell
        """
        x_min, y_min, x_max, y_max = extent
        cell_px = int(self.grid_cell_m / self.pixel_size_m)
        nx = int(np.ceil((x_max - x_min) / cell_px))
        ny = int(np.ceil((y_max - y_min) / cell_px))

        grid_kg = np.zeros((ny, nx), dtype=np.float64)
        cell_area_ha = (self.grid_cell_m ** 2) / 10_000

        for x, y, c in zip(x_coords, y_coords, carbon_kg):
            col = int((x - x_min) / cell_px)
            row = int((y - y_min) / cell_px)
            if 0 <= row < ny and 0 <= col < nx:
                grid_kg[row, col] += c

        grid_mgc_ha = grid_kg / 1000 / cell_area_ha
        return grid_mgc_ha

    def plot_summary(
        self,
        species: List[str],
        carbon_kg: np.ndarray,
        agb_kg: np.ndarray,
        plot_area_ha: float = 1.0,
    ) -> Dict:
        """Generate a plot-level summary table."""
        import pandas as pd

        df = pd.DataFrame({"species": species, "carbon_kg": carbon_kg, "agb_kg": agb_kg})
        summary = (
            df.groupby("species")
            .agg(
                n_trees=("carbon_kg", "count"),
                total_carbon_kg=("carbon_kg", "sum"),
                mean_carbon_kg=("carbon_kg", "mean"),
                total_agb_kg=("agb_kg", "sum"),
            )
            .reset_index()
        )
        summary["carbon_MgC_ha"] = summary["total_carbon_kg"] / 1000 / plot_area_ha
        summary["agb_Mg_ha"] = summary["total_agb_kg"] / 1000 / plot_area_ha

        total = {
            "n_trees": int(df.shape[0]),
            "total_carbon_kg": float(carbon_kg.sum()),
            "total_agb_kg": float(agb_kg.sum()),
            "carbon_MgC_ha": float(carbon_kg.sum() / 1000 / plot_area_ha),
            "agb_Mg_ha": float(agb_kg.sum() / 1000 / plot_area_ha),
        }
        return {"by_species": summary.to_dict(orient="records"), "total": total}

    def compare_with_reference(
        self,
        our_carbon_mgc_ha: float,
        reference_range: Tuple[float, float] = (20.0, 120.0),
        region: str = "tropical moist forest",
    ) -> Dict:
        """
        Compare our carbon density estimate against IPCC/literature references.
        """
        lo, hi = reference_range
        within = lo <= our_carbon_mgc_ha <= hi
        bias_pct = 100 * (our_carbon_mgc_ha - (lo + hi) / 2) / ((lo + hi) / 2)
        return {
            "our_estimate_MgC_ha": our_carbon_mgc_ha,
            "reference_range_MgC_ha": reference_range,
            "region": region,
            "within_reference_range": within,
            "bias_vs_midpoint_pct": round(bias_pct, 1),
        }
