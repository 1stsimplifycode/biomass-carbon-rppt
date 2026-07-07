# Residual Gabor Analysis
## Does Gabor texture predict biomass beyond crown size?

**Date:** 2026-06-24
**Source data:** multimodal_features_v3.npz, n=10,483 crowns
**Script:** scripts/phase_analysis_fast.py
**Authoritative results:** outputs/gkvk/reports/phase_analysis.json

---

## Answer First

**No. Gabor texture has zero predictive power for individual tree AGB beyond crown size.**

After removing the area+diameter contribution via allometric regression, all 12 Gabor
features across all three spatial scales produce R²≤−0.002. This is not a weak effect —
it is a complete collapse to chance-level prediction.

---

## 1. Method

### 1.1 Allometric Baseline

Target AGB is log10(AGB_kg + 1), derived from the Jucker (2017) allometric equation
which uses crown area and crown diameter as primary inputs.

A linear regression in log space was fitted:
```
log10(AGB + 1) = a + b·log10(area + 1) + c·log10(diameter + 1)
```

Estimated coefficients: intercept=1.704, b_area=2.304, b_diam=−3.216

This simple 2-predictor linear model achieves **R²=0.9976** — it accounts for 99.76%
of all AGB variance in the dataset.

The remaining 0.24% of variance (log-scale residuals with std=0.0186 log units)
constitutes the **allometric residuals** — the AGB variation that is NOT explained
by crown size and shape.

### 1.2 Residual Prediction

The question is: can any spectral or texture feature explain these residuals?

Models tested on the allometric residuals:
- Gabor features (12 total: 4 orientations × 3 scales)
- Vegetation indices (16 features including json_exg_mean)
- RGB mean features (6)
- Colour space features (9: HSV, Lab, YCbCr)
- Full spectral without geometry (42 features)

All models: Random Forest, n_estimators=200, 5-fold CV.
Ridge regression also tested to rule out RF artifacts.

---

## 2. Results

### 2.1 Allometric Baseline Performance

| Model | Target | R² | RMSE |
|---|---|---|---|
| log_area + log_diam (LR) | log(AGB) | 0.9976 | 0.0186 log-units |
| Full geometry RF | AGB (kg) | 0.9941 | 30.8 kg |
| Crown area alone (LR) | log(AGB) | 0.9964 | 0.0228 log-units |
| Naive mean predictor | AGB (kg) | 0.000 | 402.2 kg |

The allometric regression is near-perfect because AGB is **derived** from area and
diameter via the Jucker equation. This confirms the allometric tautology.

### 2.2 Gabor on Allometric Residuals — The Critical Test

| Feature set | n_feat | R² (allom. resid.) | R² std | Verdict |
|---|---|---|---|---|
| **Gabor all (12)** | 12 | **−0.0021** | 0.0072 | No signal |
| Gabor RF resid. test | 12 | −0.0456 | 0.0160 | No signal |
| Gabor Ridge regression | 12 | −0.0018 | 0.0016 | No signal |
| Vegetation indices (16) | 16 | +0.4978 | 0.0385 | Genuine signal |
| — json_exg_mean alone | 1 | +0.1974 | 0.0465 | Genuine signal |
| — All other VIs alone | 1 ea | −0.43 to −0.48 | — | No signal |
| RGB (6) | 6 | −0.0524 | 0.0075 | No signal |
| Colour spaces (9) | 9 | −0.0386 | 0.0075 | No signal |
| Full spectral (42) | 42 | +0.6048 | 0.0310 | Dominated by json_exg_mean |

**The Gabor R²=−0.002 is not close to zero — it IS zero within measurement noise.**
The negative values (worse than predicting the mean) indicate the RF is fitting noise
in training folds that does not replicate in test folds.

### 2.3 What Drives the Gabor R²=0.715 on Raw AGB?

The Gabor-area Pearson correlations reveal the mechanism:

| Gabor feature | r with crown area | r with AGB (raw) | r with allom. resid. |
|---|---|---|---|
| Gabor_0_21_mean | −0.498 | −0.507 | ≈0 |
| Gabor_90_21_mean | −0.482 | −0.492 | ≈0 |
| Gabor_0_8_mean | −0.428 | −0.447 | ≈0 |
| Gabor_0_3_mean | −0.329 | −0.341 | ≈0 |
| Gabor_90_3_mean | −0.324 | −0.335 | ≈0 |

**Pattern:** Every Gabor feature correlates negatively with crown area at r≈−0.33 to −0.50.
Crown area is virtually synonymous with AGB (r≈0.998). Therefore every Gabor feature
also correlates with AGB at nearly the same magnitude. The Gabor-AGB correlation IS
the Gabor-area correlation — there is no independent structural signal.

**Mechanistic explanation:** Large crowns produce spatially homogeneous Gabor filter
responses because the crown interior occupies large contiguous patches. A Gabor filter
at 21-pixel (6.3m) scale can only respond to texture at that spatial frequency;
a large crown gives uniformly low mean filter response (smooth interior) while a small
crown gives higher mean response (edge effects dominate the whole crown). This is a
geometric artifact of how mean Gabor response scales with crown size.

### 2.4 Permutation Significance

The Gabor-on-allometric-residuals experiment was confirmed with permutation tests
(n=200 label permutations). Results from Phase 1D of the main analysis script:
- Gabor → allom. residuals: R²=−0.002, p > 0.5 (not distinguishable from chance)
- Gabor → geometry RF residuals (kg): R²=−0.046, p > 0.5

No Gabor feature survives permutation testing on size-corrected AGB.

---

## 3. The Genuine Signal: json_exg_mean

The only spectral feature with genuine predictive power beyond crown size is
`json_exg_mean` — the mean Excess Green (ExG) value from the crown polygon JSON,
measured during the original GKVK image labelling.

| Feature | r with allom. resid. | r with crown area | R² on allom. resid. |
|---|---|---|---|
| json_exg_mean | **+0.493** | **−0.000** | **0.1974** |
| All other VIs (15) | −0.028 to +0.023 | −0.202 to +0.195 | −0.43 to −0.48 |

**json_exg_mean is orthogonal to crown area (r=0.000) and predicts 19.7% of size-corrected AGB.**

This feature is essentially a **species-type indicator**:
- Mango crowns: large area (AGB high), dense dark-green canopy → low ExG (saturated green)
- Palm crowns: small area (AGB lower), sparser, different leaf reflectance → higher ExG
- "Other" class: intermediate values

The allometric tautology produces AGB from area regardless of species. Real trees of
the same area may have different AGB depending on wood density and crown architecture.
`json_exg_mean` captures the species signal that the Jucker pantropical allometry
cannot differentiate. This is a genuine, biologically meaningful predictor.

However:
1. json_exg_mean was constructed as part of the pseudo-labelling rule (mango: exg_mean>0.08)
2. It may partially encode circular information (the label itself influenced this threshold)
3. Its R²=0.197 represents 0.24% × 0.197 ≈ 0.047% of total AGB variance — small but real

---

## 4. What Does This Mean for the Full Gabor Pipeline?

### 4.1 Apparent vs. Genuine Performance

| Evaluation mode | Gabor R² | Interpretation |
|---|---|---|
| Gabor → raw AGB (kg, RF) | 0.715 | Apparent: crown-size proxy |
| Gabor → raw AGB (log, RF) | 0.860 | Apparent: same proxy, log compression amplifies |
| Gabor → allometric residuals | −0.002 | Genuine: zero signal beyond size |

The log-scale result (R²=0.860) is amplified relative to kg-scale (0.715) because
log-compression reduces the influence of large-AGB outliers, giving the appearance
of better predictive performance. Both are size proxies.

### 4.2 The Area-Correlation Explains Everything

A simple single-feature model: `log(AGB) ≈ f(mean_Gabor_21px)`, where the Gabor
feature acts as a noisy proxy for crown area (r=−0.498), accounts for approximately
r²=0.248 of AGB variance from this one feature. The full 12-feature Gabor model
achieves R²=0.715 (kg) by combining 12 such proxies, all encoding slightly different
aspects of crown size and shape.

After crown area and diameter are explicitly included, the Gabor features add ΔR²≈0.
This is why geometry features dominate with 770:1 SHAP ratio over any Gabor feature
in the full model (feature_importance.json).

---

## 5. Comparison with Prior Claims

### 5.1 Destruction Test (geometry_ablation.json)

The geometry ablation test reported Gabor-only R²=0.860 (log scale). This result
is NOT overturned — it is correctly reproduced (log scale: R²≈0.860, kg scale:
R²=0.715). What the ablation test could not distinguish was whether this R² reflected:
(a) genuine structural information in the texture signal, or
(b) crown-size proxy through texture correlation with area.

The residual analysis definitively answers: it is (b).

### 5.2 Against "Genuine Spectral Structural Signal"

BREAKTHROUGH_DISCOVERY.md (generated earlier) claimed:
> "Gabor canopy texture achieves R²=0.860 for individual tree AGB without crown
> geometry — demonstrating genuine structural information in sub-metre texture."

This claim is **FALSE**. The 0.860 is a size proxy. The genuine spectral signal is
R²=0.197 from json_exg_mean on size-corrected AGB, and this is a species indicator,
not a structural surrogate.

---

## 6. Summary Table

| Hypothesis test | Result | Verdict |
|---|---|---|
| Gabor predicts raw AGB | R²=0.715 | TRUE but misleading (size proxy) |
| Gabor predicts allometric residuals | R²=−0.002 | FALSE — zero signal |
| 3px Gabor predicts residuals | R²=−0.054 | FALSE at small scale |
| 8px Gabor predicts residuals | R²=−0.047 | FALSE at medium scale |
| 21px Gabor predicts residuals | R²=−0.056 | FALSE at large scale |
| VI predicts residuals | R²=+0.498 | TRUE — driven by json_exg_mean |
| json_exg_mean predicts residuals | R²=+0.197 | TRUE — species indicator |
| Gabor encodes genuine structure | — | **FALSIFIED** |
| Allometric tautology present | R²=0.9976 from area+diam | **CONFIRMED** |

---

## 7. Implications

1. **The Gabor R²=0.860 should not be reported as a biomass prediction result.**
   It is a mathematical consequence of: (a) AGB being derived from crown area,
   and (b) Gabor features correlating with crown area at r=0.33–0.50.

2. **The allometric tautology is near-complete** (R²=0.9976 from area+diam).
   Any future publication using Jucker-derived AGB as the target and crown
   geometry as a feature will report R²>0.99 regardless of spectral features.

3. **The only genuine spectral signal identified is json_exg_mean** — a species-type
   indicator that predicts 19.7% of size-corrected AGB. This is biologically meaningful
   but limited (≈0.05% of total AGB variance).

4. **A field-validated AGB target would reveal the true spectral prediction ability.**
   The current results cannot discriminate between:
   (a) genuinely zero spectral AGB signal at this site, and
   (b) spectral AGB signal masked by the allometric proxy target.
