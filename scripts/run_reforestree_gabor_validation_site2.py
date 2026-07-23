"""
Second real ReforesTree site Gabor-proxy validation: Flora Pluas RGB, extending
the single-site (Carlos Vera Guevara) real Gabor test in
run_reforestree_gabor_validation.py to a genuinely different farm/site, not
just another tile of the same site.

Rules followed (same as the first-site script):
  1. Downloaded exactly TWO real tiles (not the full 555 MB orthomosaic, not the
     7.5 GB archive) via remotezip partial ZIP access, from Zenodo record 6813783:
     tiles/Flora Pluas RGB/Flora Pluas RGB_12_7600_7600_11600_11600.png (44 real
     field-measured crowns) and Flora Pluas RGB_6_3800_3800_7800_7800.png (43 real
     field-measured crowns) -- the two tiles at this site with the most real
     (diameter>0, non-imputed) crowns.
  2. GSD computed from the real Flora Pluas RGB.tfw world file (also downloaded via
     remotezip, not estimated): pixel size 8.73544e-08 / 8.78757e-08 degrees in
     x/y, converted to meters using the true longitude scale factor at this site's
     latitude (-2.229 deg): GSD = 0.00972 m/px (~1.0 cm/px, same resolution class
     as Carlos Vera Guevara's 1.19 cm/px, both real drone imagery).
  3. Only crowns with a genuine (non-imputed) field-measured diameter are used,
     same diameter>0 filter as the first-site script and Table IV.
  4. Crown-relative kernel sizes are recomputed for THIS site's own median crown
     diameter (not reused from Carlos Vera Guevara), following the same
     kernel/diameter ratio methodology (0.09, 0.24, 0.63) established in Section
     IV-C, since crown-relative kernels calibrated to one site are not meaningful
     applied unchanged to a different site's crown-size distribution.

Gabor features use the exact same function as GKVK and the first ReforesTree
site (src.features.spectral_bank.SpectralBank.compute_gabor_bank).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.features.spectral_bank import SpectralBank
from src.evaluation.leakage_metrics import (
    fit_allometric_baseline, leakage_sensitivity_index,
    proxy_dependence_score, residual_biological_information_score,
)

from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

RANDOM_STATE = 42
SITE = "Flora Pluas RGB"
TILES = [
    {"index": 12, "path": "outputs/reforestree_real/tiles/Flora Pluas RGB/Flora Pluas RGB_12_7600_7600_11600_11600.png",
     "x0": 7600, "y0": 7600, "size": 4000},
    {"index": 6, "path": "outputs/reforestree_real/tiles/Flora Pluas RGB/Flora Pluas RGB_6_3800_3800_7800_7800.png",
     "x0": 3800, "y0": 3800, "size": 4000},
]
GSD_M_PER_PX = 0.00972  # real measurement from Flora Pluas RGB.tfw, converted deg->m at this site's true latitude


def r2_score_np(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_true.mean()) ** 2)
    return 1.0 - ss_res / (ss_tot + 1e-12)


def extract_gabor_features(patch_rgb_uint8, wavelengths):
    sb = SpectralBank([])
    R = patch_rgb_uint8[:, :, 0].astype(np.float32) / 255.0
    G = patch_rgb_uint8[:, :, 1].astype(np.float32) / 255.0
    B = patch_rgb_uint8[:, :, 2].astype(np.float32) / 255.0
    gray = 0.299 * R + 0.587 * G + 0.114 * B
    if min(gray.shape) < max(wavelengths):
        return None, None
    gabor_arr, names = sb.compute_gabor_bank(gray, n_orientations=4, wavelengths=wavelengths)
    return gabor_arr.reshape(-1, gabor_arr.shape[-1]).mean(axis=0), names


def main():
    result = {"meta": {
        "site": f"{SITE} (ReforesTree, Ecuador) -- SECOND real site, distinct farm from "
                "the Carlos Vera Guevara result in run_reforestree_gabor_validation.py",
        "tiles": [t["path"] for t in TILES],
        "gsd_m_per_px": GSD_M_PER_PX,
        "gsd_source": "Flora Pluas RGB.tfw (real TIFF world file, downloaded via remotezip "
                       "from Zenodo 6813783), degrees converted to meters using the true "
                       "longitude scale factor at this site's latitude (-2.229 deg), not "
                       "estimated from degree-span metadata.",
        "note": "Real imagery, real field-measured crowns only (diameter>0 filter). "
                "No simulated or imputed data.",
    }}

    df = pd.read_csv("outputs/reforestree_real/mapping/final_dataset.csv")
    sub_all = df[(df.site == SITE) & (df.diameter > 0) &
                 (df.tile_index.isin([t["index"] for t in TILES]))].copy()
    n_before = len(sub_all)
    print(f"Candidate crowns across {len(TILES)} tiles: {n_before}")

    w = sub_all.xmax - sub_all.xmin
    h = sub_all.ymax - sub_all.ymin
    eq_diam_px = np.sqrt(w * h)
    median_diam_px = float(eq_diam_px.median())
    phys_px = tuple(sorted(set(max(3, round(median_diam_px * r)) for r in (0.09, 0.24, 0.63))))
    same_px = (3, 8, 21)
    result["meta"]["median_crown_diameter_px"] = round(median_diam_px, 1)
    result["meta"]["median_crown_diameter_m"] = round(median_diam_px * GSD_M_PER_PX, 3)
    result["meta"]["crown_relative_kernels_px"] = list(phys_px)

    tile_imgs = {t["index"]: np.array(Image.open(t["path"]).convert("RGB")) for t in TILES}
    tile_meta = {t["index"]: t for t in TILES}

    rows = []
    dropped = 0
    for _, row in sub_all.iterrows():
        ti = int(row.tile_index)
        img = tile_imgs[ti]
        size = tile_meta[ti]["size"]
        x0, y0, x1, y1 = int(row.xmin), int(row.ymin), int(row.xmax), int(row.ymax)
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(size, x1), min(size, y1)
        if (x1 - x0) < max(phys_px) or (y1 - y0) < max(phys_px):
            dropped += 1
            continue
        patch = img[y0:y1, x0:x1]
        feat_same, names_same = extract_gabor_features(patch, same_px)
        feat_phys, names_phys = extract_gabor_features(patch, phys_px)
        if feat_same is None or feat_phys is None:
            dropped += 1
            continue
        bbox_area_m2 = (x1 - x0) * (y1 - y0) * (GSD_M_PER_PX ** 2)
        rows.append({
            "diameter": row.diameter, "AGB": row.AGB, "group": row.group,
            "bbox_area_m2": bbox_area_m2,
            **{f"same_{n}": v for n, v in zip(names_same, feat_same)},
            **{f"phys_{n}": v for n, v in zip(names_phys, feat_phys)},
        })

    n_final = len(rows)
    result["meta"]["n_candidate"] = int(n_before)
    result["meta"]["n_dropped_too_small_for_kernel"] = int(dropped)
    result["meta"]["n_final"] = int(n_final)

    if n_final < 30:
        result["FAILURE"] = (
            f"Only {n_final} usable crowns after filtering. Reported honestly as "
            f"insufficient for a reliable RPPT estimate."
        )
        print(result["FAILURE"])

    fdf = pd.DataFrame(rows)
    print(f"Final usable crowns: {n_final}")

    if n_final >= 10:
        resid, allom_r2 = fit_allometric_baseline(fdf["bbox_area_m2"].values, fdf["AGB"].values)
        log_agb = np.log1p(fdf["AGB"].values)
        result["allometric_baseline"] = {
            "r2_bbox_area_vs_AGB": round(float(allom_r2), 4),
            "residual_std": round(float(resid.std()), 4),
            "note": "Same-measurement baseline (bbox area used both as feature and to "
                    "define the residual target) -- matches the first-site script's protocol.",
        }

        same_cols = [c for c in fdf.columns if c.startswith("same_")]
        phys_cols = [c for c in fdf.columns if c.startswith("phys_")]
        cv = min(5, n_final // 10) if n_final >= 30 else 3
        kf = KFold(n_splits=max(2, cv), shuffle=True, random_state=RANDOM_STATE)

        result["gabor_rppt"] = {}
        for label, cols in [("same_pixel_kernels_3_8_21px", same_cols),
                             (f"crown_relative_matched_kernels_{'_'.join(map(str,phys_px))}px", phys_cols)]:
            X = fdf[cols].values
            model = Pipeline([("s", StandardScaler()), ("r", Ridge(alpha=1.0))])
            pred_raw = cross_val_predict(model, X, log_agb, cv=kf)
            pred_resid = cross_val_predict(model, X, resid, cv=kf)
            r2_raw = r2_score_np(log_agb, pred_raw)
            r2_resid = r2_score_np(resid, pred_resid)
            lsi = leakage_sensitivity_index(r2_raw, r2_resid)

            rng = np.random.default_rng(RANDOM_STATE)
            n_boot = 1000
            boot_r2_raw = np.empty(n_boot)
            boot_r2_resid = np.empty(n_boot)
            n_ = len(log_agb)
            for b in range(n_boot):
                idx = rng.integers(0, n_, n_)
                boot_r2_raw[b] = r2_score_np(log_agb[idx], pred_raw[idx])
                boot_r2_resid[b] = r2_score_np(resid[idx], pred_resid[idx])
            r2_raw_ci = [round(float(np.percentile(boot_r2_raw, 2.5)), 4),
                         round(float(np.percentile(boot_r2_raw, 97.5)), 4)]
            r2_resid_ci = [round(float(np.percentile(boot_r2_resid, 2.5)), 4),
                           round(float(np.percentile(boot_r2_resid, 97.5)), 4)]

            log_area = np.log1p(fdf["bbox_area_m2"].values)
            per_feat = {}
            for c in cols:
                f = fdf[c].values
                pds = proxy_dependence_score(f, log_area, log_agb)
                rbis = residual_biological_information_score(f, resid)
                per_feat[c] = {"pds": round(float(pds), 4) if np.isfinite(pds) else None,
                                "rbis": round(float(rbis), 4)}

            result["gabor_rppt"][label] = {
                "n_features": len(cols),
                "r2_raw": round(float(r2_raw), 4),
                "r2_raw_ci95": r2_raw_ci,
                "r2_resid": round(float(r2_resid), 4),
                "r2_resid_ci95": r2_resid_ci,
                "lsi": round(float(lsi), 4) if not np.isnan(lsi) else None,
                "lsi_note": "undefined (R2_raw below LSI validity floor)" if np.isnan(lsi) else None,
                "per_feature": per_feat,
            }
            print(f"{label}: R2_raw={r2_raw:.4f} R2_resid={r2_resid:.4f} LSI={lsi}")

    out_path = Path("outputs/gkvk/reports/reforestree_gabor_validation_site2.json")
    out_path.write_text(json.dumps(result, indent=2))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
