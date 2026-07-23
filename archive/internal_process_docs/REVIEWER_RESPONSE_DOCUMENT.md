# Reviewer-Response Document

> **HISTORICAL RECORD (marked 2026-07-07):** written against an earlier manuscript
> state; section/table numbering below is superseded by the current
> MANUSCRIPT_DRAFT.md (rewritten for iForest submission format). No longer linked from
> the manuscript itself. Kept as a genuine record of the review process.

Point-by-point response to REVIEWER_SIMULATION_2026.md, mapping each simulated concern to
what changed in this revision of MANUSCRIPT_DRAFT.md. Concerns are quoted/paraphrased;
"Status" indicates whether the concern is resolved, partially resolved, or remains open
(and why).

---

## Reviewer 1 — Remote Sensing Expert

| # | Concern | Response | Status |
|---|---|---|---|
| Major 1 | DOS-1 applied to an uncalibrated commercial basemap is questionable | Reframed explicitly as a heuristic contrast normalization, not a validated physical correction (Section II, "Imagery" paragraph; Limitation 5) | **Resolved by disclosure**, not by new validation. A genuine fix would require either sensor documentation from ESRI or dropping DOS-1 in favor of a documented alternative — not attempted this revision. |
| Major 2 | Partial census (14–29%) biased toward large crowns undermines the boundary-edge-density generalization claim | Added explicit statement that the mechanism's strength is not claimed to generalize to smaller/occluded crowns excluded by the detector (Section II, "Crown detection" paragraph) | **Resolved by scope narrowing.** Not resolved by new data — no additional smaller-crown validation was run. |
| Major 3 | "Not a GSD artifact" claim untested across true GSD | Removed the "not a GSD artifact" claim; replaced with explicit statement that only kernel size was varied at one true GSD, and generalization to other true GSDs is untested (Section IV-C, Limitation 6) | **Resolved by removing the overclaim.** Not resolved by new evidence — a second-GSD dataset was not tested. |
| Minor | No LiDAR comparison | Not addressed; out of scope for an RGB-only diagnostic paper, but the RGB-only framing is now stated earlier (Section II) | Open, low priority |
| Minor | Watershed parameters not ablated | Not addressed this revision | Open |

## Reviewer 2 — Forest Biometrician

| # | Concern | Response | Status |
|---|---|---|---|
| Major 1 | Zero field validation; "biomass" framing risks misleading skimming readers | Added explicit statement in Section II that "biomass" throughout means "Jucker-equation-derived AGB label" unless field validation is discussed | **Resolved by disclosure.** Not resolved by new field data — none was collected. |
| Major 2 | Jucker equation applied to palm (monocot) and managed mango outside its natural-forest calibration domain | Added as an explicit, named limitation (Section II; Limitation 2) rather than left implicit in "species-specific parameters" language | **Resolved by disclosure.** A full fix (palm-specific allometry citation or per-species baseline R² breakdown) was not run this revision — flagged in Missing Experiments Checklist. |
| Major 3 | json_exg/mango circularity should be resolved, not just disclosed | **Directly resolved.** Ran the mango-subgroup exclusion test (Section V-E); the "genuine biological signal" claim reversed entirely (RBIS 0.243→0.000, LSI −241→+1.0) | **Resolved — the reviewer was right, and the paper's own claim changed as a result.** This is the single largest content change in this revision. |
| Minor | No propagated allometric-parameter uncertainty | Not addressed this revision | Open |
| Minor | No wood-density discussion for the Jucker (area-only) pathway | Not addressed this revision | Open |

## Reviewer 3 — Machine Learning Methodology Expert

| # | Concern | Response | Status |
|---|---|---|---|
| Major 1 | Random KFold ignores spatial autocorrelation between crowns | **Directly resolved.** Ran spatially blocked GroupKFold CV (16 blocks) for Gabor, VI ensemble, and json_exg (Section V-E). LSI values essentially unchanged from random CV for all three groups. | **Resolved — tested, not just discussed.** Only 3 of 7 feature groups were checked; see Missing Experiments Checklist. |
| Major 2 | OLS residual may retain nonlinear geometric information, contaminating "genuine biological" claims | **Directly resolved for 3 groups; discovered a major finding.** Ran an RF-based nonlinear allometric baseline (Section V-E). Gabor unaffected; VI ensemble's LSI magnitude roughly halved (still same sign); and — independently — the geometry-only group's RF R²_resid (0.330) revealed that Random Forest can recover substantial "residual" signal from pure shape descriptors alone, used as a negative-control noise floor against which json_exg_mean's own RF residual signal (0.198) falls short (Section V-E, VI-D). | **Resolved for the groups tested; explicitly flagged as incomplete for "full", "geometry", "spectral_only" under the nonlinear-baseline check specifically (Limitation 7).** |
| Major 3 | No significance testing/CIs/multi-model robustness in the original draft | **Directly resolved.** Bootstrap 95% CIs (1,000 resamples) and permutation tests (199 permutations, Ridge) added for all headline claims; five-model benchmark (Ridge, Elastic Net, RF, XGBoost, LightGBM) replaces the original two-model comparison (Section IV-E–F, V-B–D). | **Resolved.** Permutation testing was restricted to Ridge only for compute-time reasons; disclosed as Limitation 8, not hidden. |
| Minor | SHAP/permutation importance absent | **Resolved.** Added for RF, XGBoost, LightGBM (impurity importance + permutation importance + SHAP) and linear coefficients for Ridge/Elastic Net (Section V-F). | Resolved |
| Minor | No size-decile-bucket baseline beyond global mean | Not addressed this revision | Open |

---

## Cross-Cutting Outcome

Two of the three reviewers' most serious concerns (Reviewer 2's Major 3, Reviewer 3's Major
1 and 2) were not just disclosed but **directly tested with new code and real data**, and
one of those tests reversed a previously reported finding (the json_exg_mean "biological
signal" claim). This is reported in the manuscript itself (Section VII) as part of the
paper's methodological argument, not hidden as an inconvenient result.

Concerns not resolved this revision (real field validation, palm-allometry literature
search, cross-site replication, GSD generalization test, complete nonlinear-baseline
coverage, tree-ensemble permutation tests, watershed parameter ablation, allometric
parameter uncertainty propagation) are consolidated in MISSING_EXPERIMENTS_CHECKLIST.md.

---

## Reviewer D — Ecological Statistics Expert (Q1 upgrade pass)

| # | Concern | Response | Status |
|---|---|---|---|
| Major 1 | No multiple-comparisons correction across the four permutation tests | **Directly resolved.** Applied Benjamini-Hochberg FDR correction (`scipy.stats.false_discovery_control`); all three significant results remain significant (adjusted p=0.0067), Gabor remains non-significant (Section V-B). | Resolved |
| Major 2 | Pseudoreplication / effective sample size not addressed for any reported CI or p-value | Added as an explicit, named limitation (Section VI-F, item 10) distinguishing this from the already-tested spatial-*leakage* question. **Not resolved by new analysis** — would require re-deriving every CI/p-value under a clustered-variance estimator; flagged in MISSING_EXPERIMENTS_CHECKLIST.md as a substantial undertaking, not attempted partially. | Open, disclosed |
| Major 3 | Cohen's f² thresholds are social-science convention, not ecologically calibrated | Added as an explicit limitation (Section VI-F, item 11). | **Resolved by disclosure**, not by re-calibration. |
| Major 4 | Retransformation (Baskerville) bias not addressed for back-transformed AGB stats | Added as an explicit limitation scoped to the one back-transformed statistic in the paper (NEON GUAN mean/median AGB kg, Section VI-F, item 12); all headline R² results remain in log-space, where this bias does not directly apply. | Resolved by disclosure |
| Minor | Genus-level (not species-level) wood density in NEON check | Not addressed this revision | Open |
| Minor | No distributional check on allometric residuals despite visible non-normality | Not addressed this revision; Figure 6b's bimodality *was* independently verified as species-driven (Section V-A/List of Figures caption) but no formal normality test was run | Open |

### Updated Cross-Cutting Outcome (both revision passes)

Across both passes, five reviewer-identified gaps were closed with new real analysis
(spatial-block CV, nonlinear-baseline sensitivity, mango-subgroup exclusion,
Benjamini-Hochberg correction, feature-level PDS/RBIS bootstrap CIs) and one of those
(mango-subgroup exclusion) reversed a headline finding. Two gaps remain open by explicit
disclosure rather than by omission (pseudoreplication/effective sample size; genus-level
wood density uncertainty) — both are named, both are in MISSING_EXPERIMENTS_CHECKLIST.md,
and neither is minimized in the manuscript's own Limitations section.
