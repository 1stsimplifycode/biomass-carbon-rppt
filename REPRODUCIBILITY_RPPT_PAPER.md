# Reproducibility Package — RPPT / Allometric Leakage Paper

This document covers reproducibility **for the manuscript under revision**
(MANUSCRIPT_DRAFT.md, the RPPT/allometric-leakage paper). It supersedes, for this
paper's claims specifically, the broader REPRODUCIBILITY_CHECKLIST.md, which mixes in
unrelated components of the 8-month pipeline project (segmentation, species
classification, carbon mapping) that are not part of this manuscript's evidence base.

## Data Availability Statement

- **Primary dataset:** 10,483 individual tree crown polygons detected from 0.30 m GSD
  RGB imagery of the GKVK campus, Bengaluru, India (ESRI World Imagery, Zoom-19,
  2023). Crown polygons, per-crown feature vectors (51 features), and Jucker
  (2017)-derived AGB labels are stored in
  `outputs/gkvk/reports/multimodal_features_v3.npz` and
  `outputs/gkvk/reports/gkvk_crowns_isprs.geojson`.
- **Imagery redistribution:** ESRI World Imagery is not redistributable under an open
  license as raw tiles. The manuscript will state that derived crown polygons,
  features, and labels are released, but the source basemap imagery must be
  re-acquired by any replicator directly from ESRI (or an equivalent provider) using
  the tile coordinates and acquisition parameters in `outputs/gkvk/tile_meta.json`.
  **This is a genuine reproducibility limitation and must be disclosed in the paper**,
  not just in this checklist.
- **ReforesTree (real tabular data used; full imagery archive not downloaded):**
  publicly available, CC BY 4.0, Zenodo record 6813783 (Reiersen et al., 2022). The full
  7.5 GB archive (orthomosaic TIFFs + trained model checkpoint) was never downloaded.
  Instead, `scripts/run_reforestree_real_validation.py` uses the `remotezip` package to
  read the ZIP central directory over HTTP range requests and extract only the small
  tabular files (~22 MB: `mapping/final_dataset.csv`, `field_data.csv`,
  `annotations/*.csv`, `wwf_ecuador/Final_Trees/*.shp`) into
  `outputs/reforestree_real/`, without fetching the full archive. This real data is used
  for Table IV's ReforesTree row (n=2,621 real, non-imputed field measurements). The
  Gabor-texture/imagery-feature portion of RPPT remains untested at this site, since the
  orthomosaic imagery itself was not downloaded — see manuscript Section V-H and
  Limitation 1 for the exact scope of what this does and does not validate.
- **NEON external validation (completed, real data):** `outputs/external_neon/field.rda`
  (37,776-row NEON Woody Vegetation Structure snapshot, DP1.10098.001, redistributed by
  Weinstein et al.'s NeonTreeEvaluation_package under a permissive license — see that
  repository for exact terms) and `outputs/external_neon/wood_density.zip` (Zanne et al.
  2009 global wood density database via Zenodo 13322441, CC0/public domain per Zenodo
  record). Both downloaded directly, no API token or large archive required. Analysis
  script: `scripts/run_neon_external_validation.py`; output:
  `outputs/gkvk/reports/neon_external_validation.json`.

## Code Availability Statement

- All diagnostic metric implementations: `src/evaluation/leakage_metrics.py`
  (PDS, RBIS, LSI, GRI, allometric baseline fitting).
- Main experiment driver: `scripts/run_leakage_diagnostics.py` (original RF/Ridge
  table), `scripts/run_extended_diagnostics.py` (this revision: multi-model
  benchmark, bootstrap CIs, permutation tests, sensitivity analysis, feature
  importance/SHAP; output: `outputs/gkvk/reports/extended_diagnostics.json`), and
  `scripts/run_robustness_checks.py` (spatially blocked CV, nonlinear allometric
  baseline, mango-subgroup exclusion; output:
  `outputs/gkvk/reports/robustness_checks.json` — this is the source of the
  json_exg_mean reversal reported in Section V-E/VI-C of the manuscript), and
  `scripts/run_feature_level_uncertainty.py` (bootstrap CIs for PDS/RBIS on headline
  features; output: `outputs/gkvk/reports/feature_level_uncertainty.json`).
- Repository will be released at a public URL before submission (placeholder in
  manuscript References must be filled in — currently "[repository URL]").
- License: not yet declared in this repository. **Action item:** add a LICENSE file
  (MIT is stated in README.md but no LICENSE file currently exists at repository
  root) before claiming open-source availability in the manuscript.

## Computational Environment (verified this session, 2026-07-03)

| Component | Version |
|---|---|
| OS | Windows 10.0.26200 (Windows 11) |
| Python | 3.11.9 |
| numpy | 2.4.4 |
| scipy | 1.17.1 |
| pandas | 2.3.3 |
| scikit-learn | 1.8.0 |
| xgboost | 3.2.0 |
| lightgbm | 4.6.0 |
| shap | 0.51.0 |
| opencv-python | 4.13.0.92 (opencv-python-headless 4.10.0.84 also present — **action item: resolve duplicate cv2 install before release, this is a reproducibility hazard**) |
| scikit-image | 0.26.0 |
| rasterio | 1.4.4 |
| shapely | 2.1.2 |
| matplotlib | 3.10.8 |
| Pillow | 11.3.0 |
| pyreadr | 0.5.6 (reads NEON's `field.rda`) |
| remotezip | 0.12.3 (partial remote ZIP access for ReforesTree, avoids the 7.5 GB full download) |

**Action item:** `requirements.txt` currently specifies minimum versions only (per
existing REPRODUCIBILITY_CHECKLIST.md item). A `requirements.lock` with the exact
pinned versions above should be generated (`pip freeze > requirements.lock`) and
committed before submission, since numpy 2.x / scikit-learn 1.8 are recent major
versions and results are not guaranteed to reproduce exactly under numpy 1.x or
older scikit-learn (in particular, `RandomForestRegressor` and `KFold(shuffle=True)`
RNG behavior are stable across recent sklearn versions but should not be assumed
stable across major version boundaries without verification).

## Random Seeds

- All cross-validation splits: `KFold(shuffle=True, random_state=42)` unless
  explicitly varied for the sensitivity analysis (Section III sensitivity results:
  seeds {1, 42, 123, 2024, 7}).
- Bootstrap resampling: `numpy.random.default_rng(seed=42)`.
- Permutation tests: base seed 42, incremented per permutation
  (`seed + permutation_index + 1`) to ensure a distinct but reproducible CV split for
  each permuted label vector.
- Model seeds (RandomForestRegressor, XGBRegressor, LGBMRegressor, ElasticNet):
  `random_state=42` throughout, except sensitivity analysis.

## What Is and Is Not Reproducible Right Now

**Reproducible by a third party today, given the released NPZ file:**
- All Table II RPPT numbers (RF and Ridge).
- All Task 3/5 extended diagnostics (bootstrap CIs, permutation tests, multi-model
  benchmark, feature importance, SHAP) via `scripts/run_extended_diagnostics.py`.
- The allometric baseline (R²=0.9976).
- All Table IV external-validation numbers: NEON (`scripts/run_neon_external_validation.py`,
  downloads ~2 MB) and ReforesTree (`scripts/run_reforestree_real_validation.py`,
  downloads ~22 MB via `remotezip` from the public Zenodo record) both re-download their
  own real source data directly from public archives and require no manual data staging.

**NOT currently reproducible by a third party:**
- Crown detection and feature extraction from raw imagery (requires ESRI World
  Imagery re-acquisition, which is not a deterministic process — tile content can
  change between the original 2023 acquisition and any future access — and the
  detection pipeline itself has stochastic elements, e.g., watershed seeding, that
  are seeded but not yet verified bit-identical across environments).
- The Gabor-texture/imagery-feature portion of RPPT at ReforesTree or NEON — neither
  archive's imagery was downloaded (by design, to avoid the disk-space cost); only their
  small tabular/field-measurement files were used, which support the narrower
  allometric-tautology check in Table IV but not a full RPPT replication.

## Outstanding Reproducibility Action Items Before Submission

1. Add LICENSE file (MIT, per README.md claim).
2. Generate and commit `requirements.lock`.
3. Resolve duplicate opencv install (`opencv-python` vs `opencv-python-headless`).
4. Fill in real repository URL in manuscript References (currently a placeholder).
5. Disclose the ESRI World Imagery non-redistributability limitation explicitly in
   the manuscript's Data Availability section, not only in this internal document.
6. Verify crown-detection pipeline determinism (same input tile → same 10,483
   crowns) with an explicit re-run test; currently unverified in this session.
