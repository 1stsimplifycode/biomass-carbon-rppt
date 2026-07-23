"""
Single-site real Gabor-proxy validation at ReforesTree, extending the tabular-only
external validation (run_reforestree_real_validation.py) to a genuine test of the
Gabor-texture mechanism itself.

Rules followed (per task spec):
  1. Downloaded exactly ONE orthomosaic tile (not the full 555 MB orthomosaic, not the
     7.5 GB archive): tiles/Carlos Vera Guevara RGB/Carlos Vera Guevara RGB_1_0_3800_
     4000_7800.png (30.4 MB), tile_index=1, the ReforesTree tile with the most real
     (non-imputed, diameter>0) field-measured crowns (101 of 591 valid crowns at this
     site fall in this tile).
  2. All imagery is real (downloaded directly from Zenodo record 6813783).
  3. Only crowns with a genuine (non-imputed) field-measured diameter are used — the
     same diameter>0 filter verified in run_reforestree_real_validation.py (diameter==0
     rows have only 19 unique AGB values across 2,042 rows, consistent with group-mean
     imputation; diameter>0 rows have 884 unique AGB values across 2,621 rows).
  4. No missing imagery is simulated. If a crown's bounding box falls outside the tile
     or is degenerate, it is dropped and reported as dropped, not filled in.
  5. If image/data quality is insufient for a meaningful result (e.g., n too small after
     filtering), this is reported honestly in the output, not hidden.

Gabor features are computed with the EXACT SAME function used for GKVK
(src.features.spectral_bank.SpectralBank.compute_gabor_bank: 4 orientations, gamma=0.5,
sigma=wavelength*0.56, psi=0), imported directly from this repository rather than
reimplemented, to guarantee methodological identity with GKVK's Table II.

Two kernel-size configurations are tested, since ReforesTree's real GSD (computed from
the site's .tfw world file: ~1.2 cm/px) is roughly 25x finer than GKVK's 0.30 m GSD, AND
(a real, verified finding, not assumed) ReforesTree's real crowns in this tile have a
median equivalent diameter of ~202 px (~2.4 m) — much smaller than GKVK's ~33 px
(~10 m) median crown diameter, because these are young agroforestry crops (banana,
cacao), not mature campus trees:
  (a) SAME PIXEL wavelengths as GKVK (3, 8, 21 px) — literal replication of GKVK's
      kernel sizes; at ReforesTree's finer GSD these are very small relative footprints
      (3.6 cm, 9.5 cm, 25 cm), likely dominated by noise/anti-aliasing rather than
      meaningful crown texture.
  (b) CROWN-RELATIVE-MATCHED wavelengths (18, 49, 128 px) — same kernel-to-median-
      crown-diameter RATIO as GKVK (kernel/diameter = 0.09, 0.24, 0.63 in both cases),
      respecting the boundary-edge-density mechanism's own precondition (Section IV-C:
      kernel must be smaller than crown radius) at this site's real, much smaller,
      crown scale. An absolute physical match to GKVK's 0.9/2.4/6.3 m kernels was tried
      first and rejected: a 6.3 m kernel is larger than most crowns in this tile
      (median diameter 2.4 m), which would violate the mechanism's own precondition and
      was not a meaningful test — this is reported as a real finding about crown-scale
      differences between the two sites, not hidden.
This directly tests Section IV-C's untested claim that the boundary-edge-density
mechanism "applies at any GSD" (Limitation 6) using a real second site and a real,
verifiably-computed GSD (not assumed or estimated from degree-only metadata, which was
checked and found unreliable for this file; the .tfw world file format is the standard,
reliable source of pixel size and was used instead).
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
TILE_PATH = ("outputs/reforestree_real/tiles/Carlos Vera Guevara RGB/"
             "Carlos Vera Guevara RGB_1_0_3800_4000_7800.png")
GSD_M_PER_PX = 0.01192  # from Carlos Vera Guevara RGB.tfw, x pixel size, real measurement
TILE_SIZE = 4000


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
        return None
    gabor_arr, names = sb.compute_gabor_bank(gray, n_orientations=4, wavelengths=wavelengths)
    return gabor_arr.reshape(-1, gabor_arr.shape[-1]).mean(axis=0), names


def main():
    result = {"meta": {
        "site": "Carlos Vera Guevara RGB (ReforesTree, Ecuador)",
        "tile": TILE_PATH,
        "tile_index": 1,
        "gsd_m_per_px": GSD_M_PER_PX,
        "gsd_source": "Carlos Vera Guevara RGB.tfw (real TIFF world file, downloaded from "
                       "Zenodo 6813783), NOT estimated from degree-span metadata (checked "
                       "and found unreliable for this file)",
        "note": "Real imagery, real field-measured crowns only (diameter>0 filter). "
                "No simulated or imputed data.",
    }}

    df = pd.read_csv("outputs/reforestree_real/mapping/final_dataset.csv")
    sub = df[(df.site == "Carlos Vera Guevara RGB") & (df.diameter > 0) & (df.tile_index == 1)].copy()
    n_before = len(sub)
    print(f"Candidate crowns in tile: {n_before}")

    img = np.array(Image.open(TILE_PATH).convert("RGB"))
    print(f"Tile shape: {img.shape}")

    same_px = (3, 8, 21)
    phys_px = (18, 49, 128)  # crown-relative-matched, see module docstring

    # Real check performed before choosing the drop threshold: median equivalent crown
    # diameter (sqrt(w*h)) in this tile is ~202 px; requiring 2x the largest kernel
    # (256 px) would drop roughly half of all real crowns. We instead require the patch
    # be at least as large as the largest kernel (min dimension >= max(phys_px)), the
    # minimum for the convolution to be defined over real image content rather than
    # mostly border-padding.
    rows = []
    dropped = 0
    for _, row in sub.iterrows():
        x0, y0, x1, y1 = int(row.xmin), int(row.ymin), int(row.xmax), int(row.ymax)
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(TILE_SIZE, x1), min(TILE_SIZE, y1)
        if (x1 - x0) < max(phys_px) or (y1 - y0) < max(phys_px):
            dropped += 1
            continue  # too small for the largest crown-relative-matched kernel
        patch = img[y0:y1, x0:x1]
        feat_same, names_same = extract_gabor_features(patch, same_px)
        feat_phys, names_phys = extract_gabor_features(patch, phys_px)
        if feat_same is None or feat_phys is None:
            dropped += 1
            continue
        bbox_area_px = (x1 - x0) * (y1 - y0)
        bbox_area_m2 = bbox_area_px * (GSD_M_PER_PX ** 2)
        rows.append({
            "diameter": row.diameter, "AGB": row.AGB, "group": row.group,
            "bbox_area_m2": bbox_area_m2, "bbox_w_m": (x1 - x0) * GSD_M_PER_PX,
            "bbox_h_m": (y1 - y0) * GSD_M_PER_PX,
            **{f"same_{n}": v for n, v in zip(names_same, feat_same)},
            **{f"phys_{n}": v for n, v in zip(names_phys, feat_phys)},
        })

    n_final = len(rows)
    result["meta"]["n_candidate"] = int(n_before)
    result["meta"]["n_dropped_too_small_for_kernel"] = int(dropped)
    result["meta"]["n_final"] = int(n_final)

    if n_final < 30:
        result["FAILURE"] = (
            f"Only {n_final} usable crowns after filtering (candidates={n_before}, "
            f"dropped={dropped}). This is reported honestly as insufficient for a "
            f"reliable RPPT estimate; results below (if any) should be treated as "
            f"exploratory only, not as a confirmed generalization test."
        )
        print(result["FAILURE"])

    fdf = pd.DataFrame(rows)
    print(f"Final usable crowns: {n_final}")

    if n_final >= 10:
        resid, allom_r2 = fit_allometric_baseline(
            fdf["bbox_area_m2"].values, fdf["AGB"].values
        )
        log_agb = np.log1p(fdf["AGB"].values)
        result["allometric_baseline"] = {
            "r2_bbox_area_vs_AGB": round(float(allom_r2), 4),
            "residual_std": round(float(resid.std()), 4),
            "note": "Same-measurement baseline (bbox area used both as feature and to "
                    "define the residual target) — matches GKVK's own protocol "
                    "(Section IV-A), NOT the independent-label test in Table IV.",
        }

        same_cols = [c for c in fdf.columns if c.startswith("same_")]
        phys_cols = [c for c in fdf.columns if c.startswith("phys_")]
        cv = min(5, n_final // 10) if n_final >= 30 else 3
        kf = KFold(n_splits=max(2, cv), shuffle=True, random_state=RANDOM_STATE)

        result["gabor_rppt"] = {}
        for label, cols in [("same_pixel_kernels_3_8_21px", same_cols),
                             ("crown_relative_matched_kernels_18_49_128px", phys_cols)]:
            X = fdf[cols].values
            model = Pipeline([("s", StandardScaler()), ("r", Ridge(alpha=1.0))])
            pred_raw = cross_val_predict(model, X, log_agb, cv=kf)
            pred_resid = cross_val_predict(model, X, resid, cv=kf)
            r2_raw = r2_score_np(log_agb, pred_raw)
            r2_resid = r2_score_np(resid, pred_resid)
            lsi = leakage_sensitivity_index(r2_raw, r2_resid)

            # Bootstrap CIs (added in response to external peer review: Table 5's
            # small-n point estimates need an uncertainty interval, not just a sign).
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

            # Per-feature PDS/RBIS using the first (0-degree) orientation of each wavelength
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
                "n": int(n_final),
                "cv_folds": int(max(2, cv)),
                "r2_raw": round(float(r2_raw), 4),
                "r2_raw_ci95": r2_raw_ci,
                "r2_resid": round(float(r2_resid), 4),
                "r2_resid_ci95": r2_resid_ci,
                "lsi": round(float(lsi), 4),
                "per_feature": per_feat,
            }

        # ── Additional analyses: crown density, overlap, boundary/area ratio ──
        area_ha = (TILE_SIZE * GSD_M_PER_PX) ** 2 / 10000
        result["additional_analyses"] = {
            "crown_density_per_ha": round(n_final / area_ha, 2),
            "tile_area_ha": round(area_ha, 3),
            "gkvk_crown_density_per_ha": 57.5,
            "boundary_to_area_ratio_mean": round(
                float((2 * (fdf["bbox_w_m"] + fdf["bbox_h_m"]) / fdf["bbox_area_m2"]).mean()), 4
            ),
            "note_detection_completeness": (
                "Not computed: no independent botanical survey density reference is "
                "available for this ReforesTree site (unlike GKVK's 200-400 trees/ha "
                "reference range, Section II), so a completeness percentage cannot be "
                "honestly estimated here. Reporting raw crown density instead."
            ),
        }

        # Real bbox overlap (IoU) among all candidate crowns in this tile
        ious = []
        bbox_list = []
        for _, row in sub.iterrows():
            x0, y0, x1, y1 = int(row.xmin), int(row.ymin), int(row.xmax), int(row.ymax)
            x0, y0 = max(0, x0), max(0, y0)
            x1, y1 = min(TILE_SIZE, x1), min(TILE_SIZE, y1)
            if (x1 - x0) > 0 and (y1 - y0) > 0:
                bbox_list.append((x0, y0, x1, y1))
        for i in range(len(bbox_list)):
            for j in range(i + 1, len(bbox_list)):
                ax0, ay0, ax1, ay1 = bbox_list[i]
                bx0, by0, bx1, by1 = bbox_list[j]
                ix0, iy0 = max(ax0, bx0), max(ay0, by0)
                ix1, iy1 = min(ax1, bx1), min(ay1, by1)
                if ix1 > ix0 and iy1 > iy0:
                    inter = (ix1 - ix0) * (iy1 - iy0)
                    a_area = (ax1 - ax0) * (ay1 - ay0)
                    b_area = (bx1 - bx0) * (by1 - by0)
                    iou = inter / (a_area + b_area - inter)
                    if iou > 0:
                        ious.append(iou)
        result["additional_analyses"]["n_overlapping_bbox_pairs"] = len(ious)
        result["additional_analyses"]["n_total_bbox_pairs"] = len(bbox_list) * (len(bbox_list) - 1) // 2
        result["additional_analyses"]["mean_iou_among_overlapping_pairs"] = (
            round(float(np.mean(ious)), 4) if ious else 0.0
        )
        result["additional_analyses"]["frac_pairs_overlapping"] = (
            round(len(ious) / max(1, len(bbox_list) * (len(bbox_list) - 1) // 2), 4)
        )

    out_path = Path("outputs/gkvk/reports/reforestree_gabor_validation.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(json.dumps(result, indent=2, default=str))
    print(f"\nSaved to {out_path}")


if __name__ == "__main__":
    main()
