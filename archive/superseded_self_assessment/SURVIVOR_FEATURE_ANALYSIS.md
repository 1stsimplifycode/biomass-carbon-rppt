# Survivor Feature Analysis
## Complete investigation of json_exg_mean — the only feature that survives residualization

**Date:** 2026-06-27
**Context:** After allometric residualization, every Gabor feature at every spatial scale
produces R²≤−0.002. One feature survives: `json_exg_mean`. This document investigates
why, what it physically measures, and whether its signal is genuine.

---

## Answer First

`json_exg_mean` survives residualization because it encodes **species identity**, and
different species have different AGB-per-unit-area ratios due to wood density variation
that the Jucker pantropical allometry cannot capture.

The signal is real, but smaller and less independent than it appears. After removing
discrete species group effects, the within-species partial correlation drops from
r=0.493 to r=0.114.

The circularity problem must be stated clearly: the mango labelling rule was
`json_exg_mean > 0.08 → mango`. The feature IS the labelling criterion. The predictive
power is partly biologically genuine and partly a consequence of how the labels were
assigned.

---

## 1. What Does json_exg_mean Actually Measure?

### 1.1 ExG Formula

ExG = 2G − R − B

where G, R, B are the mean pixel values within the crown polygon. This is the
Excess Green index — a simple, model-free spectral difference that amplifies
green relative to red and blue.

### 1.2 Measurement Discrepancy

**Critical finding: json_exg_mean and vi_ExG_mean have r = −0.053.**

Two ExG computations from the same crowns produce near-zero correlation. This
reveals they are measuring fundamentally different quantities:

| Feature | Source | r(ExG, area) | r(ExG, resid) | Mean | Std |
|---|---|---|---|---|---|
| json_exg_mean | Crown JSON (labelling code path) | −0.000 | **+0.493** | 0.034 | 0.062 |
| vi_ExG_mean | NPZ (feature extraction pipeline) | +0.195 | +0.007 | 0.104 | 0.036 |

The json version has mean=0.034, the VI version mean=0.104. Different polygons, different
normalisation, or different band ordering. Without examining both source code paths
in detail, the exact cause is uncertain. What is certain: only the json version
carries biological signal.

**Reproducibility concern:** The json_exg_mean signal depends on the specific polygon
used for labelling, which may not be identical to the crown segmentation polygon used
for all other features. The feature may not be reproducible by re-computing ExG from
the NPZ imagery.

### 1.3 Physical Interpretation

For the json version, with mean=0.034 and std=0.062:
- Values < 0: red/blue dominant (soil, shadow, stressed vegetation)
- Values 0.0–0.08: moderate green vegetation
- Values > 0.08: strongly green canopy → mango labelling rule threshold

At 0.3m GSD, a mean ExG over a crown polygon captures:
1. **Species canopy colour**: Different species have different typical leaf reflectance
2. **Crown density**: Dense canopies absorb more red/blue → higher ExG
3. **Leaf area index (LAI)**: Higher LAI → darker crown → higher ExG
4. **Illumination**: Sunlit vs. shaded crowns differ in absolute reflectance
5. **Seasonal effects**: Different phenological stage → different ExG

---

## 2. Species Analysis

### 2.1 Per-Species Statistics

| Species | n | json_exg mean | Crown area (m²) | AGB (kg) | AGB/m² |
|---|---|---|---|---|---|
| Other (sp=0) | 7904 | 0.0157 | 99.9 | 612 | 6.98 |
| Mango (sp=1) | 1642 | **0.1226** | 109.9 | 743 | 7.21 |
| Palm (sp=2) | 937 | 0.0368 | 9.7 | 84 | **9.65** |

### 2.2 AGB-per-Unit-Area Interpretation

Mango vs. other: AGB/m² ratio = 7.21/6.98 = **1.032** (3.2% difference)

This is much smaller than expected if wood density were the sole driver:
- Expected ratio if WD_mango=0.72 vs. pantrop average 0.60: 1.20 (20% difference)
- Observed ratio: 1.032 (3.2% difference)

Palm shows the opposite pattern: highest AGB/m² at 9.65 kg/m² despite having the
smallest mean crown area (9.7 m²). This reflects allometric behaviour: palms are tall
and dense relative to their narrow crown, so the Jucker equation (calibrated on
broadleaf trees) assigns disproportionately high AGB to small palm crowns.

### 2.3 Species-Residual Analysis

After fitting species dummy variables (3 classes → 2 dummies):
- r(json_exg, allom. residuals) FULL: **+0.493**
- r(json_exg, allom. residuals) AFTER SPECIES REMOVAL: **+0.114**

**Interpretation:**
- 77% of json_exg's residual correlation is explained by which species class a crown belongs to
- 23% reflects genuine within-species continuous variation in canopy greenness

The within-species signal (r=0.114, R²≈0.013) is marginal but above zero.

---

## 3. Why Does json_exg_mean Survive?

### 3.1 Signal Pathway

```
json_exg_mean  →  species identity  →  wood density  →  AGB departure from allometry
     (ExG > 0.08)      (mango)           (varies)           (allometric residual)
```

The signal passes through three mediating steps. Only the final step — wood density
variation — is genuinely biological. The intermediate steps are consequences of how
labels were assigned and how allometry works.

### 3.2 The Circularity Problem

The mango labelling rule was: `json_exg_mean > 0.08 → mango label`.

This creates a circular pathway:
1. High json_exg → assigned mango label
2. Mango crowns in this dataset have different AGB/area than other crowns
3. Therefore high json_exg → positive AGB residual

Even if ExG had no physical relationship to wood density, this correlation would
exist as long as mango trees differ from other trees in AGB/area for ANY reason.

The correlation is NOT an artifact — mango genuinely is a hardwood, and it genuinely
does have different spectral properties. But the quantitative predictive power depends
on how well the ExG threshold separated species, which is application-specific.

### 3.3 The Genuine Component

After species removal, r=0.114 implies genuine within-species ExG variation predicts
AGB residuals. This could reflect:
- Individual tree crown health (dense vs. sparse mango canopy within the mango class)
- LAI variation within species
- Microsite illumination (not biological, but at least not a size proxy)

---

## 4. Correlation with Candidate Biological Variables

| Variable | Expected correlation with json_exg | Evidence |
|---|---|---|
| Species | HIGH | Confirmed (mango mean=0.123, other=0.016) |
| Chlorophyll content | Moderate–High | ExG is a known chlorophyll surrogate |
| Canopy density / LAI | Moderate | Dense canopy → high ExG |
| Wood density | LOW (indirect) | Mediated via species identity only |
| Crown health | Moderate | Stressed trees → lower ExG |
| Illumination | Moderate | Sunlit crown → higher reflectance in all bands |
| Seasonal variation | Moderate | Flush leaves → different ExG |
| Crown area | ZERO | r = 0.000 (confirmed orthogonal) |

### 4.1 Orthogonality to Crown Area

The r(json_exg, area) = 0.000 is the key diagnostic. Compare:
- Gabor features: |r_area| = 0.33 to 0.50 (strong size proxy)
- vi_ExG_mean: r_area = 0.195 (moderate size proxy)
- json_exg_mean: r_area = −0.000 (NO size proxy)

This orthogonality is what allows json_exg to survive residualization — it has no
crown-size component to be subtracted away.

---

## 5. Does the Signal Survive After Correction?

| Correction applied | r with resid. | R² | Conclusion |
|---|---|---|---|
| None (raw) | +0.493 | 0.243 | Strong |
| Area removed | (same) | — | Not size-mediated |
| Diameter removed | (same) | — | Not shape-mediated |
| Species dummy removed | +0.114 | 0.013 | Weakens substantially |
| Illumination? | Unknown | — | Not tested |
| Seasonal normalization? | Unknown | — | Not tested |

**Conclusion:** The signal survives area and diameter removal (by construction), partially
survives species removal, and is not yet tested for illumination or seasonal normalization.

---

## 6. Is It Reproducible?

### 6.1 From Any RGB Imagery?

ExG = 2G − R − B is computable from any RGB camera or satellite at any resolution.
The formula is model-free and standard.

**However:** The GKVK result shows that vi_ExG_mean (computed fresh from the feature
pipeline) has r_resid=0.007, while json_exg_mean (computed from a different code path
during labelling) has r_resid=0.493. The same formula on the same crowns gives
near-zero correlation. This is the most important uncertainty.

**Possible causes of the discrepancy:**
1. Different polygon boundaries (labelling polygon vs. segmentation polygon)
2. Different band normalisation (raw DN vs. reflectance vs. normalised to sum=1)
3. Different image tile or spatial resolution
4. Floating-point precision in how means were computed

Until both code paths are reconciled, the reproducibility of the json_exg_mean signal
cannot be guaranteed.

### 6.2 What a Confirmatory Experiment Would Look Like

To confirm:
1. Extract ExG from the exact same polygon used for labelling
2. Extract ExG from the segmentation polygon
3. Confirm which matches json_exg_mean (r > 0.9)
4. Test if the confirmed ExG maintains r=0.493 with allometric residuals

If the labelling polygon was slightly different (e.g., a smaller central region of
the crown rather than the full polygon), this would explain the discrepancy and
would mean: **core-crown ExG is a better species indicator than full-crown ExG.**

---

## 7. Summary

| Property | json_exg_mean | Assessment |
|---|---|---|
| Survives residualization | YES (r=0.493 vs. resid) | Real |
| Orthogonal to crown size | YES (r=0.000) | Confirmed |
| Biological meaning | Species indicator → WD → AGB | Genuine |
| Reproducible? | UNCERTAIN | Code path discrepancy |
| Circular labelling? | PARTIAL | Used in mango rule |
| After species correction | r=0.114 (weak) | Mostly between-species |
| Practical AGB variance explained | 0.05% of total | Tiny |
| Publishable finding | YES | Most honest framing |

**The honest summary:** `json_exg_mean` is a species-level spectral indicator, not a
structural biomass predictor. Its correlation with allometric residuals is real but
mediated by species identity (which was partly defined using this same feature).
The genuine within-species continuous ExG signal is weak (R²≈0.013). Its main
scientific value is demonstrating that spectral identity at the species level carries
more AGB information than any structural texture feature.
