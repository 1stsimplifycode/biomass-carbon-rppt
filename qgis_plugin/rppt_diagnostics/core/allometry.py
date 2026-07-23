"""
Pantropical Jucker et al. (2017) crown-area-to-AGB equation, used ONLY as an
explicit, disclosed fallback when a user-supplied crown layer has no AGB
attribute field.

Coefficients (a=-1.803, b=0.976) are Jucker et al. (2017)'s own fitted,
non-species-specific pantropical equation -- see MANUSCRIPT_DRAFT.md Table 7,
which reports this equation "for comparison" against this repository's
site-calibrated, species-specific (a, b) coefficients in
src/carbon/conversion.py::SPECIES_ALLOMETRY. Those species-specific
coefficients are deliberately NOT used or vendored here: the manuscript
discloses their provenance as unverified (back-solved from a since-partially-
discredited literature anchor, Materials and Methods "AGB labels"), and using
them as a silent default for an arbitrary new site the plugin user supplies
would misrepresent an already-caveated, GKVK-specific construction as a
general one.

Using this fallback at all makes any RPPT diagnostic on the resulting AGB
label a tautology check (AGB is generated FROM crown area, so a feature that
proxies crown area will trivially show LSI≈1), not a genuine leakage
measurement -- this is surfaced as a mandatory warning at the call site
(algorithms/run_diagnostic_algorithm.py), not just documented here.
"""

import numpy as np

JUCKER_2017_A = -1.803
JUCKER_2017_B = 0.976


def jucker_2017_agb_kg(crown_area_m2: np.ndarray) -> np.ndarray:
    """AGB (kg) = exp(a + b * ln(crown_area_m2)), Jucker et al. (2017)."""
    area = np.asarray(crown_area_m2, dtype=np.float64)
    log_area = np.log(np.clip(area, 1e-6, None))
    return np.exp(JUCKER_2017_A + JUCKER_2017_B * log_area)
