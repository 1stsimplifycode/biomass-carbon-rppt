"""
Natural-language interpretation of RPPT diagnostic output, refactored out of
src/evaluation/leakage_metrics.py::print_diagnostic_report's inline verdict
thresholds into pure functions reusable for HTML/JSON/text report generation
(that function only ever printed to stdout). Thresholds (0.90/0.60/0.30/0.0)
are unchanged from the source -- see core/VENDORED_FROM.md.
"""

from __future__ import annotations

from typing import Dict

import numpy as np


def lsi_verdict(lsi: float) -> str:
    """Verdict label for a Leakage Sensitivity Index value (NaN -> 'n/a')."""
    if lsi is None or (isinstance(lsi, float) and np.isnan(lsi)):
        return "n/a"
    if lsi >= 0.90:
        return "PURE PROXY"
    if lsi >= 0.60:
        return "mostly proxy"
    if lsi >= 0.30:
        return "mixed"
    if lsi >= 0.0:
        return "mostly genuine"
    return "GENUINE > PROXY"


def lsi_sentence(group_name: str, lsi: float, r2_raw: float, r2_resid: float) -> str:
    """One human-readable sentence summarizing a feature group's diagnostic."""
    verdict = lsi_verdict(lsi)
    if verdict == "n/a":
        return (
            f"{group_name}: LSI undefined (R2_raw at or below the detection floor; "
            f"see Methods, 'validity gate')."
        )
    return (
        f"{group_name}: LSI={lsi:.3f} -> {verdict} "
        f"(R2_raw={r2_raw:.3f} on the raw AGB label, R2_resid={r2_resid:.3f} after "
        f"removing the allometric/geometric component)."
    )


def summarize_diagnostic(diag: Dict) -> Dict:
    """
    Build a report-ready summary: allometric baseline line, GRI line (if
    present), and one interpretation sentence per feature group, ordered as
    in the input diagnostic dict.
    """
    base = diag["allometric_baseline"]
    lines = [
        f"Allometric baseline R2={base['r2']:.4f} "
        f"(crown geometry explains {base['r2']*100:.1f}% of AGB variance).",
        f"Allometric residual std={base['residual_std_log_units']:.4f} log-units "
        f"(the genuine, non-geometric AGB signal any feature group is tested against).",
    ]
    if "gri" in diag:
        lines.append(f"Geometry Reliance Index (model-family-specific) = {diag['gri']:.3f}.")

    group_sentences = {}
    for gname, g in diag["groups"].items():
        sentence = lsi_sentence(gname, g["lsi"], g["r2_raw_agb"], g["r2_allometric_residuals"])
        group_sentences[gname] = sentence
        lines.append(sentence)

    return {"summary_lines": lines, "group_sentences": group_sentences}
