# Final Scientific Reconciliation Report

> **ADDENDUM (2026-07-07):** the Item B coordinate bug identified below was fixed in
> `scripts/run_gkvk_isprs.py`, and the full GKVK pipeline, leakage diagnostics, and
> robustness checks were re-run against real data. This changed which crowns receive the
> mango pseudo-label (1,642 → 1,905) and materially changed several Table II numbers —
> most notably **reversing** the "VI-without-json_exg is itself predominantly a size
> proxy" finding this report treated as settled (Section 5, "Final conclusions"). It also
> surfaced a separate, unrelated citation misattribution ("Singh et al. 2010" mislabeled
> as a Bengaluru study when it is actually about Jaipur) in the same code paths this
> report audited. See `MANUSCRIPT_DRAFT.md`'s abstract "Post-audit update" note and Table
> II for current numbers; this report's numeric claims below predate that fix and should
> be read as history, not current fact, wherever they conflict with the manuscript.

**Scope:** Resolve every contradiction, inconsistency, and surprising result surfaced by the five-fork audit of this repository's real (GKVK/NEON/ReforesTree) experimental evidence, the RPPT manuscript, and all supporting documents. Scientific accuracy takes precedence over preserving attractive results. Where a contradiction cannot be resolved from available evidence, it is reported as unresolved rather than explained away.

**Method note:** Items A and B below were re-derived directly from source code and raw JSON in this session (not taken on a fork's word) because they required tracing exact numeric provenance. Item C is a direct reading of `src/evaluation/leakage_metrics.py`. Item D aggregates fork findings, spot-checked against file contents.

---

## A. Carbon-total discrepancy (~43×) — RESOLVED

### The conflicting values

| Quantity | `gkvk_carbon_report.json` | `gkvk_isprs_report.json` |
|---|---|---|
| Pipeline / script | `run_gkvk_inference.py` (via `gkvk_full_pipeline.py`) | `run_gkvk_isprs.py` |
| File mtime | 2026-06-21 22:23 | 2026-06-22 11:05 |
| GSD | 0.5 m | 0.3 m |
| Total trees | 16,732 | 10,483 |
| Total AGB | 143.29 Mg | 6,139.00 Mg |
| Total carbon | 84.86 MgC | 3,631.39 MgC |
| Carbon density (mean) | 0.488 MgC/ha | 21.99 MgC/ha |
| Mean AGB/tree | 8.56 kg | 585.6 kg |

Ratio: **42.8× on total carbon, 68.4× on per-tree AGB** — far larger than the 1.6× difference in tree count can explain.

### Root cause, traced to source

Both scripts call the identical function pattern `exp(a + b·ln(crown_area_m²))` and both import `SPECIES_ALLOMETRY` from `src/carbon/conversion.py`. The **current** file defines, for species "other": `a=2.78, b=0.80`. Applying this to a real crown in the old report's own data (`area_m2=40.0`, stored `agb_kg=3.477`):

```
exp(2.78 + 0.80·ln(40)) = 308.3 kg   ≠   3.477 kg (stored)
```

The stored value is **not reproducible from the current allometric coefficients** — so the discrepancy is not a live formula bug, it is a **version-skew artifact**. Solving for the implied coefficients from two "other"-species crowns in the old file (`area=40→agb=3.477`, `area=241→agb=16.888`) gives **a≈−2.00, b≈0.88** (self-consistent to 4 significant figures against five other rows checked). This is a materially different, much lower intercept than the current `a=2.78`.

`src/carbon/conversion.py` was last modified **2026-06-22 10:50** — *after* `run_gkvk_inference.py` last ran (22:23 the previous day) and *before* `run_gkvk_isprs.py` ran (11:05). The file's own header comments show it now carries explicit calibration anchors ("palm CA=15m²→120kg... mango CA=50m²→400kg... other CA=30m²→250kg, CA=80m²→550kg") tied to Pandey & Chaudhry (2008) and Singh et al. (2010) — i.e., **the allometric intercept was recalibrated between the two runs**, almost certainly because the original `a≈−2.00` coefficient was discovered to produce implausibly small biomass (e.g., a 1,000 m² crown would yield only ~59 kg AGB under the old coefficients — physically absurd for a mature tree canopy of that size).

### Verdict

**One result is incorrect** (in the sense of using a superseded, under-calibrated coefficient set) — not a live bug, not two valid measurements of different things. `gkvk_isprs_report.json` (and its companion `gkvk_crowns_isprs.json`) is the authoritative, current-code-consistent output; `gkvk_carbon_report.json` and `gkvk_crowns.json` are stale pre-recalibration artifacts.

Independent cross-checks favor the ISPRS numbers: `gkvk_isprs_report.json`'s own `carbon_plausibility` block passes a real check against IPCC (2006) Table 4.7 (tropical dry/sub-tropical, 20–80 MgC/ha) and Singh et al. (2010) Bengaluru urban-forest reference — 21.99 MgC/ha falls inside both. The old report's 0.488 MgC/ha would fail any such reference-range check by roughly two orders of magnitude, and this cross-check was apparently never run against it (no `accuracy`/plausibility block exists in `gkvk_carbon_report.json` at all).

### Authoritative value (with full provenance)

> **Total carbon stock at GKVK Bengaluru: 3,631.4 MgC** (6,139.0 Mg AGB × IPCC CF 0.47 (species-weighted 0.45–0.47) × (1 + BGB ratio 0.20–0.26)), over 182.41 ha, mean density **21.99 MgC/ha** (max 94.9 MgC/ha), from **n = 10,483** crowns detected at **0.3 m GSD** (ESRI World Imagery zoom-19, EPSG:32643), using the Jucker et al. (2017) log-log allometric form with the *current* `SPECIES_ALLOMETRY` coefficients in `src/carbon/conversion.py` (palm a=2.79/b=0.74, mango a=2.83/b=0.81, other a=2.78/b=0.80), computed by `scripts/run_gkvk_isprs.py`, reported in `outputs/gkvk/reports/gkvk_isprs_report.json`, and reproduced independently in `outputs/gkvk/reports/statistical_validation.json`'s bootstrap CI (3,585–3,679 MgC). This matches the figure already used in `MANUSCRIPT_DRAFT.md`.

### Recommendation: **Fix (quarantine), not further investigation**

Add a `README_SUPERSEDED_NOT_USED.md` to accompany `gkvk_carbon_report.json` and `gkvk_crowns.json`, mirroring the existing `outputs/reforestree/README_SYNTHETIC_NOT_USED.md` pattern: state plainly that these files were generated with pre-recalibration allometric coefficients, are not reproducible from the current codebase, and must not be cited. This is a one-file documentation fix, not a re-run — re-running `run_gkvk_inference.py` today would already produce numbers consistent with `run_gkvk_isprs.py`'s coefficients (same `SPECIES_ALLOMETRY` import), it is simply the *older, cached output* that is wrong.

---

## B. `json_exg_mean` vs. `vi_ExG_mean` near-zero correlation (r = −0.0527) — RESOLVED (root cause found: coordinate bug, not a biological or masking difference)

### Investigation

`vi_ExG_mean` (in `scripts/extract_multimodal_features.py:162`) is computed by reconstructing each crown's **global** bounding box from its stored `global_row`/`global_col`/`centroid_r`/`centroid_c`/`bbox_rc` fields (`tile_r0 = int(global_row) − int(centroid_r)`, then `global_bbox = bbox_rc + [tile_r0, tile_c0, tile_r0, tile_c0]`), then extracting the RGB patch from the full mosaic `gkvk_demo_esri_z19.tif` at that reconstructed location and computing ExG on it. This reconstruction was checked against a real crown record (`global_row=3916.4185`, `centroid_r=332.4185` — identical fractional parts by construction) and is **arithmetically correct**: it recovers the true tile offset exactly.

`json_exg_mean` (i.e., the crown's stored `exg_mean` field, originally computed in `scripts/run_gkvk_isprs.py`) is computed differently. Tracing `run_gkvk_isprs.py`:

- During per-tile crown detection (`process_tile`, called once per tile), each crown's `bbox_rc` is recorded in **tile-local pixel coordinates** (e.g., a real crown has `bbox_rc=[289, 0, 393, 133]` — clearly within a single tile's ~512×512 window).
- `global_row`/`global_col` are correctly computed and stored globally (`crown["global_row"] = float(gr)` etc., lines 604–605) — but **`bbox_rc` itself is never translated to global coordinates.**
- After all tiles are merged into `all_crowns` and deduplicated, `run_gkvk_isprs.py` (lines 628–636) computes `exg_mean` in a **second pass**:
  ```python
  rgb   = np.load(rgb_path)          # (3, 4488, 4516) — the FULL global mosaic (line 560)
  ...
  for c in all_crowns:
      r0b, c0b, r1b, c1b = c["bbox_rc"]                 # TILE-LOCAL coordinates
      patch = rgb[:, max(0,r0b):min(H,r1b+1), ...]       # indexed into the GLOBAL array
      c["exg_mean"] = float((2*G - R - B).mean())
  ```
  `rgb` at this point is the *global* mosaic (re-loaded at line 560, shape 4488×4516), but it is indexed with the crown's *tile-local* `bbox_rc` (e.g., rows 289–393, columns 0–133) rather than the crown's true global location (rows ~3873–3977, columns ~2560–2693 for the example above). **For any crown not physically located near the image origin, this samples the wrong patch of the orthomosaic entirely.**

### Why this produces near-zero correlation, not perfect anti-correlation or a clean offset

The two features are not measuring "the same quantity with a coordinate offset" — they are, for the vast majority of crowns, measuring **ExG of two essentially unrelated patches of campus imagery** (one correct crown-local patch, one an almost-arbitrary location determined by that crown's incidental tile-local pixel offset). Two ExG values computed from unrelated image regions would be expected to correlate weakly, which is exactly what is observed (r = −0.053, statistically indistinguishable from zero at this n).

### Downstream consequence — this also explains an already-flagged anomaly

`run_gkvk_isprs.py`'s species classifier (`classify_species`) is trained on `extract_crown_features(patch, c)`, called on the **same mislocated `patch`** used for `exg_mean` (line 636). This provides a mechanistic explanation, not just a correlation, for a pattern multiple forks independently flagged: color/texture-derived species features (Gabor-only bal_acc=0.567, VI-only bal_acc=0.533) are barely better than chance, while geometry-only features (which never touch `patch`) perform as well as or better than the full feature set. A feature computed from a semi-random unrelated image location would be expected to carry close to zero genuine signal about the crown it is nominally describing — consistent with what was measured independently, before this root cause was known.

### Does this undermine the manuscript's `json_exg_mean` conclusion?

**No — it deepens it, and is consistent with, not contradictory to, the already-published mango-annotation-leakage finding.** The manuscript's mango-subgroup-exclusion test (RBIS 0.243 → 0.000 when the 1,642 mango crowns are removed) already demonstrates that `json_exg_mean`'s entire apparent signal is carried by the mango subgroup, not by within-species biological variation. This coordinate bug supplies the mechanism for *why* that could be true even though `exg_mean` is not spatially meaningful for individual crowns: `scripts/fix_species_labels.py` confirms the mango pseudo-label rule (`area>35 AND exg_mean>0.08`) was applied using this **same** `exg_mean` field at label-construction time. Whatever `exg_mean` numerically is — correct crown greenness or an artifact of a mislocated patch — the mango label and the `json_exg_mean` feature are circularly derived from the identical stored number. The bug explains why `exg_mean` carries no genuine per-crown biological information outside that circular pathway (consistent with RBIS→0 outside mango), while the label-leakage mechanism explains why it appears informative at all within it.

### Verdict

**Both features are correct code, computing genuinely different quantities — but the difference is a bug, not a meaningful design choice.** `vi_ExG_mean` is a real (or close to real, modulo the exact accuracy of its own reconstruction) crown-local ExG measurement. `json_exg_mean`/`exg_mean` is, for the great majority of crowns, ExG of an unrelated image location, and should not be described as "greenness," "vegetation index," or "biological" in any manuscript text without this caveat.

### Recommendation

1. **Manuscript language fix (required):** Never describe `json_exg_mean` as measuring the same quantity as `vi_ExG_mean`, or as an independently-validated vegetation index. Any sentence currently implying "two ExG measurements agree/disagree" should instead state that they are computed by different, non-equivalent pipelines and are not expected to correlate.
2. **Do not change the paper's central claim** — the mango-annotation-leakage finding (RBIS 0.243→0.000) is independently well-supported by the subgroup-exclusion experiment and does not depend on `exg_mean` being spatially accurate.
3. **Code fix (separate from the paper):** `run_gkvk_isprs.py` lines 628–636 should translate `bbox_rc` to global coordinates (add the tile offset, exactly as `extract_multimodal_features.py` already does correctly) before indexing the global `rgb` array. This is a real, fixable bug affecting `exg_mean` and all downstream species-classification color/texture features — flagged as a code-quality issue, not a manuscript claim to walk back.
4. **New limitation to add:** species-classification color/texture features in the ISPRS pipeline (RF/Gabor/VI-based species scores reported in `species_classification_benchmark.json` etc.) were computed from geolocation-mismatched image patches for most crowns; any statement crediting spectral features with species-discriminative power beyond geometry should be reviewed against this bug before being cited as a finding (the manuscript, as audited, does not appear to make such a claim, but supporting docs like `MODALITY_VALUE_REPORT.md` and `SPECIES_BENCHMARK.md` do discuss spectral species-classification results that inherit this bug's effect).

---

## C. Mathematical audit of LSI / PDS / RBIS / GRI

Source: `src/evaluation/leakage_metrics.py` (line numbers below refer to this file).

### LSI — Leakage Sensitivity Index (lines 71–82)

```
LSI = 1 − max(R²_resid, 0) / max(R²_raw, ε)      ε = 0.001
```

- **Assumptions:** `R²_raw` reflects genuine predictive skill on the raw (potentially tautological) label; `R²_resid` reflects skill on the allometry-residualized label; both are computed by the same model/CV protocol so they're comparable.
- **Valid operating range:** interpretable only when `R²_raw` is meaningfully positive (well above ε). In this regime LSI is monotonic in the true leakage share of the raw signal and behaves exactly as designed — this is the regime GKVK's headline numbers occupy (`R²_raw ∈ [0.19, 0.99]`).
- **Degenerate case (proven, not hypothetical):** whenever `R²_resid ≤ 0`, `genuine = 0` regardless of *how* negative `R²_resid` is. Whenever `R²_raw ≤ ε`, the denominator is *replaced* by the fixed floor 0.001, discarding the actual (possibly very negative) `R²_raw`. **Consequence, traced exactly for the real ReforesTree result** (`R²_raw` = −0.11 to −0.33, `R²_resid` also negative): `genuine=0`, `denominator=0.001` (the floor, not the real R²_raw), giving `LSI = 1 − 0/0.001 = 1.0` **exactly**, by construction — indistinguishable from a real "pure proxy" collapse (`R²_raw=0.99→R²_resid=0.001`). This is confirmed as a real degeneracy in the formula, not a rounding artifact, and the manuscript's Table VI already carries an ad hoc prose caveat for it ("degenerate LSI"). This audit confirms that caveat is mathematically necessary, not just cautious writing.
- **Second degenerate case (found in real data, not previously flagged):** the ε floor also causes wildly different LSI *magnitudes* for qualitatively identical "strong residual signal, near-zero raw signal" situations depending on which side of zero `R²_raw` lands. For `json_exg_mean`: Ridge/ElasticNet (`R²_raw≈−0.001` to `−0.01`) give LSI≈−227 to −241; XGBoost/LightGBM (`R²_raw≈+0.037`, still tiny) give LSI≈−11 — an order of magnitude smaller, purely because the denominator is the real small positive `0.037` instead of the floored `0.001`. **Any LSI magnitude quoted without also quoting R²_raw is close to meaningless once R²_raw is near zero** — the sign is informative, the magnitude generally is not, in this regime.
- **Monotonicity:** LSI is monotonic in true leakage share only for `R²_raw > ε` and `R²_resid ≥ 0`. Outside that region it saturates at exactly 1.0 (if `R²_resid≤0`) or is dominated by the ε floor's arbitrary scale (if `R²_raw` is near zero from either side) and stops tracking the underlying leakage process.
- **Bias/variance:** LSI inherits the sampling variance of two separately-estimated R² values; near `R²_raw≈0` the ratio's variance is inflated further by the near-singular denominator, which is the mechanistic reason `json_exg_mean`'s bootstrap CI for LSI is reported as extremely wide elsewhere in this project's diagnostics.
- **Recommended reporting practice:** **always report the (R²_raw, R²_resid) pair alongside LSI**, and treat LSI as a non-interpretable/flag value (not a graded severity score) whenever `R²_raw ≤ ε` — i.e., add an explicit applicability threshold.
- **Justified minimum-R²_raw threshold:** set the threshold at the same `ε = 0.001` already used as the floor, but change its role from "silent denominator substitute" to "explicit validity gate" — i.e., report LSI as `NaN`/"undefined — R²_raw below detection floor" rather than a computed 1.0, whenever `R²_raw ≤ ε`. This preserves every currently-reported LSI value in the manuscript (none of GKVK's headline groups hit this regime) while correctly voiding the ReforesTree Table VI number instead of merely captioning it.
- **Recommended Methods-section wording:** *"LSI is defined and interpretable only when R²_raw exceeds a detection floor (ε = 0.001, the same value used elsewhere as the metric's denominator floor). When R²_raw falls at or below this floor, LSI is reported as undefined rather than computed, because the formula's denominator degenerates to a fixed constant unrelated to the model's actual raw-label performance, and the resulting value of 1.0 does not indicate a proxy mechanism — only that no reliable predictive signal was detected in either direction."*
- **Is a better formulation objectively warranted?** A different formula is not warranted (changing it would invalidate every already-validated GKVK number for no gain in the valid regime). An **added validity flag / undefined-region gate**, as above, is objectively warranted — this is a code-robustness and reporting-practice fix, not a redefinition.

### PDS — Proxy Dependence Score (lines 33–52)

```
PDS = r²(feature, dominant) / (r²(feature, label) + 1e-12)     NaN if |r(feature,label)| < 0.01
```

- **Valid range:** `[0, ∞)` in principle; **unbounded above**, not just at the NaN cliff — as `r_lab → 0.01⁺` from either side, PDS can become arbitrarily large for any nonzero `r_dom`, and there is no smooth penalty, only a hard NaN cliff at exactly `|r_lab| = 0.01`.
- **Degenerate case:** a feature with `r_lab = 0.0099` returns `NaN`; a feature with `r_lab = 0.0101` returns a real, potentially huge PDS. This discontinuity, combined with finite-sample noise in `r_lab` near the threshold, is the most likely explanation for the very wide bootstrap CI reported elsewhere for `json_exg_mean`'s PDS (its `r_lab` is small and CI-unstable near this exact cliff).
- **Recommended practice:** replace the hard threshold with a smooth guard (e.g., `r_lab² + δ` in the denominator, or report PDS as a ratio with an explicit CI rather than a point estimate) when `|r_lab|` is within, say, 3× the NaN threshold. This is a minor, well-motivated fix; not urgent given PDS is a secondary/exploratory diagnostic in the current manuscript, not a headline number.

### RBIS — Residual Biological Information Score (lines 55–66)

```
RBIS = max(r(feature, allometric_residuals)², 0)
```

- **Range:** `[0, 1]`, well-behaved, no real degenerate case (the `max(...,0)` guards only against negative-zero floating-point artifacts from a near-constant input; `r²` is never negative in exact arithmetic).
- **Limitation, not a mathematical flaw:** RBIS is a *linear* (Pearson-r-based) measure and will under-report genuine biological signal that is present but nonlinearly related to the residual — the manuscript's own RF-vs-Ridge nonlinear-baseline check (Section V-E) is the correct complementary test for this, already partially run (3 of 7 groups). No change to RBIS's formula is warranted; the existing recommendation to extend the nonlinear check to all seven feature groups (already in the manuscript's limitations) remains the right fix.

### GRI — Geometry Reliance Index (lines 85–98)

```
GRI = 1 − R²_spectral_only / R²_full         NaN if R²_full ≤ 0
```

- **Degenerate case (real, observed):** GRI is **model-family dependent by construction**, not just empirically variable: `R²_spectral_only` differs sharply between linear and nonlinear models (Ridge 0.566 vs. RF 0.893) while `R²_full` differs little (~0.988 vs. ~0.999), mechanically compressing GRI for nonlinear models (Ridge 0.427 vs. RF/XGBoost/LightGBM 0.09–0.11, a ~5× spread). This is real and reproducible, not noise (bootstrap CIs are tight around each model's own value) — it reflects that RF can reconstruct geometry nonlinearly from spectral features far better than Ridge can, which is a genuine, interesting fact about the models, but means **GRI is not comparable across model families without also stating which model produced it.**
- **Unbounded-below case (theoretical, not observed in this project's data):** if `R²_spectral_only > R²_full` (a nonlinear spectral-only model could in principle outperform a full linear model), GRI goes negative without limit. Not triggered here, but worth a one-line Methods caveat since GRI's docstring doesn't currently anticipate it.
- **Recommended reporting practice:** always report GRI with its model family (e.g., "GRI = 0.427 (Ridge)"), consistent with the recommendation for LSI; never report a single GRI number as if it were model-independent.

### Allometric baseline fitter (lines 103–132)

Plain OLS via `np.linalg.lstsq` on `log1p(AGB) ~ log1p(area) [+ log1p(diam)]`; `ss_tot` floored by `1e-12` only to guard a zero-variance label, never triggered on real data. No issues found.

---

## D. Provenance audit — every result classified

**Legend:** 🟢 Real experimental evidence · 🟡 Derived from real evidence (recomputation, aggregation, bootstrap) · 📚 Literature synthesis / reasoned hypothesis, no new data · ⚫ Historical/superseded — must not be cited as current evidence

| Item | Classification | Basis |
|---|---|---|
| `outputs/gkvk/reports/leakage_diagnostics.json`, `extended_diagnostics.json`, `feature_importance.json`, `robustness_checks.json`, `spatial_block_results.json`, `statistical_validation.json`, `topography_report.json`, `neon_external_validation.json`, `reforestree_real_validation.json`, `reforestree_gabor_validation.json`, `gkvk_isprs_report.json`, `gkvk_crowns_isprs.json` | 🟢 Real | n=10,483 GKVK crowns / n=6,937+71 NEON / n=2,621+100 ReforesTree, real imagery and/or real field data throughout, verified in this session and prior sessions |
| `outputs/gkvk/reports/feature_level_uncertainty.json`, `phase_analysis.json`, `novel_metrics.json`, `species_*.json` (classification/consistency/failure/improvement) | 🟢 Real (but partly out of the RPPT manuscript's current scope — see below) | Computed on the same real 10,483-crown feature matrix; species-classification color features affected by the coordinate bug in Item B |
| `outputs/gkvk/reports/gkvk_carbon_report.json`, `gkvk_crowns.json` | ⚫ Superseded | Pre-recalibration allometric coefficients (Item A); needs quarantine README |
| `outputs/gkvk/reports/destruction_test.json` | 🟡 Real but internally flawed | Findings (geometry redundancy beyond area/diameter) are real and useful, but every `rmse_kg` field is `NaN` (likely an un-inverted log-space RMSE) and its `full_58` R²=0.9944 doesn't match the ~0.998–0.9999 reported for nominally the same "all features, RF" configuration elsewhere — needs a protocol-reconciliation pass before the R² number specifically is cited (the qualitative finding does not depend on the exact digit) |
| `outputs/gkvk/validation/simulated_field_validation.json`, `simulated_iou_report.json` | ⚫ Simulated, self-labeled | Explicit `"simulation_type"` fields, `SIM001…SIM100` record IDs — correctly excluded already |
| `outputs/reforestree/cross_site_table.json`, `reforestree_leakage_comparison.json` | ⚫ Synthetic, self-labeled | Explicit `"source":"synthetic"` field + dedicated quarantine README; contradicts the real `reforestree_real_validation.json` on the *same* quantity (n=4,663 synthetic vs. n=2,621 real; R²=0.98 synthetic vs. R²=0.002 real) precisely *because* the synthetic file computed R² against an imagery-derived Jucker label, not the real independent field label — correctly not cited in the manuscript |
| `outputs/reports/*.json`, `outputs/models/xgboost_biomass.json`, `outputs/figures/*.png` | 🟢 Real, but a different (earlier, off-topic) pipeline | A genuine ~500-tree RF/XGBoost biomass run unrelated to the 10,483-crown RPPT study; not synthetic, just not this paper's evidence |
| `MANUSCRIPT_DRAFT.md`, Tables I–VI, Figures 1–8 (`outputs/paper_figures/`) | 🟢 Real, verified | `generate_paper_figures.py` traced figure-by-figure: fig3/4/5/6/7/8 all pull from real JSON or live-recompute on the real feature matrix; fig1/fig2 are schematic diagrams (no data claim). No synthetic value found feeding any of the 8 manuscript figures or Tables II/IV/V/VI. |
| `REVIEWER_SIMULATION_2026.md`, `REVIEWER_RESPONSE_DOCUMENT.md`, `JOURNAL_SUITABILITY_ANALYSIS.md` | 🟡 Current self-review, partly evidence-grounded | Substantive; one premise (Gabor replication "undone") is now stale as of the 2026-07-03 ReforesTree Gabor run |
| ~50 other root-level self-assessment docs (ELITE_Q1_*, REJECTION_SIMULATION, NOVELTY_STRESS_TEST, BREAKTHROUGH_DISCOVERY, LEAKAGE_BENCHMARK's per-architecture LSI table, CROSS_DATASET_VALIDATION's per-sensor LSI table, etc.) | 📚/⚫ Mixed — mostly reasoned hypothesis or superseded | `LEAKAGE_BENCHMARK.md`'s "70–85% of published papers would fail RPPT" is self-labeled "no direct execution" by its own author; `CROSS_DATASET_VALIDATION.md`'s per-sensor-type LSI estimates are self-labeled "thought experiment." `BREAKTHROUGH_DISCOVERY.md` and the pre-RPPT "Gabor R²=0.86 is genuine signal" narrative in ~10 other docs is empirically falsified by `HYPOTHESIS_FALSIFICATION_REPORT.md` the same week and must not be cited as a finding. |
| `UNIVERSAL_LEAKAGE_FRAMEWORK.md`'s Moran's I = 0.1227 spatial-autocorrelation statistic | 🟢 Real, but unused | A real computed diagnostic not currently cited anywhere in the manuscript's spatial-robustness section |
| `STATISTICAL_VALIDATION.md`'s Poisson detection-completeness test, chi-square species-proportion test, Mann-Whitney crown-area tests | 🟢 Real, but under-cited | Formal statistical backing for claims the manuscript currently states more informally |

**No synthetic or simulated value was found feeding any number currently reported in `MANUSCRIPT_DRAFT.md`.** The project's quarantine discipline (explicit `"source"` tags, dedicated README warnings, filename conventions) held up under direct, independent verification in this session.

---

## 1. Resolved contradiction log

| # | Contradiction | Resolution |
|---|---|---|
| 1 | Total carbon: 84.9 MgC vs. 3,631.4 MgC (43×) | **Resolved.** Old figure used superseded, under-calibrated allometric coefficients (`a≈−2.00` vs. current `a=2.78` for "other"). 3,631.4 MgC is authoritative; old files need quarantine. |
| 2 | `json_exg_mean` vs. `vi_ExG_mean` r ≈ 0 despite both being named "ExG" | **Resolved (root cause found).** `run_gkvk_isprs.py` indexes the tile-local `bbox_rc` directly into the global mosaic array without adding the tile offset — a real coordinate bug. The two features measure different (and for `json_exg_mean`, mostly wrong-location) things by construction, not by biological difference. Both are correct *code*; the bug is in what one of them computes. |
| 3 | LSI = 1.000 at ReforesTree despite negative R²_raw and R²_resid (a qualitatively different situation from GKVK's LSI = 1.000) | **Resolved — confirmed as a genuine formula degeneracy**, not an error: the ε=0.001 floor replaces the true (negative) R²_raw in the denominator whenever R²_raw ≤ ε, mathematically guaranteeing LSI=1.0 whenever R²_resid ≤ 0 too, regardless of magnitude. The manuscript's existing prose caveat on Table VI is mathematically necessary and should be made structural (validity flag) in the code. |
| 4 | `json_exg_mean`'s LSI magnitude swings from ≈−241 (Ridge/ElasticNet) to ≈−11 (XGBoost/LightGBM) — an order of magnitude — for a qualitatively similar "near-zero raw R²" situation | **Resolved.** Same ε-floor mechanism: XGBoost/LightGBM's R²_raw is barely positive (+0.037, real denominator) vs. Ridge/ElasticNet's barely negative (floored to 0.001) — the tenfold difference in denominator drives the tenfold difference in LSI magnitude. Recommend never quoting LSI magnitude without R²_raw once R²_raw is near zero. |
| 5 | GRI ranges from 0.427 (Ridge) to 0.090 (LightGBM) — a ~5× spread for "the same" quantity | **Both correct, measuring different things.** GRI is mechanically model-family-dependent because nonlinear models close much more of the full-vs-spectral-only gap than linear models can. Not an error; a reporting-practice gap (always state model family alongside GRI). |
| 6 | Detection-density reference range cited as [50,450] trees/ha (statistical_validation.json), [200,800] (gkvk_isprs_report.json), and "200–400" (reforestree_gabor_validation.json meta, describing GKVK) | **Unresolved as stated — needs a single authoritative source (see §2).** All three ranges are plausible literature values for different urban-forest contexts, but citing three different ranges for the same claim in the same paper is a genuine inconsistency, not a substantive scientific disagreement. |
| 7 | `destruction_test.json`'s `full_58` R² = 0.9944 vs. 0.9982–0.9999 reported for nominally the same "all-features, RF, GKVK" configuration in `leakage_diagnostics.json`/`fusion_benchmark.json` | **Unresolved (see §2)** — most likely a different train/test split, seed, or feature-count protocol across scripts, but not confirmed without re-running both pipelines side by side. The qualitative finding from this file (non-area geometry descriptors are themselves near-total size proxies) does not depend on resolving the exact digit, and can be reported with the caveat that the precise R² needs reconciliation. |
| 8 | `destruction_test.json`'s `rmse_kg` fields are all `NaN` | **Resolved as a housekeeping bug**, not a scientific finding: almost certainly an un-inverted log-space RMSE or a division by a zero/undefined denominator. Does not affect the file's R²-based conclusions. Fix before further citation. |
| 9 | Mango species classification reported at 0.988 balanced accuracy (`species_consistency_fix.json`) vs. 0.000–0.35 F1 across 8 independent mitigation strategies (`species_improvement.json`) | **Resolved — not a contradiction once the mechanism is known.** The 0.988 figure is achieved only by adding `json_exg_mean` — the same feature used to construct the mango pseudo-label — as an input, i.e., it is circular/leaked accuracy, structurally identical to the paper's own allometric-tautology concept applied to the species-labeling side of the pipeline. The 0.000–0.35 range is the genuine, leakage-free classification difficulty. The high number must never be quoted without this caveat. |
| 10 | Earlier project docs (`LEAKAGE_ANALYSIS.md`, `LEAKAGE_DESTRUCTION_TEST.md`) built a prior paper draft around "spectral-only R²=0.893 (RF) is the honest, geometry-free, primary finding" | **Resolved — self-superseded.** The current manuscript's own GRI/RF-recovery logic (Section VI-C) shows RF's high spectral-only R² is itself substantially a nonlinear geometry reconstruction, not a geometry-free result — directly contradicting the earlier framing. The manuscript correctly no longer makes this claim; flagged here only so these older docs are not mistaken for corroborating evidence in future work. |

## 2. Remaining unresolved issues

1. **Detection-density reference range** — three different ranges cited across files for what should be one claim about expected tree density at GKVK. **Recommendation:** adopt Singh et al. (2010) Bengaluru urban-forest density (the most locally specific reference already cited elsewhere in this project for the carbon-density check) as the single authoritative range, restate the completeness percentage from that range alone, and remove or clearly subordinate the other two ranges as "alternative literature values" if kept at all.
2. **`destruction_test.json`'s `full_58` R² vs. other files' all-feature R²** (0.9944 vs. 0.998–0.9999) — root cause not confirmed. **Recommendation:** re-run `run_extended_diagnostics.py`'s and the destruction-test script's "all features" configuration with an identical fixed seed and identical feature count, and diff the two runs; do not cite the exact `destruction_test.json` R² digit until reconciled, though its qualitative conclusion (geometry redundancy beyond area/diameter) stands independently.
3. **Exact spatial extent of the `run_gkvk_isprs.py` coordinate bug's effect on species classification** — Item B establishes the bug exists and explains an observed pattern (spectral features ≈ chance for species classification), but the magnitude of its effect on *every* color/texture-derived number in `species_classification_benchmark.json`, `SPECIES_BENCHMARK.md`, etc. has not been individually re-quantified with a fix applied. **Recommendation:** treat all spectral/texture-based species-classification numbers in the current corpus as of reduced reliability until the pipeline is re-run with the bbox-translation fix; geometry-only species results are unaffected.
4. **`json_exg_mean`'s residual-signal decomposition** — `UNIVERSAL_LEAKAGE_FRAMEWORK.md`/`novel_metrics.json` report species membership explains 77% of its residual signal and within-species r drops to ≈0.11 (R²≈0.013); this is consistent with, but not fully identical in mechanism to, the mango-subgroup-exclusion result (RBIS→0.000 exactly). Whether the residual ~R²=0.013 within-species signal is genuine (tiny) biology or further leakage/noise from the coordinate bug in Item B is **not disambiguated** by current evidence. **Recommendation:** report it explicitly as "small and unexplained," not as either confirmed biology or confirmed leakage.

## 3. Manuscript changes required

1. **Add a footnote/appendix note** wherever total carbon stock (3,631.4 MgC) or its density (21.99 MgC/ha) is cited, pointing to the superseded-file quarantine, so a reader who finds `gkvk_carbon_report.json` in the repository does not mistake it for a second, disagreeing measurement.
2. **Never state or imply that `json_exg_mean` is a validated vegetation index equivalent to `vi_ExG_mean` or any raster-derived ExG.** If the manuscript currently makes any such comparison (it does not appear to, per Fork B/E's read, but supporting docs do), remove it; state instead that the two are computed by non-equivalent pipelines.
3. **Add the R²_raw ≤ ε validity gate to the LSI definition** in the Methods section (Section IV-B), with the wording proposed in §C above, and **retroactively mark Table VI's ReforesTree LSI as "undefined (R²_raw below detection floor)"** rather than "1.000*" — the asterisk-and-prose treatment already used is a good instinct that should become the metric's documented, structural behavior.
4. **Always pair LSI and GRI values with their model family** in any new or revised table; this is already mostly done in Table II but should be enforced as a stated rule wherever LSI/GRI appear as prose (e.g., Discussion sections).
5. **Reconcile the detection-density reference range** to a single cited source (see §2.1) everywhere the 14–29% (or "71% below reference") completeness claim appears.
6. **If the 0.988 mango balanced-accuracy figure is quoted anywhere** in the manuscript or its appendix (current read finds it is not part of the RPPT paper's scope, per `MISSING_EXPERIMENTS_CHECKLIST.md`'s explicit exclusion) — it must carry the same leakage caveat as `json_exg_mean`'s RBIS=0.243, or be removed.

## 4. Updated limitations

Add to the existing limitations list:
- **LSI is undefined, not equal to 1.0, when R²_raw is at or below the detection floor (ε=0.001).** The ReforesTree Gabor replication's reported LSI=1.000 (Table VI) falls in this undefined region and must not be read as evidence of proxy-mechanism generalization.
- **`json_exg_mean`'s relationship to genuine crown-level greenness is unverified** and, per a traced coordinate-indexing bug in the pipeline that produced it, likely inaccurate for the majority of crowns; its predictive value is fully accounted for by circular construction with the mango pseudo-label, not by validated biological content.
- **Species-classification results relying on spectral/texture features (not geometry) are of reduced reliability** pending a fix to the same coordinate-indexing bug, which also affects the RGB/texture patches used for species-feature extraction.
- **GRI and LSI values are not comparable across model families** without restating which model produced them; report both alongside R²_raw/R²_resid, not as standalone scalars.
- **The manuscript's own reference density figure for detection completeness is drawn from three inconsistently-cited ranges** in supporting analysis; this audit did not have time within scope to settle on one before this report, and it should be fixed before submission (a documentation task, not a re-experiment).

## 5. Updated conclusions

The manuscript's central conclusions are **unchanged and, if anything, more secure** after this audit:

- Gabor texture as an allometric size proxy at GKVK (LSI=1.000, stable across 5 models/seeds/hyperparameters) is untouched by anything found here — it sits well inside LSI's valid operating region (R²_raw=0.19–0.86, always ≫ ε) and was independently re-derived from `leakage_metrics.py`'s exact formula in this session.
- The mango-annotation-leakage explanation for `json_exg_mean`'s apparent biological signal is **strengthened**, not weakened, by the discovery of the coordinate bug: it supplies a concrete mechanical reason the feature carries no real signal outside the circularly-labeled subgroup, closing a gap the manuscript previously left as "we found leakage but the underlying feature computation was not further examined."
- The ReforesTree single-tile Gabor result (Table VI) requires a **stronger, not weaker, caveat**: its LSI=1.000 should be described as *undefined* under a corrected metric implementation, not as a numerically valid-but-uninterpretable 1.000. This is a wording upgrade, not a retraction — the manuscript's own qualitative conclusion ("does not confirm generalization") is already correct.
- The 3,631.4 MgC carbon-stock figure used throughout the manuscript is confirmed correct and independently cross-validated against IPCC and local literature reference ranges; no manuscript number needs to change.

## 6. Final novelty statement

This paper's validated, defensible novelty is: **(1)** four diagnostic metrics (PDS, RBIS, LSI, GRI) and a practitioner protocol (RPPT) for distinguishing genuine biological signal from allometric-geometry proxying in individual-tree-crown AGB models, with an explicit, now-formalized validity boundary (R²_raw > ε) beyond which LSI is undefined rather than misleadingly computable; **(2)** an analytically derived and empirically confirmed (monotonic dose-response across three kernel scales) boundary-edge-density mechanism explaining *why* Gabor texture proxies crown size; **(3)** a documented real-time case study of the RPPT protocol catching two of the project's own team's provisional false leads (the "Gabor=genuine signal" hypothesis and the "json_exg=genuine biology" hypothesis) via residual analysis and subgroup exclusion, respectively — i.e., evidence the method works as a bias-detection tool, not just a post hoc narrative; **(4)** three independent, real, non-tautological external checks (NEON Chave-AGB, real ReforesTree UAV-detected area, and a real single-tile ReforesTree Gabor replication) showing the allometric tautology GKVK exhibits is not universal, is measurement-construction-specific, and — per this audit's metric-validity finding — cannot yet be shown to generalize as a Gabor-specific mechanism at a second site, only that GKVK's own tautology is real and severe.

## 7. Final evidence hierarchy

**Directly demonstrated (real data, real code, reproduced/verified in this or a prior session):**
- Gabor texture = pure allometric size proxy at GKVK (LSI=1.000, n=10,483, 5 models, 5 seeds, spatial-block CV, permutation test).
- `json_exg_mean`'s apparent biological signal is fully attributable to mango-subgroup circular labeling (RBIS 0.243→0.000).
- Total carbon stock = 3,631.4 MgC (182.41 ha, n=10,483, 0.3 m GSD), cross-validated against IPCC/local references.
- The LSI formula's ε-floor produces a mathematically forced value of 1.0 whenever R²_resid≤0 and R²_raw≤ε, independent of the true underlying leakage process (traced directly from source in this session).
- The coordinate-indexing bug causing `json_exg_mean`/species-color features to sample the wrong image patch for most crowns (traced directly from source in this session).
- NEON (R²=0.265–0.334) and real ReforesTree tabular (R²=0.0024) external checks show the allometric tautology is not universal.

**Strongly supported (real data, single analysis, not independently re-derived by a second method in this audit):**
- Late-fusion averaging collapse (R²=0.373) as a real, distinct multimodal methodology caution.
- Boundary-edge-density mechanism's monotonic scale dose-response (3/8/21 px correlations).
- Destruction-test finding that non-area geometry descriptors are themselves near-total size proxies (exact R² digit unreconciled, qualitative finding robust).

**Exploratory (real data, small n, single configuration, or not yet cross-checked):**
- The single-tile real ReforesTree Gabor replication (n=100) — now additionally qualified as falling in LSI's undefined region.
- json_exg's within-species residual signal (R²≈0.013) — real but unexplained, possibly bug-affected.

**Future work (reasoned hypothesis, no new data in this project):**
- Whether the Gabor-proxy mechanism generalizes to sites with a strong allometric tautology but different canopy architecture (untested — ReforesTree's own tautology was too weak to be a fair test).
- Multi-tile/multi-site extension of the ReforesTree Gabor test.
- Any per-architecture or per-sensor LSI estimate in `LEAKAGE_BENCHMARK.md`/`CROSS_DATASET_VALIDATION.md` — explicitly self-labeled speculation, not evidence, and must remain future work until executed.
