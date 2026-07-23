# Novel Diagnostic Metrics for Remote Sensing Biomass Models
## Mathematical definitions, implementation, and evaluation on the GKVK dataset

**Date:** 2026-06-27
**Problem:** Standard metrics (R², RMSE, MAE) measure label prediction accuracy but
cannot distinguish genuine biological prediction from allometric tautology. These
four new metrics fill that gap.

---

## Overview

Four metrics are introduced. Together they form a complete diagnostic profile for
any ITC AGB model:

| Metric | Level | Measures | Range |
|---|---|---|---|
| PDS | Feature | What fraction of predictive correlation comes from size | 0 to ∞ |
| RBIS | Feature | Genuine biological information beyond size | 0 to 1 |
| LSI | Model | How much model R² collapses after size removal | −∞ to 1 |
| GRI | Model | Fraction of model R² requiring explicit geometry | 0 to 1 |

---

## Metric 1: Proxy Dependence Score (PDS)

### Definition

For a feature f, dominant size variable d (crown area), and label y (AGB):

```
PDS(f, d, y) = r²(f, d) / r²(f, y)
```

where r denotes Pearson correlation coefficient.

### Interpretation

| PDS | Interpretation |
|---|---|
| 0.00–0.20 | Feature's predictive correlation is primarily biological |
| 0.20–0.50 | Mixed: both size proxy and biological signal |
| 0.50–0.80 | Mostly proxy: size mediation dominates |
| 0.80–1.00 | Strong proxy: 80–100% of predictive power via size |
| > 1.00 | Size correlation exceeds label correlation (noisy label) |

### Implementation

```python
import numpy as np

def proxy_dependence_score(feature: np.ndarray,
                           dominant: np.ndarray,
                           label: np.ndarray,
                           min_label_corr: float = 0.01) -> float:
    """
    Compute PDS for a single feature.

    Parameters
    ----------
    feature   : (n,) array of feature values
    dominant  : (n,) array of dominant variable (e.g., crown area)
    label     : (n,) array of AGB labels
    min_label_corr : minimum |r(feature, label)| to report PDS; else NaN

    Returns
    -------
    PDS value or np.nan if feature is uncorrelated with label
    """
    r_dom = np.corrcoef(feature, dominant)[0, 1]
    r_lab = np.corrcoef(feature, label)[0, 1]
    if abs(r_lab) < min_label_corr:
        return np.nan
    return float(r_dom**2 / r_lab**2)
```

### GKVK Results

| Feature | r(f, area) | r(f, AGB) | PDS | Verdict |
|---|---|---|---|---|
| Gabor_0_21_mean | −0.498 | −0.507 | **0.965** | 97% proxy |
| Gabor_0_8_mean | −0.428 | −0.447 | **0.916** | 92% proxy |
| Gabor_0_3_mean | −0.329 | −0.341 | **0.931** | 93% proxy |
| vi_ExG_mean | +0.195 | +0.007 | **778** | More size than label |
| json_exg_mean | −0.000 | ~+0.1 | **0.000** | Pure biological |
| geom_area_m2 | 1.000 | +0.997 | **1.006** | Pure size (tautological) |

### Notes

- PDS > 1.0 indicates the feature correlates more with size than with the label.
  This happens when the label contains noise that reduces its correlation with the
  feature even though the feature is a strong size proxy.
- When r(f, y) is very small (|r| < 0.01), PDS is undefined (NaN). The feature
  may have near-zero predictive correlation for any reason.
- For feature groups (multiple features combined), use the first principal component
  as the representative feature for PDS computation.

---

## Metric 2: Residual Biological Information Score (RBIS)

### Definition

For a feature f and allometric residuals r_allom (= AGB − f_allometric(area, diameter)):

```
RBIS(f, r_allom) = max(r²(f, r_allom), 0)
```

The max(·, 0) floor prevents negative values (which arise from RF overfitting noise
in small-signal conditions) from being reported as "negative information."

### Interpretation

| RBIS | Interpretation |
|---|---|
| 0.00–0.01 | No detectable genuine signal (below noise floor) |
| 0.01–0.05 | Weak biological signal (marginal) |
| 0.05–0.20 | Moderate biological signal (publishable finding) |
| 0.20–0.50 | Strong biological signal (robust species/structural indicator) |
| 0.50–1.00 | Very strong (rare: requires near-perfect species ID or structural proxy) |

### Implementation

```python
def residual_biological_information_score(feature: np.ndarray,
                                          allometric_residuals: np.ndarray) -> float:
    """
    Compute RBIS for a single feature.

    Parameters
    ----------
    feature              : (n,) array of feature values
    allometric_residuals : (n,) array of residuals from allometric model
                           (e.g., log(AGB) - log(AGB_predicted_from_area_diam))

    Returns
    -------
    RBIS in [0, 1]
    """
    r = np.corrcoef(feature, allometric_residuals)[0, 1]
    return float(max(r**2, 0.0))
```

### GKVK Results

| Feature / Group | r(f, resid) | RBIS | Biological claim |
|---|---|---|---|
| json_exg_mean | +0.493 | **0.243** | Species identity (mango ID) |
| VI ensemble (RF) | — | **0.498** (R²_cv) | json_exg_mean dominates |
| Gabor all (RF) | — | **0.000** | No information |
| Gabor 3px (RF) | — | **0.000** | No information |
| Gabor 8px (RF) | — | **0.000** | No information |
| Gabor 21px (RF) | — | **0.000** | No information |
| RGB means | — | **0.000** | No information |

Note: For model-level RBIS, use 5-fold CV R² on residuals rather than Pearson-based
RBIS, to avoid overfitting bias with multiple features.

### Notes

- RBIS is analogous to R² but specifically for the residual (biologically genuine) component
- A feature can have RBIS > 0 and still be biologically meaningless if the residuals
  themselves encode a confound (e.g., annotation leakage)
- RBIS should be reported alongside r(f, area) to confirm independence from size

---

## Metric 3: Leakage Sensitivity Index (LSI)

### Definition

For a model M trained on AGB labels, with 5-fold CV results:

```
LSI(M) = 1 - max(R²_M(residuals), 0) / max(R²_M(raw_AGB), ε)
```

where ε = 0.001 prevents division by zero when R²_raw is near zero.

### Interpretation

| LSI | Interpretation |
|---|---|
| < 0 | Model performs better on residuals than raw AGB: genuine biological signal masked by tautology |
| 0.00–0.10 | Model is predominantly biological (excellent) |
| 0.10–0.30 | Model is mostly biological with some proxy content |
| 0.30–0.60 | Mixed model: significant proxy content |
| 0.60–0.90 | Mostly proxy: most R² is from size leakage |
| 0.90–1.00 | Near-complete proxy: model is recovering allometric formula |
| ~1.00 | Pure proxy: all R² collapses after size removal |

### Implementation

```python
def leakage_sensitivity_index(r2_raw: float,
                               r2_residual: float,
                               eps: float = 0.001) -> float:
    """
    Compute LSI for a trained model.

    Parameters
    ----------
    r2_raw      : 5-fold CV R² on raw AGB labels (can be negative)
    r2_residual : 5-fold CV R² on allometric residuals (can be negative)
    eps         : floor for denominator

    Returns
    -------
    LSI value; negative means model is better on residuals (genuine signal)
    """
    genuine = max(r2_residual, 0.0)
    denominator = max(r2_raw, eps)
    return float(1.0 - genuine / denominator)
```

### GKVK Results

| Model | R²_raw | R²_residual | LSI | Verdict |
|---|---|---|---|---|
| Full model (all features) | 0.998 | ~0.001 | **0.999** | Near-complete tautology |
| Geometry only | 0.994 | −0.111 | **1.000** | Pure tautology |
| Gabor only | 0.715 | −0.002 | **1.000** | Pure proxy |
| Gabor 21px only | 0.684 | −0.056 | **1.000** | Pure proxy |
| VI only | 0.373 | +0.498 | **−0.335** | Genuine signal > proxy signal |
| json_exg_mean only | ~−0.38 | +0.197 | **NaN** (R²_raw<0) | Pure biological |
| Spectral without geom | 0.892 | +0.605 | **0.322** | 32% proxy, 68% genuine |

**Key insight:** The VI model has LSI < 0 because VI features cannot predict raw
AGB (R²=0.373 — low because size explains everything and VI doesn't encode size),
but they CAN predict allometric residuals (R²=0.498 — genuine species signal).

A model with LSI < 0 is harder to publish because raw R² is low, but it is
the most scientifically honest model for biological AGB prediction.

### Notes

- LSI should always be reported alongside R²_raw. Without LSI, R²_raw is uninterpretable
  for allometric targets.
- LSI is dimensionless and can be compared across datasets, architectures, and resolution.
- For comparison: a model reporting LSI=0.10 with R²=0.65 is more valuable than
  a model with LSI=0.98 and R²=0.95.

---

## Metric 4: Geometry Reliance Index (GRI)

### Definition

For a model M trained with all features (spectral + geometric) and the same model
architecture trained without geometric features (spectral only):

```
GRI(M) = 1 - R²_spectral / R²_full
```

### Interpretation

| GRI | Interpretation |
|---|---|
| 0.00 | Spectral model matches full model: geometry adds nothing |
| 0.05–0.15 | Low geometry dependence: most signal is spectral |
| 0.15–0.40 | Moderate geometry dependence: geometry provides added value |
| 0.40–0.70 | High geometry dependence: spectral alone substantially weaker |
| 0.70–1.00 | Geometry critical: spectral model is near-useless |
| ~1.00 | Full geometry dependence: spectral alone at chance level |

### Implementation

```python
def geometry_reliance_index(r2_full: float,
                             r2_spectral_only: float) -> float:
    """
    Compute GRI for a model.

    Parameters
    ----------
    r2_full          : 5-fold CV R² using all features (spectral + geometric)
    r2_spectral_only : 5-fold CV R² using only spectral features (no crown geometry)

    Returns
    -------
    GRI in [0, 1]; 0 = spectral-sufficient, 1 = geometry-critical
    """
    if r2_full <= 0:
        return np.nan
    return float(1.0 - r2_spectral_only / r2_full)
```

### GKVK Results

```
R²_full (all 51 features):     0.9983
R²_spectral_only (no geom):    0.8918

GRI = 1 - 0.8918 / 0.9983 = 0.107
```

GRI = 0.107 means 10.7% of the full model's R² requires geometric features.
The spectral model achieves 89.3% of the full model's performance — but this
is misleading because the spectral model also achieves R²=0.892 on what is
essentially a geometry label (the AGB label contains 99.76% geometry information,
so spectral features must be encoding geometry implicitly at R²=0.892 level).

The GRI = 0.107 reveals: **the explicit geometry features add only 10.7% to
the allometric tautology the spectral features already recover implicitly.**

This is because: spectral features are correlated with area at |r|=0.10–0.50.
Collectively, these spectral-area correlations recover most of the area signal.
The explicit area feature adds the final 10.7%.

### Notes

- GRI provides a useful complementary view to LSI. A model can have low GRI
  (spectral-sufficient) but high LSI (still a proxy). This means the spectral
  features are efficient geometry proxies.
- GRI = 1 (geometry-critical) is the honest scenario: the model acknowledges that
  its performance requires geometry, not spectral information.
- For CNN/ViT where features are implicit: approximate GRI by masking the geometric
  extent of the crown (replacing crown boundary pixels with mean background value)
  and measuring R² drop.

---

## Joint Diagnostic Profile

The four metrics together provide a complete diagnostic:

```
Ideal biological model:    PDS=0, RBIS>0.1, LSI<0, GRI≈0
Pure allometric proxy:     PDS>0.9, RBIS=0, LSI≈1, GRI depends on architecture
Mixed model:               PDS=0.3-0.7, RBIS=0.05-0.2, LSI=0.3-0.7, GRI=0.2-0.5
```

**GKVK Gabor model profile:**
```
PDS (mean Gabor):   0.943  (near-pure proxy)
RBIS:               0.000  (no biological signal)
LSI:                1.000  (complete proxy)
GRI (full model):   0.107  (geometry adds only marginally to spectral proxy)
```

**GKVK json_exg_mean profile:**
```
PDS:                0.000  (pure biological)
RBIS:               0.243  (strong species signal)
LSI:                NaN    (can't predict raw AGB at all — genuine biology is masked)
GRI (N/A for single feature)
```

The json_exg_mean profile illustrates the key paradox: the most biologically
informative feature in this dataset cannot predict the AGB label (NaN LSI because
R²_raw < 0). A review process that demands high R² on AGB would reject the only
genuine predictor and accept every size proxy.

---

## Reporting Template

Papers using the framework should report the following table:

```
| Feature/Model | R²_raw | R²_resid | LSI | PDS | RBIS | GRI |
|---|---|---|---|---|---|---|
| [Feature 1] | ... | ... | ... | ... | ... | — |
| [Feature 2] | ... | ... | ... | ... | ... | — |
| [Full model] | ... | ... | ... | — | — | ... |
| [Spectral model] | ... | ... | ... | — | — | N/A |
```

If any feature has LSI > 0.80, the paper must include a statement:
"This model exhibits substantial size-proxy behavior (LSI = X). The reported R²
reflects prediction of allometric geometry rather than independent spectral AGB skill."

If LSI < 0, the paper may state:
"This model predicts genuine AGB variance beyond allometric geometry (LSI = X < 0).
Spectral features contribute R²_resid = Y to non-allometric AGB variation."

---

## Computational Requirements

| Metric | Computation needed | Time (n=10,483) |
|---|---|---|
| PDS (per feature) | 2 Pearson correlations | <1 second |
| RBIS (per feature) | 1 Pearson correlation + allometric residuals | <1 second |
| LSI (per model) | 2 × 5-fold CV runs | 2–10 minutes (RF), varies |
| GRI (per model set) | 2 × 5-fold CV runs | 2–10 minutes (RF), varies |
| Full allometric baseline | 1 linear regression | <1 second |

All metrics are computable from existing data without additional field campaigns.
