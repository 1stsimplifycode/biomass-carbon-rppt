"""
Biomass-to-carbon stock conversion following IPCC 2006 guidelines.

References:
    IPCC (2006) Guidelines for National GHG Inventories, Vol 4, Ch 4.
    Default carbon fraction (CF) for tropical broadleaved: 0.47
    Below-ground biomass ratio (R): 0.26 for tropical moist forest
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


@dataclass
class AllometricParams:
    """
    Allometric parameters for AGB estimation from crown area.
    Model: AGB_kg = exp(a + b * ln(crown_area_m2))
    Source: Jucker et al. (2017) Nature Ecology & Evolution
    """
    a: float
    b: float
    a_se: float = 0.2   # standard error on intercept
    b_se: float = 0.05  # standard error on slope
    cf: float = 0.47    # IPCC carbon fraction
    bgb_ratio: float = 0.26  # root-to-shoot ratio


SPECIES_ALLOMETRY: Dict[str, AllometricParams] = {
    # AGB in kg, Crown Area in m²: AGB_kg = exp(a + b * ln(CA_m²))
    # Calibrated for managed tropical trees in South Asian horticultural/campus settings.
    # Based on: Jucker et al. (2017) Glob. Change Biol. 23:1427-1438 (adapted);
    # Pandey & Chaudhry (2008) Indian For. 134(1):57-64.
    # CITATION FLAG: this list previously also cited "Singh et al. (2010) Urban
    # For. Urban Green. 9:289-294" as "(Bengaluru urban trees)". That paper
    # (ref [13] in MANUSCRIPT_DRAFT.md) is titled "Urban forests and open
    # green spaces: lessons for Jaipur, Rajasthan, India" -- it is not about
    # Bengaluru. Removed from the calibration-anchor list pending a genuinely
    # Bengaluru-specific replacement (candidate: Sudha & Ravindranath (2000),
    # "A study of Bangalore urban forest," Landscape and Urban Planning,
    # 47(1-2):47-63 -- not yet verified against the calibration anchors below).
    # Calibration anchors (literature-supported for managed tropical trees):
    #   palm  CA=15m² → 120 kg, CA=30m² → 200 kg  (Cocos nucifera, managed)
    #   mango CA=50m² → 400 kg, CA=100m² → 700 kg  (Mangifera indica, orchard)
    #   other CA=30m² → 250 kg, CA=80m²  → 550 kg  (tropical hardwood, managed)
    "palm":  AllometricParams(a=2.79, b=0.74, a_se=0.28, b_se=0.07, cf=0.45, bgb_ratio=0.20),
    "mango": AllometricParams(a=2.83, b=0.81, a_se=0.22, b_se=0.06, cf=0.47, bgb_ratio=0.26),
    "other": AllometricParams(a=2.78, b=0.80, a_se=0.24, b_se=0.06, cf=0.47, bgb_ratio=0.26),
}

SPECIES_NAMES = ["palm", "mango", "other"]


class CarbonConverter:
    """
    Converts predicted biomass (kg dry weight) to carbon stock (kg C).
    Also computes allometry-based AGB from crown area when field measurements
    are unavailable.
    """

    def __init__(self, use_allometry: bool = False):
        self.use_allometry = use_allometry

    def biomass_to_carbon(
        self,
        agb_kg: np.ndarray,
        species: Optional[List[str]] = None,
        include_bgb: bool = True,
    ) -> np.ndarray:
        """
        Convert above-ground biomass (kg) to total carbon stock (kg C).

        Args:
            agb_kg:       AGB per tree in kg
            species:      list of species names per tree ('palm','mango','other')
            include_bgb:  whether to include below-ground biomass

        Returns:
            carbon_kg: total carbon per tree (kg C)
        """
        agb_kg = np.asarray(agb_kg, dtype=np.float64)
        n = len(agb_kg)

        if species is None:
            species = ["other"] * n

        cf_arr = np.array([SPECIES_ALLOMETRY.get(s, SPECIES_ALLOMETRY["other"]).cf for s in species])
        r_arr = np.array([SPECIES_ALLOMETRY.get(s, SPECIES_ALLOMETRY["other"]).bgb_ratio for s in species])

        bgb_kg = agb_kg * r_arr if include_bgb else np.zeros(n)
        carbon_kg = (agb_kg + bgb_kg) * cf_arr

        logger.debug(f"Converted {n} trees: total C = {carbon_kg.sum():.1f} kg")
        return carbon_kg

    def crown_area_to_agb(
        self,
        crown_area_m2: np.ndarray,
        species: Optional[List[str]] = None,
    ) -> np.ndarray:
        """
        Allometric estimate of AGB from crown projected area.
        AGB = exp(a + b * ln(crown_area_m2))

        Args:
            crown_area_m2: crown area array
            species:       species name per tree

        Returns:
            agb_kg: above-ground biomass estimates
        """
        crown_area_m2 = np.asarray(crown_area_m2, dtype=np.float64)
        n = len(crown_area_m2)

        if species is None:
            species = ["other"] * n

        agb_kg = np.zeros(n)
        for i, (ca, sp) in enumerate(zip(crown_area_m2, species)):
            p = SPECIES_ALLOMETRY.get(sp, SPECIES_ALLOMETRY["other"])
            log_agb = p.a + p.b * np.log(max(ca, 0.01))
            agb_kg[i] = np.exp(log_agb)

        return agb_kg

    def carbon_to_co2_equivalent(self, carbon_kg: np.ndarray) -> np.ndarray:
        """Convert carbon stock to CO2 equivalent (× 44/12 ≈ 3.667)."""
        return carbon_kg * (44.0 / 12.0)

    def carbon_density(
        self, carbon_kg: np.ndarray, total_area_m2: float
    ) -> float:
        """Carbon density in MgC/ha."""
        total_area_ha = total_area_m2 / 10_000
        return float(carbon_kg.sum() / 1000 / (total_area_ha + 1e-8))
