# Reproducing MANUSCRIPT_DRAFT.md

This is the single, tested command sequence that regenerates every table and
figure in `MANUSCRIPT_DRAFT.md` from the released real GKVK dataset. It
supersedes any instructions in `README.md`, which documents a separate,
synthetic-data smoke test of a broader (unrelated) pipeline skeleton that this
manuscript does not use as evidence.

Every command below was executed in this exact order in the session that
produced the current manuscript revision. Where a step is not automatically
re-runnable (imagery re-acquisition), that is stated explicitly rather than
silently skipped.

## 0. Environment

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements-manuscript.txt
```

`requirements-manuscript.txt` is the minimal, exact-pinned dependency set for
this pipeline specifically (verified by direct import-tracing of every script
below, and by installing it into a genuinely fresh virtual environment and
running Stage 3 end-to-end from it). `requirements.txt`/`environment.yml` are
the broader, floor-pinned dependency list for the unrelated 8-month pipeline
project (segmentation, detection, species classification) this manuscript
does not depend on.

```bash
pytest tests/test_leakage_metrics.py   # the manuscript-relevant tests: 20 tests, <2s.
                                         # Verified passing in a genuinely fresh venv
                                         # built only from requirements-manuscript.txt.
```

`pytest tests/` (all 58 tests) additionally covers the broader, unrelated pipeline
(segmentation/carbon/crown-metrics modules) and requires `torch` and other packages
in `requirements.txt` that `requirements-manuscript.txt` deliberately omits because
the manuscript's own pipeline never imports them — confirmed by direct import-tracing,
not by assumption. Install `requirements.txt` instead if you want the full test suite.

## 1. Imagery acquisition (not independently re-verified — see limitation below)

```bash
python scripts/acquire_gkvk_data.py --source esri --area demo --zoom 19
python scripts/prepare_gkvk_data.py
```

**Limitation, disclosed, not hidden:** ESRI World Imagery is not
redistributable as raw tiles, so this repository ships the *outputs* of this
stage (`outputs/gkvk/imagery/`, `outputs/gkvk/masks/`) rather than requiring
every reproducer to re-download them. Re-running these two commands is not
guaranteed to return pixel-identical imagery, since ESRI's basemap is
periodically refreshed — this is a real, external, unresolvable constraint on
exact-pixel reproducibility (see MANUSCRIPT_DRAFT.md's Data and Code
Availability section). The released `outputs/gkvk/imagery/` and
`outputs/gkvk/masks/` directories are git-ignored (multi-GB) but are what
Stage 2 below actually consumed to produce the manuscript's reported numbers;
contact the author for a snapshot if you need the exact 2023 pixels rather
than a fresh re-acquisition.

## 2. Crown detection, species labeling, carbon conversion (real, deterministic, verified reproducible)

```bash
python scripts/run_gkvk_isprs.py
```

Produces `outputs/gkvk/reports/gkvk_isprs_report.json` and
`gkvk_crowns_isprs.geojson`. **Verified deterministic**: run twice in a row,
produced n=10,483 crowns identically both times (~207-250s each run on an
8-core CPU, no GPU required).

## 3. Feature matrix (51 features/crown, the manuscript's released dataset)

```bash
python scripts/extract_multimodal_features.py
```

Rebuilds `outputs/gkvk/reports/multimodal_features.npz` (58 features
including topography) and `multimodal_features_v3.npz` (the 51-feature set
actually used by the manuscript — 8 topographic columns dropped per the
standalone check reported in Materials and Methods, plus `json_exg_mean` appended).
~45-75s.

## 4. RPPT leakage diagnostics — Table 2

```bash
python scripts/run_leakage_diagnostics.py --model ridge
python scripts/run_leakage_diagnostics.py --model rf
```

Each run writes its own file (`leakage_diagnostics_ridge.json`,
`leakage_diagnostics_rf.json`) — **do not run with `--output` pointing both
at the same path**, the two model results cannot coexist in one file if it is
overwritten. **Verified deterministic**: re-running `--model ridge` twice
produced byte-identical JSON output (`KFold(shuffle=True, random_state=42)`
is deterministic on a fixed environment).

```bash
python scripts/run_feature_level_uncertainty.py   # PDS/RBIS bootstrap CIs, cited in Results and Discussion
python scripts/run_residual_mitigation.py          # Table 6 mitigation demonstration
```

## 5. Robustness checks — Results/Discussion, mango-exclusion finding

```bash
python scripts/run_robustness_checks.py
```

~20-30s. Produces `outputs/gkvk/reports/robustness_checks.json` (spatial-block
CV, nonlinear allometric baseline, mango-subgroup exclusion).

## 5b. Extended annotation-leakage sweep and baseline-specification checks — Tables 7-11, Figure 9

Added in response to external peer review (the original mango-subgroup-exclusion check in
Step 5 was applied only to `json_exg_mean`; these scripts extend it to every
vegetation-index feature and test whether the allometric baseline itself is correctly
specified).

```bash
python scripts/run_annotation_leakage_full_sweep.py    # Tables 9, 10 (~28 min, 5 models x 1000 boot x 999 perm)
python scripts/run_baseline_specification_check.py     # Table 8 (~37 min, 5 models x 4 baselines x 2 groups)
python scripts/run_real_jucker_sensitivity.py           # Table 11, Table 7 (~24 min, Ridge+RF only)
python scripts/run_morans_i_check.py                    # Moran's I + 999-perm p-values, Limitations (~5s)
python scripts/run_normality_check.py                   # Anderson-Darling/Shapiro-Wilk on baseline residual, Limitations (~1s)
```

These are the long poles of this reproduction path — the first two run all five model
families across many feature-group/baseline/subgroup combinations. `run_real_jucker_sensitivity.py`
imports `compute_agb_jucker_crown` from `src/validation/field_validation.py` (the real,
single, non-species-specific Jucker et al. 2017 equation, distinct from the
`SPECIES_ALLOMETRY` coefficients `run_gkvk_isprs.py` actually uses to label this dataset —
see Table 7 and Materials and methods, "AGB labels").

## 6. Full 5-model sensitivity grid — Tables 3, 5, Figure 4

```bash
python scripts/run_extended_diagnostics.py
```

**This is the long pole**: 5 models × ~13 feature groups × (2 CV fits each
for raw/residual targets) × 1000-resample bootstrap CIs × 199-permutation
significance tests, plus SHAP. Took **2057 seconds (~34 minutes)** on an
8-core CPU with no GPU when generating the manuscript's reported values.
Use `--n-perm 20 --n-boot 200` for a much faster, explicitly-lower-power
smoke test if you are checking the pipeline runs rather than reproducing the
exact reported confidence intervals — bootstrap CIs (1000 resamples) from
this step are used as reported. Its saved `permutation_tests` block
(n=199), however, is superseded for every permutation p-value the manuscript
actually cites: peer review asked for permutation counts of at least 999, so
`scripts/run_permutation_999.py` reruns the identical label-permutation test
(same function, imported from `run_extended_diagnostics.py`, same model and
CV scheme) at n=999 for the four groups the manuscript reports a permutation
p-value for (Gabor, the 16-feature vegetation-index ensemble, the 15-feature
ensemble, and `json_exg_mean` alone):

```bash
python scripts/run_permutation_999.py     # ~2 min; outputs/gkvk/reports/permutation_999_gabor_vi.json
```

All four p-values sit at the 999-permutation resolution floor (p=0.001,
i.e. no null draw among 999 matched or exceeded the observed statistic);
increasing beyond 999 would not change this, since none of the null draws
are close to the observed value.

## 7. Statistical validation and manuscript figures

```bash
python scripts/run_statistical_validation.py
python scripts/generate_paper_figures.py
```

Regenerates `outputs/gkvk/reports/statistical_validation.json` and all 9
figures in `outputs/paper_figures/` (Figure 9, the VI-ensemble annotation-
leakage-correction panel, requires Steps 5b's three JSON outputs to already
exist).

## One-command version

`scripts/gkvk_full_pipeline.py` runs steps 1-7 above in order (imagery
acquisition can be skipped with `--skip_acquire` if `outputs/gkvk/imagery/`
already exists):

```bash
python scripts/gkvk_full_pipeline.py --area demo --source esri --skip_acquire
```

or, on Windows, `gkvk_pipeline.bat demo esri`.

## External validation datasets (Table 4) — independently downloadable

```bash
python scripts/run_neon_external_validation.py       # ~2 MB download
python scripts/run_reforestree_real_validation.py     # ~22 MB download via remotezip
```

Both re-download their own real source data from public archives (NEON
DP1.10098.001; ReforesTree, Reiersen et al. 2022, Zenodo 6813783, CC BY 4.0)
and require no manual staging.

## Second-site Gabor replication (Table 5) — independently downloadable

```bash
python scripts/run_reforestree_gabor_validation.py         # Site 1: Carlos Vera Guevara, n=100
python scripts/run_reforestree_gabor_validation_site2.py   # Site 2: Flora Pluas, n=82
```

Both download their own real orthomosaic tiles (3 tiles total, ~30 MB each) and
`.tfw` world files directly from the Zenodo 6813783 archive via `remotezip`
(HTTP range requests against the ZIP central directory — no full-archive
download). Real GSD is computed from each site's own `.tfw` file independently;
Site 2's crown-relative kernel sizes are independently recalibrated to that
site's own median crown diameter, not reused from Site 1. Both scripts now also
compute 1,000-resample bootstrap CIs for R²_raw/R²_resid (Table 5), added in response to
external peer review.

## What this does NOT cover

- The broader 8-month pipeline (`run_full_pipeline.py`, segmentation/
  detection/species-classification training on synthetic data) is a separate
  capability smoke test, documented in `README.md`, not part of this
  manuscript's evidence.
- `scripts/gkvk_full_pipeline.py`'s Stage 1 (imagery acquisition) is not
  independently re-verified for pixel-identical reproduction (see Section 1's
  limitation above) — everything from Stage 2 onward was re-run and verified
  deterministic against the already-acquired imagery.
