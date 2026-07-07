"""
End-to-end allometric leakage diagnostic script.

Loads multimodal_features_v3.npz (51 features, n=10,483 crowns), computes the
allometric baseline, and produces the full four-metric diagnostic table
(PDS, RBIS, LSI, GRI) for every feature group used in the paper.

Output:
    outputs/gkvk/reports/leakage_diagnostics.json  — machine-readable results
    stdout                                          — human-readable report

Usage:
    python scripts/run_leakage_diagnostics.py
    python scripts/run_leakage_diagnostics.py --features v2   # with json_exg
    python scripts/run_leakage_diagnostics.py --model ridge   # faster, linear
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np

# Allow running from project root without install
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.evaluation.leakage_metrics import (
    compute_diagnostic_table,
    print_diagnostic_report,
)


# ── Feature group definitions ─────────────────────────────────────────────
# Actual NPZ column order for multimodal_features_v3.npz (51 features):
#   0–8   : cs_*        (9 colour-space features: HSV, Lab, YCbCr means)
#   9–20  : gabor_*     (12 Gabor texture features, 4 orientations × 3 scales)
#             9,12,15,18 = 21px  (6.3 m) — 0°, 135°, 45°, 90°
#            10,13,16,19 =  3px  (0.9 m) — 0°, 135°, 45°, 90°
#            11,14,17,20 =  8px  (2.4 m) — 0°, 135°, 45°, 90°
#   21–28 : geom_*      (8 geometry features: area, circ, diam, elong, axes, perim, solid)
#   29–34 : rgb_*       (6 RGB channel mean+std)
#   35–50 : vi_*        (15 VI features + json_exg_mean at index 50)

FEATURE_GROUPS_V3 = {
    # Gabor texture features (boundary-edge-density proxies)
    "gabor_21px":   [9, 12, 15, 18],            # 4 orientations, kernel=21px (6.3m)
    "gabor_3px":    [10, 13, 16, 19],           # 4 orientations, kernel=3px (0.9m)
    "gabor_8px":    [11, 14, 17, 20],           # 4 orientations, kernel=8px (2.4m)
    "gabor_all":    list(range(9, 21)),          # all 12 Gabor features
    # Vegetation indices (spectral, no geometry)
    "vi_ensemble":  list(range(35, 51)),         # 16 VI features (incl json_exg_mean)
    "vi_no_exg":    list(range(35, 50)),         # 15 VI without json_exg_mean
    "json_exg":     [50],                        # json_exg_mean alone
    # Explicit geometry (size proxies by construction)
    "geometry":     list(range(21, 29)),         # area, diam, circularity, etc.
    # RGB colour stats
    "rgb_colour":   list(range(29, 35)),         # mean/std per channel
    # Colour space features
    "colour_space": list(range(0, 9)),           # HSV, Lab, YCbCr
    # Full model (51 features)
    "full":         list(range(0, 51)),
    # Spectral only (no explicit geometry) — for GRI computation
    "spectral_only": list(range(0, 21)) + list(range(29, 51)),
}

FEATURE_GROUPS_V2_EXTRA = {}  # v3 already includes json_exg_mean at index 50


def load_features(npz_path: str) -> tuple:
    """Load feature matrix, AGB labels, crown areas, and crown diameters."""
    data = np.load(npz_path, allow_pickle=True)
    keys = list(data.keys())

    # Support both key conventions
    X      = data.get("X", data.get("features", None))
    if X is None:
        raise KeyError("NPZ has no 'X' or 'features' key. Keys: %s" % keys)

    agb_kg = data.get("y_agb", data.get("agb_kg", None))
    if agb_kg is None:
        raise KeyError("NPZ has no 'y_agb' or 'agb_kg' key. Keys: %s" % keys)

    # Load crown area from feature matrix using feature names
    feat_names = list(data.get("feature_names", []))
    area_m2 = diam_m = None
    for i, name in enumerate(feat_names):
        n = str(name)
        if "area" in n and area_m2 is None:
            area_m2 = X[:, i].astype(float)
        if "diameter" in n and diam_m is None:
            diam_m  = X[:, i].astype(float)

    # Fallback: load crown JSON for area/diameter
    if area_m2 is None:
        import json
        from pathlib import Path
        crowns_path = Path("outputs/gkvk/reports/gkvk_crowns_isprs.json")
        if crowns_path.exists():
            with open(crowns_path) as f:
                crowns = json.load(f)
            area_m2 = np.array([c["area_m2"]    for c in crowns], dtype=float)
            diam_m  = np.array([c["diameter_m"]  for c in crowns], dtype=float)
        else:
            raise FileNotFoundError("Could not find crown area data.")

    return X.astype(float), agb_kg.astype(float), area_m2, diam_m, keys


def build_feature_group_matrices(
    X: np.ndarray,
    groups: dict,
) -> dict:
    """Slice the full feature matrix into per-group sub-matrices."""
    result = {}
    n_cols = X.shape[1]
    for gname, idxs in groups.items():
        valid = [i for i in idxs if i < n_cols]
        if not valid:
            continue
        result[gname] = X[:, valid]
    return result


def main():
    parser = argparse.ArgumentParser(description="Allometric leakage diagnostics")
    parser.add_argument(
        "--features", choices=["v2", "v3"], default="v3",
        help="Feature set: v3=51 features (production), v2=59 features (with json_exg_mean)",
    )
    parser.add_argument(
        "--model", choices=["rf", "ridge"], default="rf",
        help="Model type for cross-validated R² (rf=Random Forest, ridge=Ridge regression)",
    )
    parser.add_argument(
        "--cv", type=int, default=5,
        help="Number of cross-validation folds (default: 5)",
    )
    parser.add_argument(
        "--output", type=str, default=None,
        help="Output JSON path (default: outputs/gkvk/reports/leakage_diagnostics_<model>.json "
             "-- per-model filename by default, since Ridge and RF results cannot coexist "
             "in the same file if it is overwritten each run; pass --output explicitly to "
             "override, e.g. for a throwaway smoke test).",
    )
    args = parser.parse_args()
    if args.output is None:
        args.output = f"outputs/gkvk/reports/leakage_diagnostics_{args.model}.json"

    # ── Load features ─────────────────────────────────────────────────────
    version = args.features
    npz_path = f"outputs/gkvk/reports/multimodal_features_{version}.npz"
    print(f"Loading {npz_path} ...")
    try:
        X, agb_kg, area_m2, diam_m, _ = load_features(npz_path)
    except FileNotFoundError:
        print(f"ERROR: {npz_path} not found. Run the GKVK pipeline first:")
        print("  python scripts/run_gkvk_multimodal.py")
        sys.exit(1)

    print(f"  n={len(agb_kg):,} crowns, {X.shape[1]} features loaded.")

    # ── Build feature group matrices ──────────────────────────────────────
    groups = dict(FEATURE_GROUPS_V3)
    if version == "v2" and X.shape[1] > 51:
        groups["json_exg_mean"] = [51]

    group_matrices = build_feature_group_matrices(X, groups)
    if not group_matrices:
        print("ERROR: No valid feature groups found. Check NPZ column count.")
        sys.exit(1)

    # ── Run diagnostic ────────────────────────────────────────────────────
    print(f"Running diagnostic ({args.model}, {args.cv}-fold CV) ...")
    diag = compute_diagnostic_table(
        feature_groups=group_matrices,
        crown_area_m2=area_m2,
        agb_kg=agb_kg,
        crown_diam_m=diam_m,
        model_type=args.model,
        cv=args.cv,
        seed=42,
    )

    # ── Print report ──────────────────────────────────────────────────────
    print_diagnostic_report(diag)

    # Paper result cross-check
    gabor = diag["groups"].get("gabor_all", {})
    vi    = diag["groups"].get("vi_ensemble", {})
    base  = diag["allometric_baseline"]
    print("=== PAPER RESULTS CROSS-CHECK ===")
    print(f"  Allometric R² (area+diam): {base['r2']:.4f}  [expected: ~0.9976]")
    if gabor:
        print(f"  Gabor all -- R2_raw: {gabor['r2_raw_agb']:.4f}  "
              f"R2_resid: {gabor['r2_allometric_residuals']:.4f}  "
              f"LSI: {gabor['lsi']:.4f}")
        print(f"             [expected: R2_raw~0.715, R2_resid~-0.002, LSI~1.000]")
    if vi:
        print(f"  VI all    -- R2_raw: {vi['r2_raw_agb']:.4f}  "
              f"R2_resid: {vi['r2_allometric_residuals']:.4f}  "
              f"LSI: {vi['lsi']:.4f}")
        print(f"             [expected: R2_raw~0.373, R2_resid~+0.498, LSI~-0.335]")
    if "gri" in diag:
        print(f"  GRI (full vs spectral_only): {diag['gri']:.4f}  [expected: ~0.107]")
    print()

    # ── Save JSON ─────────────────────────────────────────────────────────
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(diag, f, indent=2, default=str)
    print(f"Results saved to {out_path}")


if __name__ == "__main__":
    main()
