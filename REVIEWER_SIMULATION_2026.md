# Four-Reviewer Attack Simulation

> **HISTORICAL RECORD (marked 2026-07-07):** this document simulates review against
> earlier manuscript states, before both the coordinate-bug fix/re-verification pass and
> the subsequent iForest-format rewrite (section numbering, table numbers, and even the
> target journal referenced below are all superseded — see MANUSCRIPT_DRAFT.md's current
> header). No longer linked from the manuscript itself. Kept as a genuine record of the
> review process that shaped it, not as a description of its current state.

Reviewers 1-3 were simulated against the manuscript state at the start of the first
revision pass (real multi-model benchmark, bootstrap CIs, permutation tests, theory
section added in response). Reviewer D was added in a second revision pass (Q1 upgrade:
real NEON external validation, expanded 5-category leakage taxonomy, uncertainty
quantification for all four metrics, 7 figures) and is simulated against the manuscript
state at the start of that second pass. Notes indicate which concerns each pass already
addresses vs. which remain open; concerns not fully resolved carry into
PRE_SUBMISSION_CHANGES.md and MISSING_EXPERIMENTS_CHECKLIST.md.

---

## Reviewer 1 — Remote Sensing Expert

**Major concerns**

1. **Basemap provenance and radiometric validity.** ESRI World Imagery is a
   commercial cartographic basemap, not a science-grade calibrated product — its
   acquisition parameters (sensor, off-nadir angle, exact date, mosaicking source)
   are not fully disclosed by ESRI and can vary by tile even within one "Zoom-19"
   layer. Applying DOS-1 dark-object subtraction (designed for raw at-sensor
   radiance/DN from a documented sensor) to an already-processed, color-balanced,
   possibly mosaicked cartographic basemap is questionable — DOS-1 assumptions about
   atmospheric path radiance do not clearly hold on post-processed basemap tiles.
   **Required revision:** either justify DOS-1's applicability to this imagery type
   explicitly, or drop the claim that radiometric preprocessing followed a
   principled physical correction, and describe it instead as a heuristic contrast
   normalization step.
2. **Detection completeness (14–29%) undermines "individual tree crown" framing.**
   A partial census biased toward large, isolated crowns changes the crown-area
   distribution seen by the model relative to the true population, which directly
   affects the boundary-edge-density mechanism claimed in Section III-C (edge
   fraction ∝ 1/r) — the paper does not test whether the Gabor-proxy mechanism holds
   at the same strength for the smaller, occluded crowns systematically excluded by
   the current detector.
3. **"Not a GSD artifact" claim (Section III-C) is asserted, not tested across
   GSD.** All three Gabor kernel sizes are evaluated on the *same* 0.30 m GSD
   imagery; varying kernel size in pixels at fixed GSD is not the same experiment as
   varying true GSD. The paper's claim that "the same mechanism applies at any GSD"
   is a generalization beyond the tested condition.

**Minor concerns**
- No comparison to LiDAR-based ITC AGB studies, which is the dominant paradigm in
  the cited literature ([2],[3],[4],[9]); the paper should clarify this is a
  RGB-only, LiDAR-free study earlier and more prominently.
- Watershed segmentation parameters (min area 4 m², min circularity 0.25) are not
  ablated — sensitivity of the 10,483-crown count to these thresholds is unknown.

**Rejection reasons (as currently drafted)**
- The GSD-independence and scale-independence claims are broader than the evidence
  (single site, single true GSD) supports.

**Required revisions**
- Rescope all "any GSD" / "independent of GSD" language to "consistent across the
  three kernel sizes tested at this site's 0.30 m GSD; generalization to other true
  GSDs is not tested."
- Add explicit basemap-provenance limitation.

---

## Reviewer 2 — Forest Biometrician

**Major concerns**

1. **Zero field validation anywhere in the study.** Every AGB value is derived from
   the Jucker (2017) crown-area allometric equation; there is not one field-measured
   DBH, height, or destructively-sampled biomass value in the entire dataset. A
   paper about "biomass estimation" with zero biomass measurements is, from a
   biometrician's standpoint, fundamentally a paper about crown-area geometry, and
   the title/framing should reflect that (the current title, to the paper's credit,
   already leads with "allometric residual diagnostics," which is the right framing
   — but the abstract still uses "above-ground biomass" language in ways that could
   mislead a skimming reader into thinking AGB was measured).
2. **Jucker (2017) equation applied outside its calibration domain.** Jucker et al.
   calibrated pantropical equations on natural/semi-natural tropical forest trees.
   Applying the same crown-area-to-AGB equation, even with "species-specific
   parameters," to coconut palm (a monocot with no secondary growth/wood rings, a
   fundamentally different biomass allocation strategy than dicot trees) and managed
   horticultural mango is a substantial domain-transfer assumption that the
   manuscript does not justify with a citation to palm-specific or
   agroforestry-specific allometric validation. **Required revision:** either cite
   validation for applying Jucker-style equations to palms/managed horticulture, or
   explicitly flag this as an unvalidated assumption with a testable effect on the
   allometric baseline R² (e.g., report the baseline separately for palm vs.
   non-palm crowns).
3. **The json_exg / mango-label circularity (already self-disclosed in Section
   V-C) is a bigger problem than the current framing allows.** The manuscript
   correctly discloses that mango labels used an ExG threshold rule and that this
   creates a possible confound for the json_exg_mean "biological signal" finding.
   But as currently written this is framed as a caveat on one exploratory finding;
   a biometrician reviewer would likely require this be resolved (e.g., by
   re-deriving RBIS/LSI for json_exg_mean on non-mango crowns only, where the
   circularity cannot apply) rather than disclosed and left standing, since it is
   the paper's single strongest "genuine biological signal" claim (LSI=−240).

**Minor concerns**
- No propagated uncertainty on the allometric equation's own parameters (a, b) —
  only the OLS fit R² to this dataset is reported, not the published equation's own
  calibration uncertainty, which would widen any AGB confidence interval
  substantially.
- "Wood density" is not mentioned for the Jucker pathway (Jucker's equation does not
  use wood density directly, unlike Chave); a biometrician would want this
  explicitly noted as a limitation of area-only allometry vs. density-aware
  allometry.

**Rejection reasons (as currently drafted)**
- Applying one allometric family (Jucker, natural-forest calibrated) uniformly
  across palm and dicot species without validation is likely to draw a "not
  appropriate for this species mix" rejection at a biometrics-literate venue
  (Reviewer 2's read of Ecological Informatics-caliber review).

**Required revisions**
- Re-run the mango/json_exg finding restricted to non-mango crowns (feasible with
  existing data — this is a real, runnable check, not a new data collection need).
- Add explicit palm-allometry limitation with citation search for palm-specific
  crown allometry (not currently in the reference list).

---

## Reviewer 3 — Machine Learning Methodology Expert

**Major concerns**

1. **KFold(shuffle=True) ignores spatial autocorrelation between crowns.** Adjacent
   crowns (same or nearby trees, same micro-site, correlated illumination/shadow)
   are very likely to end up split across train and test folds under random
   shuffling. This is a second, independent leakage channel — ordinary spatial
   autocorrelation leakage (Ploton et al. [10], already cited) — layered on top of
   the allometric leakage the paper studies. The paper's own new theoretical section
   (Section III, this revision) explicitly acknowledges this is untested; a
   methodology reviewer will treat this as a required experiment, not an optional
   one, precisely because the paper positions itself as a rigor-focused diagnostic
   study. **Required revision:** report LSI under spatially blocked CV (e.g., grid-
   block or tile-block folds) as a robustness check, or explicitly justify why random
   CV suffices for a per-crown-mean-feature (non-spatial-context) model class.
2. **The allometric residual itself may retain nonlinear geometric information.**
   RBIS and LSI define "genuine biological signal" as anything predicting the OLS
   log-log residual. But if the true log(AGB)-vs-log(area) relationship has any
   curvature, heteroscedasticity, or interaction with diameter not captured by the
   linear log-log OLS fit (R²=0.9976, leaving 0.24% of variance unexplained by
   design), some of that residual variance is still geometric, not biological. A
   feature correlated with that unmodeled nonlinear geometric residual would show
   RBIS > 0 and be misclassified as "genuine biological signal." **Required
   revision:** report LSI/RBIS using a more flexible (e.g., GAM, spline, or RF-based)
   allometric baseline as a sensitivity check, and confirm conclusions (especially
   the json_exg_mean "pure biological" claim) are stable to this choice.
3. **No significance testing, confidence intervals, or multi-model robustness in
   the version reviewed** (addressed by Task 3/5 of this revision — flagged here
   because the *original* draft reported point estimates only, including for the
   central R²_resid≈0 collapse claim, without any test of whether −0.002 is
   distinguishable from 0 under sampling noise).

**Minor concerns**
- SHAP/permutation importance absent in the original draft (addressed by this
  revision).
- No baseline naive/dummy-model comparison beyond the mean predictor (Table I) — a
  "predict median AGB per size decile" baseline would be a more informative floor
  than a global mean predictor, since it isolates whether any feature adds
  information beyond a trivial size-bucket lookup.

**Rejection reasons (as currently drafted)**
- Absence of any spatial-block or nonlinear-baseline robustness check for the
  paper's central claim is disqualifying at a methodology-literate venue (IEEE TGRS,
  ISPRS JPRS) even though the point estimates themselves (LSI=1.000 for Gabor) are
  probably robust — "probably robust" is not sufficient for a paper whose entire
  contribution is a rigor-focused diagnostic.

**Required revisions**
- Spatially blocked CV robustness check (real, runnable: bin crowns by UTM tile
  quadrant, use blocks as CV folds instead of random KFold).
- Nonlinear-baseline residualization sensitivity check (real, runnable: RF-based
  allometric baseline instead of OLS log-log).
- Both of the above are added to this revision's experiment plan as a direct result
  of this simulated review (see TaskList — "additional robustness experiments").

---

## Cross-cutting theme across Reviewers 1-3

All three independently flag the same structural issue from different angles:
**the paper tests robustness of its central claim to feature group and model
choice, but not to (a) spatial split structure, (b) residualization-model choice,
or (c) species/label-construction subgroup.** These three robustness checks are
genuinely missing and are added to the experiment plan below, not just written
around with softer language — this is the difference between a diagnostic paper
that is convincing and one that merely appears rigorous.

---

## Reviewer D — Ecological Statistics Expert

Simulated against the manuscript after the first revision pass (multi-model benchmark,
bootstrap CIs, single-round permutation tests, spatial-block/nonlinear-baseline/
mango-exclusion robustness checks already present).

**Major concerns**

1. **Multiple comparisons across permutation tests not addressed.** Four permutation
   tests are reported (Gabor, VI ensemble, VI-without-ExG, json_exg) without any
   family-wise error or false-discovery-rate correction. With enough simultaneous tests,
   at least one spuriously low p-value becomes likely by chance alone; a paper this
   focused on statistical rigor should not skip this. **Required revision:** apply a
   correction (Benjamini-Hochberg is standard and appropriate here) and report both raw
   and adjusted p-values.
2. **Pseudoreplication / effective sample size is not addressed.** All headline
   statistics (R², LSI, bootstrap CIs, permutation tests) treat n=10,483 crowns as
   10,483 independent observations. Crowns are spatially clustered (same tile, same
   micro-site, often the same or adjacent trees for multi-bole individuals), which
   inflates the effective degrees of freedom relative to the true information content
   of the sample — this is a distinct concern from the spatial *leakage* the paper's
   spatial-block CV check addresses (Section III-B/V-E draws that distinction for
   leakage, but does not address the separate pseudoreplication concern for the
   reported standard errors and CIs themselves, which are computed by row-level
   bootstrap and therefore silently assume independence).
3. **Cohen's f² thresholds are imported from psychology/social-science convention
   (Cohen, 1988) without ecological calibration.** Labeling an R²=0.29 fit as "medium"
   effect size uses a threshold convention not validated for remote-sensing or
   forest-ecology R² distributions, which are often systematically higher or lower than
   the social-science baseline Cohen's thresholds were calibrated against. **Required
   revision:** either drop the qualitative "small/medium/large" labels and report raw
   f² only, or explicitly caveat that the labels are conventional, not
   domain-calibrated.
4. **Retransformation bias (Baskerville correction) is not addressed for any
   log-scale fit reported.** OLS fit in log-space (as used throughout this paper for the
   allometric baseline and RPPT models) produces a biased estimator of the arithmetic-
   scale target when back-transformed (exp), a well-known issue in forest biometrics
   since Baskerville (1972). This paper reports all results in log-space (R² on
   log-AGB, log-residuals) and never back-transforms to kg for a headline claim, which
   avoids the sharpest form of this problem, but the AGB summary statistics reported in
   the NEON validation (Section V-H: "AGB mean = 91.15 kg") *are* back-transformed
   without a smearing/bias correction, and should be flagged as approximate.

**Minor concerns**

- Genus-level (not species-level) wood density averaging in the NEON Chave-equation
  test introduces an unquantified additional source of AGB uncertainty not propagated
  into the reported R².
- No distributional check (e.g., Shapiro-Wilk on residuals, or a Q-Q plot) is reported
  for the allometric residual, despite Figure 6b visually showing a non-normal
  (bimodal, species-driven) residual distribution that OLS's standard-error theory
  technically assumes away.

**Rejection reasons**

- The multiple-comparisons gap (Major 1) is a straightforward, low-cost fix and would
  likely draw a minor-revision request rather than rejection at most venues, but its
  absence undercuts the paper's stated identity as a statistical-rigor contribution.
- Pseudoreplication (Major 2) is a harder, more fundamental gap; a statistics-literate
  reviewer could plausibly treat this as a required-before-acceptance item rather than
  a minor note, since it affects the validity of every reported CI and p-value in the
  paper, not just one result.

**Required revisions**

- Apply Benjamini-Hochberg correction to the four permutation-test p-values (real,
  runnable, cheap — completed in this revision; see Section V-B, "Because four
  permutation tests are reported together...").
- Add explicit caveats for Cohen's f² threshold provenance and Baskerville
  retransformation bias (completed in this revision; see Section VI-F, Limitations,
  new items).
- Pseudoreplication / effective sample size correction (e.g., a mixed-effects or
  cluster-robust variance estimator treating spatial block as a random effect) is
  **not implemented in this revision** — it would require re-deriving every CI and
  p-value in the paper under a clustered-variance estimator, a substantial undertaking
  flagged in MISSING_EXPERIMENTS_CHECKLIST.md rather than attempted partially.
