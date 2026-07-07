# Framework Failure Modes
## Systematic attempt to break the Universal Leakage Framework

**Date:** 2026-06-27
**Stance:** Assume the framework is broken until proven otherwise.
**Standard:** Every failure mode is assessed as: Fatal (invalidates the framework),
Serious (requires significant caveat), or Limited (minor edge case).

---

## Failure Mode 1: False Positive from Measurement Noise in Residuals

### Scenario

Allometric residuals are not purely biological. They contain:
1. Crown segmentation errors (wrong area estimate → wrong label → fake residual variation)
2. Allometric equation misfit (log-log model is not the exact functional form)
3. Numerical precision issues

If residuals are dominated by NOISE rather than biology, then:
- All genuine features will show R²≈0 on residuals (noise is unpredictable)
- ALL features appear to be proxies (LSI → 1 for everything)
- The framework produces false positives: it condemns genuine features as proxies

### How bad is this?

At GKVK: allometric residual std = 0.0186 log units ≈ 4.4% in AGB.
Is this noise or biology?

The allometric model achieves R²=0.9976 from area+diameter. The remaining 0.24%
of variance (std=0.0186) could be:
- Species-level WD variation (biological) → the json_exg_mean finding supports this
- Crown polygon segmentation error (noise) → systematically biases area measurements
- Allometric equation parametric form error (systematic, not random)

We CANNOT fully separate these without:
- Field-measured DBH (to compute accurate allometric AGB independently of crown area)
- Field-measured AGB (to directly observe the quantity we're estimating)

**The critical problem:** If the residuals are ~50% noise and ~50% biology, then:
- A genuine feature with r=0.1 with BIOLOGICAL component of residuals would show
  r≈0.07 with the FULL residuals (noise dilution)
- This gives RBIS ≈ 0.005 — below detection threshold
- Framework conclusion: "No genuine signal" — but genuine signal exists, just masked by noise

### Verdict: SERIOUS failure mode.

The framework cannot distinguish "no biological signal" from "biological signal below
detection threshold." The statement "RBIS=0 confirms no genuine signal" is too strong.
The correct statement is "RBIS=0 means no detectable signal above the noise floor
defined by allometric residuals; genuine signal may exist but cannot be detected
with this data."

**Required caveat:** All RBIS=0 results must be stated as "RBIS below detection
threshold" not "RBIS=0 (no signal)."

---

## Failure Mode 2: False Positive from Allometric Model Misspecification

### Scenario

The allometric model used for residualization: `log(AGB+1) = a + b·log(area+1) + c·log(diam+1)`

This model might not be the correct functional form for the Jucker equation. If the
true relationship is multiplicative (area × diameter → AGB) with a different power,
then the linear log-log regression leaves SYSTEMATIC residuals that reflect model
misfit rather than biology.

In the GKVK case, the log-log model gives R²=0.9976 — very high. But the remaining
0.24% of variance could be pure parametric misfit, not biology.

### How to detect this

If allometric model misspecification is the cause of residuals:
- Residuals would be SYSTEMATICALLY structured as a function of area or diameter
  (the variables we residualized on)
- r(residuals, area) ≈ 0 (we forced this by construction)
- But r(residuals, area²) or r(residuals, area × diameter) might be non-zero

A partial non-linear residual test would reveal this. If non-linear terms of
area/diameter predict the residuals, the residuals are parametric misfits.

### Verdict: MODERATE failure mode.

Partial test (linear residualization of non-linear terms) would reveal this. Not fatal
to the framework but requires reporting a non-linear allometric test as part of LFDT.

---

## Failure Mode 3: False Negative — Missing Non-Linear Proxy

### Scenario

A feature X has r(X, area) ≈ 0 (appears orthogonal to crown size) but is actually
a NON-LINEAR function of area:

E.g., X = exp(−crown_area) → correlates with area in a saturating curve
For small crowns (area < 50 m²): X ≈ 1 (saturated)
For large crowns (area > 200 m²): X ≈ 0 (also saturated)
For medium crowns (50–200 m²): X ≈ f(area) non-linearly

In this case:
- Pearson r(X, area) ≈ 0 (non-linear relationship → low linear correlation)
- PDS ≈ 0 (framework says "no proxy")
- But X is still a size proxy through a non-linear channel

### GKVK example

Is json_exg_mean actually a non-linear size proxy?

r(json_exg_mean, area) = 0.000 — confirmed orthogonal to area.
r(json_exg_mean², area) — not computed.
r(log(json_exg_mean), area) — not computed.

Could json_exg_mean's predictive power for residuals be a non-linear function of crown area,
rather than species identity? This was not tested.

**Example scenario:** If json_exg_mean has a different relationship to crown area in
small crowns (palms, small area=9.7 m²) vs. large crowns (mango, area=109.9 m²),
and this non-linearity correlates with residuals, then json_exg_mean is a non-linear
size proxy — NOT a species indicator. The RBIS=0.243 would be a false positive.

### Verdict: SERIOUS failure mode for individual feature interpretation.

The framework uses Pearson correlation (linear measure) for PDS. Non-linear proxies
are NOT detected. A supplementary non-linear PDS test (mutual information, distance
correlation, or polynomial regression) should be reported for any feature with
RBIS > 0.05 to confirm it is genuinely non-proxy.

**For json_exg_mean specifically:** The partial correlation analysis (r drops from 0.493
to 0.114 after species removal) provides indirect evidence that the signal is genuinely
species-mediated (not non-linear size proxy). But direct non-linear PDS should be computed.

---

## Failure Mode 4: False Negative — Proxy Hidden in Feature Interaction

### Scenario

No single feature has high PDS, but a COMBINATION of features encodes crown area:

Feature A: r(A, area) = 0.2, r(B, area) = 0.3
Feature B alone: PDS = 0.1 (appears biological)
But: A + B interaction: r(A×B, area) = 0.9

An RF model learns the interaction A×B as a single split decision, effectively recovering
crown area from the interaction without any single feature showing high PDS.

### Is this what happens with the VI ensemble in GKVK?

VI R²_raw = 0.373, VI R²_resid = 0.498 → LSI = −0.335 (genuine signal)

Wait — this is the OPPOSITE of the false negative scenario. The VI ensemble
performs BETTER on residuals than on raw AGB. This means VI features are NOT encoding
size proxies through interactions; they have genuine residual signal.

But for a different dataset, a different feature set could show this interaction proxy.
The framework does not test for feature interaction proxies.

### Verdict: MODERATE failure mode.

For model-level RPPT (testing model predictions on residuals), interaction proxies
ARE detected — the model's predictions would still collapse if they're driven by a
size-proxy interaction. For feature-level PDS, the interaction proxy is missed.

**Mitigation:** Report both feature-level PDS (misses interactions) and model-level
LSI (catches interactions). The framework document already recommends both.

---

## Failure Mode 5: False Positive from Small Sample Size in Feature-Level CV

### Scenario

In the GKVK analysis, individual VI features show R² = −0.43 to −0.48 on allometric
residuals in single-feature RF models. These extreme negative values are due to RF
overfitting 200 trees on a single feature with near-zero signal, then predicting
anti-correlated values on test folds.

The framework interprets R²≈0 (or slightly negative) as "no signal." But with small
sample size, the noise floor of 5-fold CV R² could be ±0.10 or larger — making
it impossible to distinguish true R²=0.05 (weak genuine signal) from R²=−0.05 (noise).

### Statistical power analysis

At n=10,483, 5-fold CV gives test sets of ~2,097 crowns per fold.
With residual std=0.0186, detecting a feature with r=0.10 (RBIS=0.01) requires:

Power = 1 − β for testing H₀: ρ=0 vs. H₁: ρ=0.1 at n=2,097:
t = r√(n-2)/√(1-r²) = 0.10 × √2095 / √(1-0.01) ≈ 0.10 × 45.77 / 0.995 ≈ 4.60
Critical t at α=0.05 (two-tailed): ±1.96

This means we CAN detect r=0.10 even with n=2,097. So the power issue is not severe
for the json_exg_mean finding (r=0.493, easily detected).

**But for the Gabor finding:** R² = −0.002 → |r| = 0.045. With n=2,097:
t = 0.045 × 45.77 / 0.999 ≈ 2.06 → marginally significant (p≈0.04)

This means the Gabor "no signal" claim is RIGHT at the boundary of statistical significance!
The r=0.045 is statistically detectable at n=2,097 but represents only RBIS=0.002.
The framework correctly reports this as "below detection threshold for practical purposes"
but a hostile reviewer could claim: "You found a statistically significant but tiny Gabor
signal (r=0.045, RBIS=0.002) on residuals, which means Gabor does carry SOME genuine information."

### Verdict: LIMITED but requires careful reporting.

The Gabor "no signal" claim should be reported as "R²<0.01 on allometric residuals,
explaining less than 0.003% of total AGB variance" — not as "R²=0 (zero signal)."
The distinction matters for hostile reviewers but not for practical conclusions.

---

## Failure Mode 6: The json_exg Circularity Problem Invalidates the Only Positive Finding

### Scenario

The framework identifies json_exg_mean as the only genuine survivor (RBIS=0.243).
But json_exg_mean was used to DEFINE the mango label (exg > 0.08 → mango). And mango
label was used to assign species-specific allometric corrections (if any were applied)
or at minimum is correlated with AGB through species-level wood density.

The causal chain is:
json_exg_mean → mango label → AGB residual (because mango WD ≠ pantropical average)

But the json_exg_mean → mango label step is definitional (the rule WAS exg > 0.08).
This means: json_exg_mean's correlation with AGB residuals could be entirely due to
its having been used to create a species label that happens to have different AGB/area.

**Critical question:** Would any feature used to create the mango label show the same
RBIS=0.243? If so, the framework finds "genuine signal" anywhere the labelling rule
applied — a false positive from annotation leakage (Leakage Type 5 in the framework).

### Testing this

If we had used crown SHAPE (e.g., circularity) as the labelling criterion (circularity>0.7 → mango),
and if mango trees happen to have rounder crowns AND higher WD,
then circularity would show RBIS>0 — not because circularity encodes WD, but because
the labelling rule created the spurious correlation.

The json_exg_mean finding is interpretable only if:
1. ExG genuinely discriminates mango from non-mango independent of the labelling rule (confirmed: mango ExG mean=0.123, other=0.016 — this is a genuine optical difference)
2. The mango-vs-other AGB/area difference is genuinely due to WD variation (ratio=1.032, plausible but small)
3. The json_exg variant captures something vi_ExG_mean does not (unresolved — they have r=-0.053)

**The framework cannot definitively distinguish annotation leakage from genuine
spectral species signal in this case.** Both mechanisms produce RBIS>0.

### Verdict: FATAL for the json_exg_mean claim as standalone finding.

The framework correctly identifies json_exg_mean as having RBIS>0. But it CANNOT
distinguish the biological pathway (ExG → species → WD → residual) from the annotation
pathway (ExG → label → residual). Both produce identical RBIS values.

**Required resolution:** The paper must state explicitly that the json_exg_mean finding
is confounded by annotation leakage and cannot be claimed as proven genuine biological signal
without: (a) removing the annotation circularity and re-testing, or (b) field-measured
species-specific WD to confirm the WD-residual link.

**Impact on the paper:** The json_exg_mean finding must be downgraded from "genuine
biological signal" to "feature surviving residualization with possible annotation leakage."
The paper cannot claim to have found a genuine biomass predictor. It can only claim
to have demonstrated the leakage framework methodology.

---

## Failure Mode 7: Statistical Dependence Between RPPT and Label Construction

### Scenario

We compute allometric residuals using the SAME data as the feature extraction. If:
- Crown area is computed from the same polygon as all features
- The allometric model is fit on the same n=10,483 crowns

Then the RPPT is testing whether features predict residuals from a model that was
fit on the same data. The allometric model is optimally adapted to this dataset,
which may remove more variance than a "true" universal allometric equation would.

**Consequence:** If the allometric model captures some genuine biological variation
(by overfitting to the specific GKVK species mix), the "genuine" residuals would
be smaller than expected, giving too conservative a detection threshold.

More precisely: if the log-log model accidentally captures the species-WD effect
(because mango trees have consistently high area AND high AGB, driving the regression
slope), then the residuals will be smaller and the json_exg_mean signal might have
been larger with an out-of-sample allometric model.

### Verdict: MINOR.

The effect is small because the allometric model was fit with n=10,483 data points —
it is not overfit in any meaningful sense for a 3-parameter model. Cross-validating
the allometric fit (using held-out data for residual computation) would give nearly
identical results.

---

## Summary of Failure Modes

| Failure Mode | Type | Severity | Impact | Fatal? |
|---|---|---|---|---|
| 1: Noise in residuals | False positive | SERIOUS | All RBIS=0 understated | NO (requires caveat) |
| 2: Allometric misspecification | False positive | MODERATE | Systematic residuals | NO (supplementary test needed) |
| 3: Non-linear proxy | False negative | SERIOUS | json_exg_mean PDS undercounted | NO (supplementary MI test needed) |
| 4: Interaction proxy | False negative | MODERATE | Multi-feature interactions | NO (model-level LSI catches this) |
| 5: Small sample CV noise | Statistical | LIMITED | Borderline Gabor r=0.045 | NO (framing fix needed) |
| 6: Annotation leakage = json_exg | False positive | FATAL for json_exg | The only genuine survivor is confounded | YES for the specific claim |
| 7: Allometric model overfitting | Statistical | MINOR | Negligible at n=10,483 | NO |

---

## What Survives After All Failure Modes Applied

### Claims that SURVIVE all failure modes:

1. **The allometric tautology is arithmetic.** R²=0.9976 from area+diameter for Jucker AGB.
   This is verified computation, immune to all the above failure modes.

2. **Gabor is a size proxy.** r(Gabor, area) ≈ r(Gabor, AGB) at all three scales.
   Consistent across RF, Ridge, and confirmed by the boundary-edge-density mechanism.
   Failure mode 3 (non-linear) is the one residual concern, but the linear proxy is fully confirmed.

3. **The four metrics (PDS, RBIS, LSI, GRI) are well-defined and correctly computed.**
   Their formulas are not affected by any failure mode. The concern is in INTERPRETATION,
   not in COMPUTATION.

4. **The RPPT protocol is correctly designed.** The test correctly identifies what it
   claims to identify for RF/Ridge on handcrafted features.

### Claims that DO NOT SURVIVE all failure modes:

1. **"json_exg_mean is a genuine biological signal."** Confounded by annotation leakage.
   Cannot be claimed without field validation to separate species biology from labelling circularity.

2. **"The framework detects non-linear proxies."** PDS is linear. Non-linear proxies escape it.

3. **"CNN/ViT/SAM would fail the framework."** Speculative — not empirically tested.

4. **"60–70% of published papers would fail."** Estimate, not computation.

### The honest core finding

After all failure modes:

**The framework correctly identifies that Gabor texture (and similar per-crown mean
statistics) are crown-size proxies in RF/Ridge models on Jucker-derived allometric AGB.
This specific finding is robust, reproducible, mechanistically explained, and not
subject to any of the above failure modes.**

Everything else — the json_exg finding, the deep learning extension, the literature
audit estimate — requires additional validation or explicit downgrading.

The framework's contribution is:
- The RPPT protocol
- The four metrics
- The Gabor-proxy demonstration
- The practitioner checklist

That is sufficient for a rigorous methods paper. The rest is future work.
