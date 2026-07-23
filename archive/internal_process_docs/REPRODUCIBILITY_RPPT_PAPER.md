# Reproducibility Package — RPPT / Allometric Leakage Paper

> **UPDATE (2026-07-07):** `REPRODUCE.md` at the repository root is now the primary,
> tested reproduction path (verified end-to-end in a genuinely fresh virtual
> environment) and should be used for actually regenerating the manuscript's tables and
> figures. This document is kept for supplementary detail (exact data-availability
> provenance, random-seed documentation) not fully duplicated there, updated to reflect
> the current manuscript state rather than the 2026-07-03 snapshot it originally
> described.

This document covers reproducibility **for the manuscript under revision**
(MANUSCRIPT_DRAFT.md, the RPPT/allometric-leakage paper, target: iForest — Biogeosciences
and Forestry). It supersedes, for this paper's claims specifically, the broader
REPRODUCIBILITY_CHECKLIST.md, which mixes in unrelated components of the 8-month pipeline
project (segmentation, species classification, carbon mapping) that are not part of this
manuscript's evidence base.

## Data Availability Statement

- **Primary dataset:** 10,483 individual tree crown polygons detected from 0.30 m GSD
  RGB imagery of the GKVK campus, Bengaluru, India (ESRI World Imagery, Zoom-19,
  2023). Crown polygons, per-crown feature vectors (51 features), and Jucker
  (2017)-derived AGB labels are stored in
  `outputs/gkvk/reports/multimodal_features_v3.npz` and
  `outputs/gkvk/reports/gkvk_crowns_isprs.geojson`.
- **Imagery redistribution:** ESRI World Imagery is not redistributable under an open
  license as raw tiles. Derived crown polygons, features, and labels are released, but
  the source basemap imagery must be re-acquired by any replicator directly from ESRI
  (or an equivalent provider) using the tile coordinates and acquisition parameters in
  `outputs/gkvk/tile_meta.json`. This is a genuine, permanent reproducibility limitation
  and is disclosed directly in the manuscript's "Code and data availability"
  (Materials and Methods), not only here.
- **ReforesTree (real tabular data, and real imagery at two independent sites):**
  publicly available, CC BY 4.0, Zenodo record 6813783 (Reiersen et al., 2022). The full
  7.5 GB archive (orthomosaic TIFFs + trained model checkpoint) was never downloaded.
  `scripts/run_reforestree_real_validation.py` uses the `remotezip` package to read the
  ZIP central directory over HTTP range requests and extract only the small tabular
  files (~22 MB) into `outputs/reforestree_real/`, used for manuscript Table 4's
  ReforesTree row (n=2,621 real, non-imputed field measurements). The same method was
  used to download three real orthomosaic tiles (~30 MB each) at two independent farms
  — `scripts/run_reforestree_gabor_validation.py` (Site 1: Carlos Vera Guevara, n=100)
  and `scripts/run_reforestree_gabor_validation_site2.py` (Site 2: Flora Pluas, n=82) —
  for the Gabor-texture replication reported in manuscript Table 5. Four of
  ReforesTree's six sites remain untested at the imagery level; this is a disclosed
  limitation, not an implementation gap (see manuscript Limitations).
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
  (PDS, RBIS, LSI, GRI, allometric baseline fitting), with a dedicated unit test suite,
  `tests/test_leakage_metrics.py` (20 tests).
- Main experiment drivers: `scripts/run_leakage_diagnostics.py` (per-model diagnostics,
  writes `leakage_diagnostics_<model>.json`), `scripts/run_extended_diagnostics.py`
  (multi-model benchmark, bootstrap CIs, permutation tests, sensitivity analysis, feature
  importance/SHAP; output: `outputs/gkvk/reports/extended_diagnostics.json`),
  `scripts/run_robustness_checks.py` (spatially blocked CV, nonlinear allometric
  baseline, mango-subgroup exclusion; output: `outputs/gkvk/reports/robustness_checks.json`
  — source of the json_exg_mean annotation-leakage finding reported in manuscript
  Results and Discussion), `scripts/run_feature_level_uncertainty.py` (bootstrap CIs for
  PDS/RBIS), and `scripts/run_residual_mitigation.py` (Table 6 mitigation demonstration).
- Repository: publicly released at github.com/1stsimplifycode/biomass-carbon-rppt.
- License: MIT (`LICENSE` at repository root, matching README.md's claim).

## Computational Environment

Exact package versions from the environment that produced this revision's numbers are
pinned in `requirements-lock.txt` (full `pip freeze`) and `requirements-manuscript.txt`
(a minimal, verified-sufficient subset for reproducing the manuscript specifically,
confirmed by installing it into a genuinely fresh virtual environment and running the
full pipeline from it). Both opencv variants (`opencv-python` and
`opencv-python-headless`) were previously present simultaneously, which was found to
corrupt the shared `cv2` native module; this is resolved — the environment now uses
`opencv-python-headless` only, pinned in `requirements.txt`.

## Random Seeds

- All cross-validation splits: `KFold(shuffle=True, random_state=42)` unless
  explicitly varied for the sensitivity analysis (seeds {1, 42, 123, 2024, 7}).
- Bootstrap resampling: `numpy.random.default_rng(seed=42)`.
- Permutation tests: base seed 42, incremented per permutation
  (`seed + permutation_index + 1`) to ensure a distinct but reproducible CV split for
  each permuted label vector.
- Model seeds (RandomForestRegressor, XGBRegressor, LGBMRegressor, ElasticNet):
  `random_state=42` throughout, except sensitivity analysis.

## What Is and Is Not Reproducible

**Reproducible by a third party today, given the released NPZ file and `REPRODUCE.md`:**
- All manuscript Table 2 RPPT numbers (Ridge and Random Forest), confirmed
  deterministic — repeat execution produced byte-identical JSON output.
- The full multi-model sensitivity grid (Table 3, Table 5 in the manuscript's numbering)
  via `scripts/run_extended_diagnostics.py`.
- The allometric baseline (R²=0.997).
- All Table 4 external-validation numbers: NEON and ReforesTree tabular data, both
  re-downloaded directly from public archives with no manual staging.
- The two-site ReforesTree Gabor replication (manuscript Table 5), by re-downloading the
  three real orthomosaic tiles used.
- Crown detection determinism: `run_gkvk_isprs.py` run twice on the same input imagery
  produced n=10,483 crowns identically both times.

**NOT reproducible by a third party without re-acquiring source imagery:**
- Crown detection and feature extraction from raw GKVK imagery (requires ESRI World
  Imagery re-acquisition, which is not guaranteed to return pixel-identical tiles to the
  original 2023 acquisition — a genuine, permanent, disclosed limitation, not a gap in
  this repository's engineering).
- The Gabor-texture/imagery-feature portion of RPPT at the four untested ReforesTree
  sites, or at NEON (neither archive's imagery was downloaded for NEON, by design).

## Outstanding Reproducibility Action Items

All items originally listed here (LICENSE file, `requirements.lock`, duplicate opencv
resolution, real repository URL, ESRI non-redistributability disclosure in the
manuscript, crown-detection determinism verification) are resolved — see the sections
above and `PRE_SUBMISSION_CHANGES.md` for the full before/after list. Remaining open
items are genuine, disclosed limitations (single-primary-site scope, no field-measured
AGB, four untested ReforesTree sites), not reproducibility engineering gaps.
