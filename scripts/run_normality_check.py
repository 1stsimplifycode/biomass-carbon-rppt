"""
Normality check on the allometric baseline residual (log-log OLS, area+diameter
vs. AGB), recomputed on current, post-coordinate-bug-fix data
(multimodal_features_v3.npz + gkvk_crowns_isprs.json, n=10,483). No synthetic
values.

Flagged as an open gap in archive/internal_process_docs/MISSING_EXPERIMENTS_CHECKLIST.md
item 16 ("formal normality test on the allometric residual") -- the manuscript's OLS
log-log baseline and its downstream Cohen's f^2 interpretation implicitly assume
approximately normal residuals, and this had not previously been checked directly.

Anderson-Darling is reported as the primary test: at n=10,483, scipy.stats.shapiro
issues "computed p-value may not be accurate" for N > 5000 (verified against the
installed scipy==1.17.1), while Anderson-Darling has no such sample-size caveat.
Shapiro-Wilk's statistic (not p-value) is reported alongside for continuity with
common practice, with that caveat stated explicitly.
"""
import json
import time
from pathlib import Path

import numpy as np
from scipy import stats

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.evaluation.leakage_metrics import fit_allometric_baseline


def main():
    t0 = time.time()
    d = np.load("outputs/gkvk/reports/multimodal_features_v3.npz", allow_pickle=True)
    agb_kg = d["y_agb"].astype(float)
    with open("outputs/gkvk/reports/gkvk_crowns_isprs.json", encoding="utf-8") as f:
        crowns = json.load(f)
    area_m2 = np.array([c["area_m2"] for c in crowns], dtype=float)
    diam_m = np.array([c["diameter_m"] for c in crowns], dtype=float)

    resid, r2 = fit_allometric_baseline(area_m2, agb_kg, diam_m)
    n = len(resid)
    print(f"n={n}  allometric baseline R2={r2:.4f}  residual mean={resid.mean():.6f}  sd={resid.std():.4f}")

    ad = stats.anderson(resid, dist="norm")
    ad_crit_5pct = float(ad.critical_values[np.where(ad.significance_level == 5.0)[0][0]])
    ad_reject_5pct = bool(ad.statistic > ad_crit_5pct)

    sh_stat, sh_p = stats.shapiro(resid)

    skew = float(stats.skew(resid))
    kurt = float(stats.kurtosis(resid))  # excess kurtosis, 0 = normal

    result = {
        "meta": {
            "n": int(n),
            "target": "allometric_baseline_residual (log-log OLS, area+diameter vs AGB)",
            "note": "scipy.stats.shapiro flags computed p-value as potentially inaccurate for N>5000; "
                    "Anderson-Darling is the primary test here for that reason.",
        },
        "anderson_darling": {
            "statistic": round(float(ad.statistic), 4),
            "critical_value_5pct": round(ad_crit_5pct, 4),
            "reject_normality_5pct": ad_reject_5pct,
            "critical_values_all": {f"{sl}pct": round(float(cv), 4)
                                     for sl, cv in zip(ad.significance_level, ad.critical_values)},
        },
        "shapiro_wilk": {
            "statistic": round(float(sh_stat), 6),
            "p_value": float(sh_p),
            "caveat": "N > 5000: scipy reports this p-value may not be accurate.",
        },
        "skewness": round(skew, 4),
        "excess_kurtosis": round(kurt, 4),
    }

    print(f"Anderson-Darling statistic={ad.statistic:.4f} (5% critical={ad_crit_5pct:.4f}, "
          f"reject normality at 5%={ad_reject_5pct})")
    print(f"Shapiro-Wilk statistic={sh_stat:.6f} p={sh_p:.4g} (caveat: N>5000)")
    print(f"skewness={skew:.4f}  excess kurtosis={kurt:.4f}")

    out_path = Path("outputs/gkvk/reports/normality_check.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nDone in {time.time()-t0:.1f}s. Saved to {out_path}")


if __name__ == "__main__":
    main()
