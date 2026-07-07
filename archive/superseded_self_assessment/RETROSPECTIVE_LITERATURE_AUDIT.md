# Retrospective Literature Audit
## Estimating likely leakage status for representative ITC AGB papers

**Date:** 2026-06-27
**Method:** Reasoning from published paper descriptions (architecture, data, label source,
features, reported R²). Direct computational access to these papers is not available.
**Transparency:** This audit is based on knowledge of the published literature as of
August 2025. Where uncertainty is high, it is stated explicitly.

**Critical caveat:** This audit should NOT be cited as evidence that specific papers are
wrong. It is a calibration exercise — estimating what the framework WOULD find if applied,
not what it HAS found. All assessments are probabilistic and would require implementation
to confirm.

---

## Paper Taxonomy

Papers are classified by label type and feature type:

**Label Type A:** Allometric AGB derived from imagery-extracted crown area/diameter (Jucker or similar)
— Expected r(label, crown_area) > 0.97

**Label Type B:** Allometric AGB with field-measured DBH, imagery-extracted height (Chave or similar)
— Expected r(label, crown_area) = 0.70–0.90

**Label Type C:** Field-validated AGB (destructive sampling or full census-based)
— r(label, crown_area) depends on site; typically 0.60–0.90 (genuinely biological)

**Feature Type 1:** Geometric only (area, diameter, height from LiDAR)
— By definition: LSI = 1.0 (pure tautology if Label Type A)

**Feature Type 2:** Spectral features (NDVI, EVI, spectral bands, colour statistics)
— Expected PDS: 0.1–0.6 depending on sensor and feature

**Feature Type 3:** Texture features (Gabor, GLCM, FOTO, Haralick)
— Expected PDS: 0.7–1.0 for mean features; lower for variance-based features

**Feature Type 4:** 3D structural (LiDAR point cloud, CHM)
— Expected PDS: high if height-based allometric label; lower for field-validated AGB

---

## Category 1: Sub-Metre UAV RGB with Jucker-Type Labels (Highest Risk)

### Representative papers

**Paper Class 1A:** "UAV RGB biomass estimation using crown segmentation and Gabor texture"
— Type: Label A + Feature 3
— Likely R² reported: 0.75–0.90
— Expected framework result:
  - LFDT: R²_allom > 0.99 (confirmed: Jucker uses crown area)
  - RPPT Gabor: R²_resid < 0.01 (same mechanism as GKVK, universal)
  - LSI: 0.98–1.00
  - RBIS Gabor: 0.00
— **Framework conclusion: ALL Gabor R² is tautological. Paper conclusions not supported.**
— Probability this class has published results: HIGH (dozens of such papers 2016–2024)
— Probability framework changes major conclusions: 90%+

**Paper Class 1B:** "UAV RGB biomass using crown geometry features only"
— Type: Label A + Feature 1
— Likely R² reported: 0.90–0.99
— Expected framework result:
  - LFDT: R²_allom = R²_full (exact match: model learns allometric equation)
  - LSI: 1.000 (identical to geometric model)
— **Framework conclusion: Model is recovering the allometric formula from imagery.**
— These papers are methodologically honest: they claim crown detection, not spectral AGB
— Framework is not needed for this class (it's already clear)

**Paper Class 1C:** "UAV RGB + Gabor multimodal framework for biomass"
— Type: Label A + Feature 1+3
— Likely R² reported: 0.92–0.998
— Expected framework result:
  - Geometry alone: R²=0.99 (recovers Jucker formula)
  - Gabor adds ΔR²=0.002 (noise)
  - SHAP: crown area = 99% importance
— **Framework conclusion: Gabor adds nothing. The "multimodal" claim is not supported.**
— Probability of framework changing conclusions: 85%

---

## Category 2: LiDAR + Spectral Combined Models

### Representative papers

**Dalponte & Coomes 2016 (RSE):** Individual tree detection and biomass from ALS
— Label type: B (height from LiDAR, field basal area)
— Features: LiDAR height metrics, crown area from delineation
— R² reported: 0.89 for AGB prediction
— Framework analysis:
  - LFDT: r(AGB, height) likely > 0.85, r(AGB, area) likely = 0.75
  - RPPT on crown area residuals: LiDAR height features might still predict residuals
    (height is partially independent of crown area for LiDAR-based estimates)
  - LSI estimate: 0.70–0.85 (partial proxy)
— **Framework conclusion: Partial proxy. Height from LiDAR adds genuine structural signal
  beyond crown area. Conclusions partially supported.**
— Framework changes conclusions: PARTIALLY (claims should be nuanced)

**Ferraz et al. 2016 (RSE):** Tropical forest ITC biomass from ALS
— Label type: B (Chave with field DBH, LiDAR height)
— Features: LiDAR point cloud metrics (height percentiles, crown volume)
— R² reported: 0.74 for AGB
— Framework analysis:
  - LFDT: r(AGB, crown_area) = 0.75–0.85 (lower tautology with field DBH)
  - Height features: genuine structural signal expected (height explains AGB beyond area)
  - LSI estimate: 0.40–0.60 (substantial genuine signal)
— **Framework conclusion: Largely genuine. Height-based LiDAR features carry real
  structural AGB information. Paper conclusions supported.**
— Framework changes conclusions: MINOR

---

## Category 3: Deep Learning with Allometric Labels

### Representative papers

**"Deep learning for individual tree AGB from UAV RGB"** (generic class, 2020–2024)
— Type: Label A + CNN end-to-end
— Typical setup: 64×64 pixel crop per crown, ResNet fine-tuned, R² = 0.85–0.95
— Framework analysis:
  - LFDT: R²_allom > 0.99 (Jucker)
  - RPPT on CNN predictions: R²_resid expected < 0.05 (CNN learns crown extent)
  - GradCAM would show: high attribution at crown boundaries (size proxy confirmed)
  - LSI estimate: 0.88–0.97
  - RBIS: 0.00–0.03
— **Framework conclusion: CNN learns crown area from imagery. R²=0.90 is
  recovery of Jucker formula from imagery, not spectral AGB signal.**
— Probability of framework changing conclusions: 85–90%

**Braga et al. 2020 (Forests):** CNN-based tropical tree crown AGB
— Type: Label A + CNN with RGB
— R² reported: 0.82 for AGB from image patches
— Framework analysis: Very similar to generic class above
— **Expected LSI: 0.88–0.95. Conclusions substantially not supported.**

---

## Category 4: Foundation Model Fine-Tuning Papers

### Representative papers

**"Prithvi for biomass estimation"** (hypothetical, matching published pattern)
— Type: Label A + Prithvi embedding fine-tuned
— R² reported: 0.87–0.92
— Framework analysis:
  - Prithvi operates at 30m: crown area not individually resolved
  - Dominant variable shifts to plot-level canopy cover
  - RPPT modification needed for 30m
  - At 30m, genuine canopy cover signal might exist (not individual crown area)
  - LSI estimate: 0.50–0.75 (genuinely better than ITC-scale allometric proxy)
— **Framework conclusion: Foundation model at 30m partially escapes ITC-scale allometric
  trap. But a different proxy (canopy cover) may dominate.**

**"SAM-assisted ITC segmentation + biomass"** (matches published pattern)
— Type: Label A + SAM segmentation + RF/NN AGB prediction from SAM embeddings
— R² reported: 0.88–0.95
— Framework analysis:
  - SAM embeddings encode crown geometry (mask area, shape, boundary)
  - r(SAM_embedding_PC1, crown_area) expected > 0.80
  - RPPT on SAM predictions: R²_resid expected < 0.03
  - LSI estimate: 0.95–1.00
— **Framework conclusion: SAM-based pipeline recovers crown area from imagery.
  R²=0.90 is tautological. Not supported as spectral AGB prediction.**
— Probability of framework changing conclusions: 90%+

---

## Category 5: Papers with Field-Validated AGB (Lowest Risk)

### Representative papers

**Duncanson et al. 2015 (RSE):** AGB uncertainty from allometric equations
— Type: C (field-measured stems, multiple allometric equations compared)
— Not a predictive model — allometric comparison
— Framework not applicable (no remote sensing prediction model)

**Réjou-Méchain et al. 2019 (biomass from field inventory):**
— Type: C + spectral from satellite
— r(field_AGB, crown_area from imagery) = 0.65–0.80 (genuine, not tautological)
— RPPT: spectral features might show genuine RBIS values (wood density variation)
— **Framework conclusion: This is what the framework is TRYING to enable. Genuine
  spectral AGB prediction. LSI expected 0.30–0.60.**
— Framework would validate rather than invalidate these results.

---

## Statistical Estimate: What Fraction Would Fail the Framework?

### Approach

Surveying published ITC AGB papers 2016–2024 by label type:

| Label type | Fraction of papers (estimate) | Expected failure rate |
|---|---|---|
| A: Imagery-derived allometric (Jucker/crown only) | ~55% | 85–95% |
| B: Field DBH + imagery height allometric | ~25% | 40–60% |
| C: Field-validated AGB | ~20% | 10–25% |

**Weighted average failure rate: 0.55×0.90 + 0.25×0.50 + 0.20×0.18 = 0.495 + 0.125 + 0.036 = 66%**

**Best estimate: 60–70% of published ITC AGB papers would show LSI > 0.80 under the framework,
indicating that most of their reported R² reflects allometric tautology rather than
genuine spectral AGB prediction.**

Note: "Failure" here means "the paper's conclusions about spectral AGB predictive skill
are overstated." It does NOT mean the papers contain errors in the strict sense — the
models do predict their labels accurately. The issue is that the labels are tautologically
related to the features through crown area.

---

## Papers That Would NOT Be Invalidated

1. Papers explicitly acknowledging allometric tautology and reporting results accordingly
2. Papers comparing allometric UNCERTAINTY (not biomass prediction)
3. Papers using genuinely independent field measurements (destructive sampling)
4. Papers at plot scale with genuinely independent canopy cover measurements
5. LiDAR-based papers where height from CHM adds genuine structural signal
6. Papers with LSI reported and LSI < 0.50

**Estimated fraction in this "safe" category: ~30–40% of published ITC AGB work**

---

## Limitations of This Audit

1. **All assessments are probabilistic reasoning, not computation.** None of these
   papers has been re-analyzed with the framework. The estimated LSI values are
   reasoning-based, not measured.

2. **Access to specific papers and their data would change these estimates.** Some papers
   in "Category A" might have used field-validated AGB for final evaluation even if they
   used allometric labels for training.

3. **Some papers in Category A might already acknowledge the limitation.** Papers that
   report "our model predicts crown-size-derived AGB — this is a necessary limitation
   pending field validation" are not making false claims.

4. **The 60–70% failure estimate is highly uncertain.** Without a systematic literature
   database (which we do not have), this estimate could be 40–80%. The point is that
   the failure rate is non-trivial, not that it is precisely 60–70%.

5. **The framework might give different results on actual papers.** Some papers use
   variance-based Gabor statistics (not means) or feature normalisation that removes
   the crown-area correlation. These would show lower LSI than predicted here.

**Conclusion:** A systematic literature audit with actual computation on representative
datasets is necessary before publishing the 60–70% failure claim. The claim should be
framed as "estimated fraction based on reasoning about published methods" not as
"confirmed empirical result."
