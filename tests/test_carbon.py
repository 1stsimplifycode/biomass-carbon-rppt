"""Unit tests for carbon conversion and uncertainty modules."""
import numpy as np
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.carbon.conversion import CarbonConverter, SPECIES_ALLOMETRY
from src.carbon.uncertainty import MonteCarloCarbonUncertainty
from src.carbon.aggregation import CarbonAggregator


class TestCarbonConverter:
    def setup_method(self):
        self.converter = CarbonConverter()

    def test_biomass_to_carbon_scalar(self):
        agb = np.array([100.0])
        c = self.converter.biomass_to_carbon(agb)
        assert c.shape == (1,)
        assert c[0] > 0

    def test_carbon_fraction_applied(self):
        agb = np.array([1000.0])
        c_no_bgb = self.converter.biomass_to_carbon(agb, include_bgb=False)
        c_with_bgb = self.converter.biomass_to_carbon(agb, include_bgb=True)
        assert c_with_bgb[0] > c_no_bgb[0]

    def test_species_specific_cf(self):
        agb = np.array([100.0, 100.0])
        c = self.converter.biomass_to_carbon(agb, species=["palm", "mango"], include_bgb=False)
        palm_cf = SPECIES_ALLOMETRY["palm"].cf
        mango_cf = SPECIES_ALLOMETRY["mango"].cf
        assert abs(c[0] - 100 * palm_cf) < 0.1
        assert abs(c[1] - 100 * mango_cf) < 0.1

    def test_crown_area_to_agb(self):
        areas = np.array([10.0, 100.0, 200.0])
        agb = self.converter.crown_area_to_agb(areas)
        assert agb.shape == (3,)
        assert (agb > 0).all()
        assert agb[2] > agb[0], "Larger crown should have more biomass"

    def test_co2_equivalent(self):
        c = np.array([100.0])
        co2 = self.converter.carbon_to_co2_equivalent(c)
        assert abs(co2[0] / c[0] - 44.0 / 12.0) < 0.01

    def test_carbon_density(self):
        c = np.array([1000.0, 2000.0])  # kg
        density = self.converter.carbon_density(c, total_area_m2=10000.0)
        expected = 3000 / 1000 / 1.0  # MgC/ha
        assert abs(density - expected) < 0.1


class TestMonteCarloCarbonUncertainty:
    def setup_method(self):
        self.mc = MonteCarloCarbonUncertainty(n_samples=1000, seed=42)

    def test_output_shape(self):
        areas = np.array([50.0, 100.0, 150.0])
        result = self.mc.propagate(areas, species=["palm", "mango", "other"])
        assert result.mean.shape == (3,)
        assert result.ci_lower.shape == (3,)
        assert result.ci_upper.shape == (3,)

    def test_ci_ordering(self):
        areas = np.array([100.0, 200.0])
        result = self.mc.propagate(areas)
        assert (result.ci_lower < result.mean).all()
        assert (result.mean < result.ci_upper).all()

    def test_sensitivity_analysis(self):
        sensitivity = self.mc.sensitivity_analysis(100.0, species="mango")
        assert "a" in sensitivity
        assert "b" in sensitivity
        assert "cf" in sensitivity
        assert all(v >= 0 for v in sensitivity.values())


class TestCarbonAggregator:
    def setup_method(self):
        self.agg = CarbonAggregator(pixel_size_m=1.0, grid_cell_m=50.0)

    def test_carbon_map_shape(self):
        n = 20
        x = np.random.randint(0, 200, n)
        y = np.random.randint(0, 200, n)
        c = np.random.uniform(10, 100, n)
        grid = self.agg.create_carbon_map(x, y, c, (0, 0, 200, 200))
        assert grid.ndim == 2
        assert (grid >= 0).all()

    def test_comparison_with_reference(self):
        result = self.agg.compare_with_reference(60.0, reference_range=(20.0, 120.0))
        assert result["within_reference_range"]

    def test_comparison_outside_reference(self):
        result = self.agg.compare_with_reference(5.0, reference_range=(20.0, 120.0))
        assert not result["within_reference_range"]
