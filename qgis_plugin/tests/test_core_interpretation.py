"""Tests for core/interpretation.py's verdict thresholds, which must match
src/evaluation/leakage_metrics.py::print_diagnostic_report's inline logic
(0.90/0.60/0.30/0.0 boundaries) exactly, since that's the source of truth
these were extracted from."""
import numpy as np

from core.interpretation import lsi_sentence, lsi_verdict, summarize_diagnostic


def test_verdict_boundaries():
    assert lsi_verdict(0.95) == "PURE PROXY"
    assert lsi_verdict(0.90) == "PURE PROXY"
    assert lsi_verdict(0.89) == "mostly proxy"
    assert lsi_verdict(0.60) == "mostly proxy"
    assert lsi_verdict(0.59) == "mixed"
    assert lsi_verdict(0.30) == "mixed"
    assert lsi_verdict(0.29) == "mostly genuine"
    assert lsi_verdict(0.0) == "mostly genuine"
    assert lsi_verdict(-0.01) == "GENUINE > PROXY"


def test_verdict_nan_is_not_applicable():
    assert lsi_verdict(float("nan")) == "n/a"
    assert lsi_verdict(np.nan) == "n/a"


def test_sentence_mentions_verdict_and_r2_values():
    s = lsi_sentence("gabor_all", 0.93, r2_raw=0.22, r2_resid=0.04)
    assert "PURE PROXY" in s
    assert "0.220" in s or "0.22" in s
    assert "gabor_all" in s


def test_sentence_handles_nan_lsi():
    s = lsi_sentence("json_exg", float("nan"), r2_raw=-0.01, r2_resid=0.3)
    assert "undefined" in s.lower()


def test_summarize_diagnostic_structure():
    diag = {
        "allometric_baseline": {"r2": 0.996, "residual_std_log_units": 0.03},
        "gri": 0.42,
        "groups": {
            "geometry": {"lsi": 0.98, "r2_raw_agb": 0.99, "r2_allometric_residuals": 0.02},
            "vi_ensemble": {"lsi": -0.1, "r2_raw_agb": 0.2, "r2_allometric_residuals": 0.25},
        },
    }
    s = summarize_diagnostic(diag)
    assert "summary_lines" in s and "group_sentences" in s
    assert set(s["group_sentences"].keys()) == {"geometry", "vi_ensemble"}
    assert any("GRI" in line or "Geometry Reliance" in line for line in s["summary_lines"])
