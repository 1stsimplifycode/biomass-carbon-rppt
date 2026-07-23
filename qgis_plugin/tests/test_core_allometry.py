"""Sanity checks for core/allometry.py's Jucker (2017) pantropical equation."""
import numpy as np
import pytest

from core.allometry import JUCKER_2017_A, JUCKER_2017_B, jucker_2017_agb_kg


def test_coefficients_match_manuscript_table_7():
    # MANUSCRIPT_DRAFT.md Table 7: "(for comparison) real Jucker et al.
    # (2017), single equation, no species split" row: a=-1.803, b=0.976.
    assert JUCKER_2017_A == pytest.approx(-1.803)
    assert JUCKER_2017_B == pytest.approx(0.976)


def test_agb_increases_monotonically_with_area():
    areas = np.array([5.0, 25.0, 50.0, 100.0, 200.0])
    agb = jucker_2017_agb_kg(areas)
    assert np.all(np.diff(agb) > 0)


def test_agb_matches_direct_log_log_formula():
    area = np.array([37.5])
    expected = np.exp(JUCKER_2017_A + JUCKER_2017_B * np.log(37.5))
    assert jucker_2017_agb_kg(area)[0] == pytest.approx(expected[0] if hasattr(expected, "__len__") else expected)


def test_handles_zero_or_negative_area_without_crashing():
    areas = np.array([0.0, -5.0, 10.0])
    agb = jucker_2017_agb_kg(areas)
    assert np.all(np.isfinite(agb))
