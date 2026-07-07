# Universal Leakage Detection Framework
## A reusable protocol for detecting proxy learning, hidden geometry, and label leakage
## in vegetation biomass models — applicable from Random Forest to Foundation Models

**Date:** 2026-06-27
**Origin:** Developed from systematic falsification of Gabor texture hypothesis on
10,483 GKVK urban tree crowns at 0.3m GSD.
**Scope:** Any regression or classification model predicting biological target
variables from remote sensing features.

---

## Problem Statement

A model that achieves high predictive accuracy (R², RMSE) on a validation set does
not necessarily encode the biological signal it claims to encode. It may instead
encode a proxy — a feature that correlates with the label through a non-biological
pathway. Leakage of this kind is:

1. **Not caught by standard train/test splits** — both splits share the same confound
2. **Not caught by cross-validation** — CV reduces variance, not bias
3. **Not caught by permutation tests** — permuting labels removes the leakage too
4. **Not self-correcting** — models improve on proxies indefinitely, diverging from biology

This framework provides a systematic protocol to detect and quantify each leakage type
before publication.

---

## Taxonomy of Leakage Types

### Type 1: Label Leakage
**Definition:** The prediction target (label) is derived from features in the input
space, creating a tautological predictive relationship.

**Remote sensing example:** AGB derived from crown area via allometric equation.
Any feature correlated with crown area will appear to predict AGB.

**Diagnostic:** r(label, dominant_feature) > 0.95 with a simple function.

### Type 2: Size Leakage (Geometry Proxy)
**Definition:** A feature appears to predict a biological quantity but is
actually encoding object size through a geometric artifact of how the feature
is extracted.

**Remote sensing example:** Mean Gabor filter response per crown polygon decreases
with crown size through boundary-edge-density scaling.

**Diagnostic:** |r(feature, area)| / |r(feature, target)| > 0.8 (>80% of
predictive correlation mediated by size)

### Type 3: Spatial Leakage
**Definition:** Model performance is driven by spatial clustering of similar
objects rather than individual object properties.

**Remote sensing example:** Species-patch clustering (mango orchards, palm rows)
causes spatially autocorrelated predictions that survive train/test splits unless
spatial blocking is used.

**Diagnostic:** Moran's I of model residuals > 0.10 (Anselin 1995 threshold).

### Type 4: Spectral Leakage
**Definition:** A spectral feature captures label-correlated information through
an unintended channel — illumination, atmospheric condition, seasonal variation —
rather than through the biological property of interest.

**Remote sensing example:** Raw DN brightness correlates with crown health, but
also with sun angle, cloud fraction, and acquisition date.

**Diagnostic:** Feature R² on labels drops significantly after illumination
normalization or atmospheric correction.

### Type 5: Annotation Leakage
**Definition:** Training labels are assigned using rules that reference input
features, creating a feedback loop between annotation and prediction.

**Remote sensing example:** Mango label assigned using ExG > 0.08 threshold.
Any ExG-correlated feature will appear to predict the mango-class label.

**Diagnostic:** r(labelling_feature, target) computed before vs. after removing
the labelling rule feature.

### Type 6: Resolution Leakage
**Definition:** A feature derived at high resolution (e.g., 0.3m) implicitly
encodes information available at lower resolution, giving false impression of
high-resolution advantage.

**Remote sensing example:** Crown area computed from 0.3m segmentation is
equivalent to crown area from 1m imagery — the resolution gain is spurious.

**Diagnostic:** Feature predictive power vs. downsampled equivalent at 1m, 5m, 30m.

---

## The Framework: Five Mandatory Diagnostic Tests

### Test 1: Label-Feature Dependency Test (LFDT)

**Purpose:** Quantify how much label variance is explained by a dominant feature
or feature group BEFORE any model training.

**Protocol:**
```python
# 1. Identify dominant feature (usually the most physically obvious one)
# 2. Fit log-log linear regression: log(label) ~ log(dominant_feature)
# 3. Compute R²_dominant
# 4. Report: fraction of label variance explained by a single linear predictor
```

**Threshold:** If R²_dominant > 0.80, the label is substantially tautological.
Report this before any model result.

**GKVK example:** R²(crown_area → AGB) = 0.9964. The label is 99.64% tautological.
All subsequent R² must be interpreted within this context.

### Test 2: Residual Predictive Power Test (RPPT)

**Purpose:** Determine if any feature predicts the label beyond the dominant feature.

**Protocol:**
```python
# 1. Fit allometric model: residuals = label - f(dominant_features)
# 2. For each candidate feature group G:
#    a. Run 5-fold CV on: G → allometric_residuals
#    b. Record R²_residual with confidence interval
# 3. Compare R²_raw (on label) vs. R²_residual (on residuals)
```

**Threshold:** Feature is a genuine predictor if R²_residual > 0.05 (small but
non-trivial biological signal, higher than CV noise floor).

**GKVK example:**
- Gabor: R²_raw=0.715, R²_residual=−0.002 → pure proxy
- VI: R²_raw=0.373, R²_residual=0.498 → genuine (inverted: works better on residuals)
- json_exg_mean: R²_raw~0 (single feat), R²_residual=0.197 → genuine

### Test 3: Proxy Detection Test (PDT) — per feature

**Purpose:** For each individual feature, measure how much of its predictive
correlation with the label is mediated by the dominant feature (size/area).

**Protocol:**
```python
def proxy_dependence_score(feature, dominant, label):
    r_dom  = pearsonr(feature, dominant)[0]
    r_lab  = pearsonr(feature, label)[0]
    if abs(r_lab) < 1e-6: return np.nan
    return (r_dom**2) / (r_lab**2)
```

**Interpretation:**
| PDS value | Interpretation |
|---|---|
| 0.0–0.2 | Biological signal dominant |
| 0.2–0.5 | Mixed: partial proxy |
| 0.5–0.8 | Mostly proxy |
| 0.8–1.0 | Strong proxy |
| >1.0 | Feature's "predictive power" is anti-correlated (cancellation artifact) |

**GKVK example:**
- Gabor_0_21_mean: PDS = (0.498)²/(0.507)² = 0.965 (97% proxy)
- json_exg_mean: PDS = 0.000 (0% proxy)
- vi_ExG_mean: PDS = (0.195)²/(0.007)² = 778 (more area-correlated than label-correlated)

### Test 4: Spatial Autocorrelation Test (SAT)

**Purpose:** Detect if model performance is driven by spatial clustering rather
than individual object properties.

**Protocol:**
```python
# 1. Train model, generate predictions
# 2. Compute residuals (observed - predicted)
# 3. Compute Moran's I with k=8 nearest neighbours
# 4. Compare to expected Moran's I under spatial randomness (-1/(n-1))
```

**Threshold:** Moran's I > 0.10 indicates significant spatial clustering of errors.
The model is partially predicting spatial zone effects, not individual tree properties.

**GKVK example:** Gabor residual Moran's I = 0.1227 (expected = −0.0001).
Species-patch clustering explains ~12% of spatial variance in residuals.

**For CNN/ViT:** Generate a spatial map of prediction errors. If cluster size is
larger than the model's receptive field, spatial leakage is confirmed.

### Test 5: Biological Signal Isolation Test (BSIT)

**Purpose:** Identify what fraction of remaining variance (after dominant feature removal)
can be attributed to known biological variables.

**Protocol:**
```python
# 1. Collect auxiliary biological information:
#    - Species labels
#    - Field-measured DBH (if available)
#    - Field-measured height (if available)
#    - Phenological stage
# 2. For each variable, compute r(variable, allometric_residuals)
# 3. Report the explained biological fraction
```

**GKVK example:**
- Species (3-class dummy): explains 77% of json_exg's residual signal
- json_exg within-species: r=0.114 (marginal within-species biology)
- Total variance explained by any known biological variable: R²≈0.20 on residuals

---

## Novel Diagnostic Metrics

### Metric 1: Proxy Dependence Score (PDS)

```math
PDS(f, d, y) = r²(f, d) / r²(f, y)
```

where f = feature, d = dominant variable (area), y = label.

- PDS = 0: feature is orthogonal to size; its AGB correlation is entirely biological
- PDS = 1: all predictive correlation is mediated by size
- PDS > 1: feature correlates with size more than with label (label is noisy size proxy)

**Implementation:**
```python
def pds(feature, dominant, label):
    r_dom = np.corrcoef(feature, dominant)[0,1]
    r_lab = np.corrcoef(feature, label)[0,1]
    if abs(r_lab) < 1e-6: return np.nan
    return (r_dom**2) / (r_lab**2)
```

### Metric 2: Residual Biological Information Score (RBIS)

```math
RBIS(f, r) = max(r²(f, r_{allom}), 0)
```

where r_allom = allometric residuals after removing dominant feature.

- RBIS = 0: no genuine biological signal (all predictive power is proxy)
- RBIS = 1: feature perfectly predicts the non-allometric component of AGB
- RBIS > 0 is the necessary condition for calling a feature "biologically informative"

**Implementation:**
```python
def rbis(feature, residuals):
    r = np.corrcoef(feature, residuals)[0,1]
    return float(max(r**2, 0))
```

### Metric 3: Leakage Sensitivity Index (LSI)

Defined at the model level (not per-feature):

```math
LSI(M) = 1 - \frac{\max(R^2_{M,\text{resid}}, 0)}{\max(R^2_{M,\text{raw}}, \epsilon)}
```

where M is a model, R²_raw is 5-fold CV R² on the raw label, R²_resid is 5-fold CV R²
on allometric residuals, and ε = 0.001 is a floor to prevent division by zero.

- LSI = 1: model performance completely collapses after size removal (pure proxy)
- LSI = 0: model performs equally on raw label and residuals (pure biological)
- LSI < 0: model performs BETTER on residuals than on raw label (genuine biological signal masked by tautology)

**GKVK values:**
- LSI(Gabor model) = 1 - 0 / 0.715 = **1.000** (pure proxy)
- LSI(VI model) = 1 - 0.498 / 0.373 = **−0.335** (better on residuals — genuine biology masked)
- LSI(full model) ≈ 1 - 0.001/0.998 ≈ **0.999** (overwhelmingly tautological)

### Metric 4: Geometry Reliance Index (GRI)

```math
GRI(M) = 1 - \frac{R^2_{\text{spectral-only}}}{R^2_{\text{full}}}
```

where full = all features, spectral-only = model without any geometric features.

- GRI = 0: spectral model equals full model (geometry adds nothing)
- GRI = 1: spectral model is useless, all performance requires geometry

**GKVK value:**
- GRI = 1 − 0.892 / 0.998 = **0.107** (10.7% of full R² requires geometry)

---

## Application to Model Architectures

### Random Forest / XGBoost / LightGBM

**Vulnerability:** Moderate. Feature importance correctly identifies high-PDS features
as dominant, but does not distinguish proxy from genuine.

**How to apply the framework:**
1. Run LFDT before model training
2. After training, apply RPPT on allometric residuals with same CV splits
3. Report both R²_raw and R²_residual in all ablation tables
4. Flag any feature with PDS > 0.8 as a potential proxy

**Typical LSI range observed in AGB papers:** 0.90–1.00 for Gabor/spectral-based papers
using allometric labels.

### CNN (ResNet, EfficientNet, ConvNeXt)

**Vulnerability:** HIGH. Convolutions naturally extract spatial features that correlate
with object size (large objects produce larger activation maps). The size-proxy effect
operates at the activation level, not the input feature level, making it harder to detect.

**How to apply the framework:**
1. Extract CNN predictions from the final layer
2. Compute SHAP or GradCAM attribution maps
3. Measure the spatial extent of activation per prediction: large activation area → crown size proxy
4. Apply RPPT: if R²_residual < 0.05 after allometric correction, the CNN learned crown size

**Critical test:** Predict allometric residuals directly from CNNpredictions.
If R²_resid < 0.05, the CNN is a geometry encoder.

**Additional risk:** Data augmentation (random crop, flip) on crown patches retains
the size proxy because the label does not change under augmentation.

### Vision Transformer (ViT, Swin, DeiT)

**Vulnerability:** HIGH. The number of tokens (patches) covering a crown region
scales with crown area. Attention maps can encode crown size as easily as they
encode spectral properties.

**How to apply the framework:**
1. Apply RPPT directly to ViT predictions
2. Visualize attention maps: do high-attention regions correspond to crown interiors
   (genuine structure) or crown edges (size proxy)?
3. Control experiment: shuffle the spatial arrangement of patches within each crown.
   If R² drops substantially → model uses spatial structure (which may be size-proxy)
   If R² unchanged → model uses spectral statistics (less size-prone)

### Segment Anything Model (SAM, SAM2)

**Vulnerability:** CRITICAL for AGB applications. SAM's primary output is segmentation
mask — i.e., crown area. If SAM features are used for AGB prediction:
- SAM features encode mask geometry by design
- Any AGB predictor built on SAM features has PDS approaching 1.0
- RPPT will give R²_residual ≈ 0

**Test:** Compute r(SAM_feature, crown_area) for each SAM embedding dimension.
Report the fraction of embedding dimensions with |r_area| > 0.3.

**Expected finding:** In forest AGB applications, >50% of SAM embedding dimensions
are strongly correlated with crown size.

### Foundation Models (Prithvi, Clay, SatMAE)

**Vulnerability:** MODERATE but subtle. Pretrained on diverse imagery — not
specifically designed to encode size. However:
- Fine-tuning on allometric AGB labels reintroduces size proxy through gradient descent
- Pretraining on time series may encode phenological features that correlate with species (lower PDS)
- Internal representations may be less size-correlated than explicit geometry features

**How to apply the framework:**
1. Apply RPPT to fine-tuned foundation model predictions
2. Measure PDS for each projection of the embedding onto principal components
3. If the leading PC of the embedding correlates with crown area: size proxy present

**Hypothesis:** Foundation models fine-tuned on allometric labels will converge to
extracting crown-size-correlated features, regardless of pretraining diversity.
The LSI of a fine-tuned Prithvi or Clay model on allometric AGB should be near 1.0
without explicit size-proxy countermeasures.

---

## Protocol: Step-by-Step Checklist

For any paper claiming remote sensing AGB prediction:

```
PRE-TRAINING CHECKS
[ ] 1. Compute r(label, crown_area): if > 0.90, report Label Tautology Factor
[ ] 2. Compute r(label, crown_diameter): if > 0.90, report jointly with area
[ ] 3. Identify all features with PDS > 0.8: flag as size proxies in paper

TRAINING
[ ] 4. Run 5-fold CV on raw label: record R²_raw
[ ] 5. Run 5-fold CV on allometric residuals: record R²_residual
[ ] 6. Compute LSI = 1 - max(R²_residual,0) / max(R²_raw,ε)

SPATIAL DIAGNOSTICS
[ ] 7. Compute Moran's I for model residuals: report if > 0.10
[ ] 8. Run spatial block CV: record ΔR² = R²_random - R²_spatial_block

FEATURE DIAGNOSTICS
[ ] 9. For all features: compute PDS, RBIS
[ ] 10. Report proportion of features with PDS > 0.8 (proxy features)
[ ] 11. Report proportion of features with RBIS > 0.05 (biological features)

REPORTING
[ ] 12. Report R²_raw AND R²_residual side-by-side in every ablation table
[ ] 13. Report LSI for every model variant
[ ] 14. Report GRI = 1 - R²_spectral / R²_full
[ ] 15. Provide code for all diagnostics
```

---

## Limitations

1. **Requires knowing the dominant variable:** The framework assumes crown area (or
   field-measured DBH) is available. For coarser-resolution studies, the dominant variable
   may be plot-level basal area or tree count per pixel.

2. **Allometric residuals are still noisy:** The "genuine" AGB variance (std=0.0186
   log-units for GKVK) is small. Statistical power to detect genuine signals is limited
   without large sample sizes (n > 1000 crowns recommended).

3. **Does not solve the label problem:** The residual diagnostic detects the allometric
   tautology but does not provide field-validated labels. Papers that fail the framework
   are not wrong — they report accurate predictions of an allometric formula, not field AGB.

4. **Computing LSI for CNN/ViT requires extracting intermediate predictions:** This
   requires access to the model's AGB predictions before any post-processing, which
   may require code modification.

5. **Not applicable to plot-level AGB:** At coarse resolution (>30m), crown geometry
   is not individually resolved. The tautology mechanism is different (stem density proxy
   rather than crown-area proxy), and a different dominant-variable test is needed.
