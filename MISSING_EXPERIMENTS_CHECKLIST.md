# Missing Experiments Checklist

Everything below is a real, identified gap — not a hedge. Each item states what's missing,
why it matters, and what would be required to close it. Nothing here is filled with
placeholder or synthetic numbers; these are honestly reported absences.

## Resolved this session (previously blocked)

1. **Real ReforesTree tabular validation — RESOLVED 2026-07-03.** Previously blocked on
   local disk space (7.5 GB zip). Resolved by discovering the archive's tabular data
   (bounding-box crown annotations + field measurements, ~22 MB) is independently
   downloadable via partial remote ZIP access (`remotezip` package, HTTP range requests
   against the ZIP central directory), without downloading the 7.5 GB of orthomosaic
   imagery. Real result now in Table IV (n=2,621, R²=0.0024). **What remains open:** the
   Gabor-texture/imagery-feature portion of RPPT is still untested at ReforesTree (or
   NEON), since neither archive's actual imagery was downloaded — this is a real,
   separate gap (see item 2 below), not resolved by the tabular-data check.

## Partially resolved this session (real, small-sample; larger replication still open)

2. **Full imagery-based RPPT replication at ReforesTree — FURTHER RESOLVED
   2026-07-07 (originally partially resolved 2026-07-03).** A real, two-site
   Gabor-texture test is now complete: Site 1 (Carlos Vera Guevara, one ~30 MB tile,
   n=100) and Site 2 (Flora Pluas, two ~30 MB tiles, n=82, `scripts/
   run_reforestree_gabor_validation_site2.py`), same Gabor extraction code as GKVK,
   reported in manuscript Table VI / Section V-J. Result at **both independent sites**:
   no detectable Gabor signal in either direction (both R²_raw and R²_resid negative),
   an inconclusive-but-real outcome at each site, not a confirmed replication of GKVK's
   LSI≈0.83-0.94 pattern — but now two independent, mutually consistent data points
   instead of one. **What remains open:** total real imagery-based n is 182, still an
   order of magnitude below GKVK's 10,483, and 4 of ReforesTree's 6 sites remain
   untested at the imagery level (each individually downloadable via the same
   `remotezip` method now demonstrated twice) — extending to those sites, and/or a
   second dataset entirely independent of ReforesTree, remains the highest-value
   remaining experiment for a fully-powered generalization claim.

3. **Field-measured DBH/AGB at GKVK.** Zero field measurements exist in this dataset. This
   is the single largest validity gap in the paper and cannot be closed with existing data
   — it requires a field campaign (destructive or non-destructive DBH/height sampling on a
   subset of crowns).
4. **Palm-specific allometric validation.** The paper flags (Limitation 2) that applying
   Jucker's natural-forest-calibrated equation to coconut palm is unvalidated. Closing this
   requires either a literature search for palm-specific crown allometry (feasible without
   new data collection — not done this revision) or field data on palm AGB specifically.
5. **Second true-GSD replication.** The boundary-edge-density mechanism (Section IV-C) was
   tested across three Gabor kernel sizes at one true sensor GSD (0.30 m). Testing at a
   genuinely different GSD (e.g., 1 m or 5 cm imagery of the same site) would test the
   "not a GSD artifact" claim the paper now explicitly does NOT make.
6. **Deep learning architecture RPPT test.** Stated as a hypothesis (Section VI-E), not
   tested. Would require training a CNN/ViT on crown image patches and applying the same
   RPPT residual-target comparison.
7. **Watershed segmentation parameter ablation.** Sensitivity of the 10,483-crown count to
   the minimum-area (4 m²) and minimum-circularity (0.25) thresholds is unknown.
8. **Crown-detection pipeline determinism check.** Whether re-running the detection
   pipeline on the same input tile reproduces bit-identical output (same 10,483 crowns) has
   not been verified in this session — flagged in REPRODUCIBILITY_RPPT_PAPER.md.

## Real, runnable, not done due to scope/time in this revision

9. **Nonlinear-baseline sensitivity check for the remaining 4 of 7 feature groups.** Run
   for Gabor, VI ensemble, json_exg (`scripts/run_robustness_checks.py`). Not run for
   "full", "geometry", "spectral_only" — Section VI-D's interpretation of the RF full-model
   LSI≈0.02–0.03 as likely baseline-artifact-dominated is an inference from the geometry
   negative control, not a directly re-verified result for that specific group.
10. **Permutation significance tests for tree-ensemble models.** Currently Ridge-only
   (Section IV-F, Limitation 8) for compute-time reasons (full sweep across all 5 models ×
   7 groups × 999 permutations was estimated at multiple hours). A reduced sweep (e.g., RF
   only, on the 4 central groups, at 199 permutations) is feasible and was not run.
11. **Allometric equation parameter uncertainty propagation.** Only the OLS fit R² to this
    dataset is reported; the Jucker (2017) equation's own published parameter confidence
    intervals are not propagated into any AGB or LSI confidence interval in this paper.
12. **Size-decile-bucket baseline.** Reviewer 3 (minor concern) suggested a "predict
    median AGB per size decile" baseline as a more informative floor than the global mean
    predictor in Table I. Not implemented.
13. **Software-engineering packaging for Environmental Modelling & Software submission.**
    Per JOURNAL_SUITABILITY_ANALYSIS.md, that venue specifically expects an installable,
    tested module rather than standalone scripts. `src/evaluation/leakage_metrics.py`
    exists but has no test suite verified in this session, no packaging (setup.py/pyproject),
    and no documented API beyond docstrings.
14. **Clustered-variance / pseudoreplication correction (Reviewer D, Major 2).** All
    reported CIs and p-values use row-level bootstrap/permutation, treating n=10,483
    crowns as independent despite real spatial clustering. Closing this requires
    re-deriving every CI and p-value in the paper under a clustered-variance estimator
    (e.g., a random-effect for the 16 spatial blocks already used for the spatial-block
    CV check) — substantial, not attempted. Manuscript Limitation 10 (Section VI-F)
    states reported uncertainty should be read as a lower bound.
15. **Species-level (not genus-level) wood density for the NEON Chave-equation check
    (Reviewer D, minor).** `scripts/run_neon_external_validation.py` averages wood
    density to genus level; species-level lookups (where available in the Zanne et al.
    2009 database) would reduce this source of uncertainty, not currently quantified.
16. **Normality/distributional check on the allometric residual (Reviewer D, minor).**
    Figure 6b shows a visibly non-normal, bimodal residual distribution, confirmed to be
    species-driven (real check performed, Section V-A). No formal normality test
    (e.g., Shapiro-Wilk) or discussion of its implications for OLS standard-error theory
    is reported.

## Explicitly out of scope (not gaps, just boundaries stated in the paper)

- Multi-temporal (dry/monsoon) imagery comparison — not part of this paper's claims.
- Species classification accuracy validation — species labels are used only for the
  mango-exclusion robustness check (Section V-E), not as a primary result.
- Carbon stock / IPCC conversion — not part of this manuscript (that material exists
  elsewhere in this repository for the broader 8-month pipeline project but is not part of
  the RPPT paper's claims).
