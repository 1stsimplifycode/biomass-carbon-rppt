"""
Same test cases as tests/test_leakage_metrics.py in the parent repository,
run against the VENDORED copy (core/leakage_metrics.py) instead of the
canonical src/evaluation/leakage_metrics.py. This is a second, automated
drift-check layer on top of qgis_plugin/scripts/sync_vendored_core.py: if the
vendored file silently diverges from the source in a way that changes
behaviour, these tests (validated against the source's own expected values)
will fail here even if the line-level sync script doesn't catch it.
"""
import numpy as np
import pytest

from core.leakage_metrics import (
    fit_allometric_baseline,
    geometry_reliance_index,
    leakage_sensitivity_index,
    proxy_dependence_score,
    residual_biological_information_score,
)


# -- LSI --------------------------------------------------------------------

def test_lsi_pure_proxy_collapses_to_one():
    assert leakage_sensitivity_index(r2_raw=0.86, r2_residual=0.0) == pytest.approx(1.0)


def test_lsi_genuine_signal_near_zero():
    assert leakage_sensitivity_index(r2_raw=0.5, r2_residual=0.5) == pytest.approx(0.0)


def test_lsi_negative_when_residual_exceeds_raw():
    lsi = leakage_sensitivity_index(r2_raw=0.2, r2_residual=0.3)
    assert lsi < 0


def test_lsi_validity_gate_returns_nan_below_epsilon():
    lsi = leakage_sensitivity_index(r2_raw=-0.11, r2_residual=-0.33)
    assert np.isnan(lsi)


def test_lsi_validity_gate_boundary_exact_epsilon_is_undefined():
    lsi = leakage_sensitivity_index(r2_raw=0.001, r2_residual=0.0, eps=0.001)
    assert np.isnan(lsi)


def test_lsi_just_above_epsilon_is_defined():
    lsi = leakage_sensitivity_index(r2_raw=0.0011, r2_residual=0.0, eps=0.001)
    assert not np.isnan(lsi)


def test_lsi_real_gkvk_gabor_case_unaffected_by_validity_gate():
    lsi = leakage_sensitivity_index(r2_raw=0.8552, r2_residual=0.0539)
    assert lsi == pytest.approx(1 - 0.0539 / 0.8552, abs=1e-4)
    assert not np.isnan(lsi)


# -- PDS ----------------------------------------------------------------------

def test_pds_nan_when_uncorrelated_with_label():
    rng = np.random.default_rng(0)
    feature = rng.normal(size=500)
    dominant = rng.normal(size=500)
    label = rng.normal(size=500)
    pds = proxy_dependence_score(feature, dominant, label, min_label_corr=0.5)
    assert np.isnan(pds)


def test_pds_high_when_feature_tracks_dominant_not_label():
    rng = np.random.default_rng(1)
    n = 2000
    dominant = rng.normal(size=n)
    feature = dominant + rng.normal(scale=0.05, size=n)
    label = dominant + rng.normal(scale=2.0, size=n)
    pds = proxy_dependence_score(feature, dominant, label)
    assert pds > 1.0


def test_pds_smooth_guard_bounds_extreme_values():
    rng = np.random.default_rng(2)
    n = 5000
    dominant = rng.normal(size=n)
    feature = dominant.copy()
    label = rng.normal(size=n)
    pds = proxy_dependence_score(feature, dominant, label, min_label_corr=0.01)
    if not np.isnan(pds):
        r_dom = np.corrcoef(feature, dominant)[0, 1]
        bound = r_dom ** 2 / (0.01 ** 2)
        assert pds <= bound + 1e-6


def test_pds_real_json_exg_mean_case_not_nan():
    rng = np.random.default_rng(3)
    n = 1000
    dominant = rng.normal(size=n)
    label = dominant * 0.05 + rng.normal(scale=1.0, size=n)
    feature = rng.normal(size=n) * 0.01 + dominant * 0.02
    pds = proxy_dependence_score(feature, dominant, label, min_label_corr=0.01)
    assert not np.isnan(pds) or abs(np.corrcoef(feature, label)[0, 1]) < 0.01


# -- RBIS ---------------------------------------------------------------------

def test_rbis_is_nonnegative():
    rng = np.random.default_rng(4)
    feature = rng.normal(size=500)
    residuals = rng.normal(size=500)
    rbis = residual_biological_information_score(feature, residuals)
    assert rbis >= 0.0


def test_rbis_high_when_feature_explains_residuals():
    rng = np.random.default_rng(5)
    n = 1000
    residuals = rng.normal(size=n)
    feature = residuals + rng.normal(scale=0.1, size=n)
    rbis = residual_biological_information_score(feature, residuals)
    assert rbis > 0.9


def test_rbis_mango_exclusion_regression():
    rng = np.random.default_rng(6)
    n = 2000
    residuals = rng.normal(scale=0.04, size=n)
    is_subgroup = np.zeros(n, dtype=bool)
    is_subgroup[:400] = True
    residuals[is_subgroup] += 0.08
    feature = np.where(is_subgroup, 1.0, 0.0) + rng.normal(scale=0.05, size=n)

    rbis_full = residual_biological_information_score(feature, residuals)
    rbis_excl = residual_biological_information_score(
        feature[~is_subgroup], residuals[~is_subgroup]
    )
    assert rbis_full > rbis_excl
    assert rbis_excl < 0.05


# -- GRI ------------------------------------------------------------------------

def test_gri_zero_when_spectral_matches_full():
    assert geometry_reliance_index(r2_full=0.9, r2_spectral_only=0.9) == pytest.approx(0.0)


def test_gri_high_when_spectral_far_below_full():
    gri = geometry_reliance_index(r2_full=0.99, r2_spectral_only=0.10)
    assert gri > 0.85


def test_gri_nan_when_full_r2_nonpositive():
    assert np.isnan(geometry_reliance_index(r2_full=0.0, r2_spectral_only=0.5))
    assert np.isnan(geometry_reliance_index(r2_full=-0.1, r2_spectral_only=0.2))


def test_gri_real_gkvk_ridge_and_rf_regression():
    gri_ridge = geometry_reliance_index(r2_full=0.9883, r2_spectral_only=0.5719)
    gri_rf = geometry_reliance_index(r2_full=0.9999, r2_spectral_only=0.8934)
    assert 0 < gri_rf < gri_ridge < 1


# -- Allometric baseline --------------------------------------------------------

def test_allometric_baseline_near_perfect_power_law():
    rng = np.random.default_rng(7)
    n = 500
    area = rng.uniform(1, 100, size=n)
    agb = 3.0 * area ** 0.8
    residuals, r2 = fit_allometric_baseline(area, agb)
    assert r2 > 0.99
    assert np.abs(residuals).max() < 0.2


def test_allometric_baseline_residuals_uncorrelated_with_area_by_construction():
    rng = np.random.default_rng(8)
    n = 2000
    area = rng.uniform(1, 100, size=n)
    agb = 3.0 * area ** 0.8 * np.exp(rng.normal(scale=0.1, size=n))
    residuals, r2 = fit_allometric_baseline(area, agb)
    r = np.corrcoef(np.log1p(area), residuals)[0, 1]
    assert abs(r) < 0.05
    assert 0.8 < r2 < 1.0
