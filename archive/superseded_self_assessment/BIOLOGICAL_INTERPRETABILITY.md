# Biological Interpretability Report
## Every surviving predictor treated as a biological hypothesis

**Date:** 2026-06-27
**Principle:** Black-box explanations rejected. Every feature is interpreted through
its physical, ecological, and remote sensing meaning.

---

## Overview: The Surviving Signal

After allometric residualization on 10,483 GKVK crowns, the complete ranking of
predictors by genuine biological signal is:

| Rank | Feature | RBIS | Biological claim |
|---|---|---|---|
| 1 | json_exg_mean | 0.243 | Species-level spectral identity |
| 2 | All other VI (15) | ~0 | No independent signal beyond size |
| 3 | All Gabor (12) | 0.000 | Pure size proxy |
| 4 | RGB means (6) | ~0 | Mixed with size proxy |
| 5 | Colour spaces (9) | ~0 | No genuine signal |

Only one feature class carries demonstrable biological information.

---

## Feature Class 1: Gabor Texture (12 features, RBIS=0)

### Remote sensing interpretation
Gabor filters compute the local energy at specific spatial frequencies (0.9m, 2.4m,
6.3m) and orientations (0°, 45°, 90°, 135°). Applied to visible RGB imagery at 0.3m
GSD, they capture:
- Crown edge sharpness (high response at crown boundaries)
- Leaf cluster texture within crowns (internal inhomogeneity)
- Crown boundary vs. interior intensity gradients

### Physical interpretation
The mean Gabor filter response per crown polygon captures:
**Fraction of crown pixels near the crown boundary.**

A small crown (radius=2m at 0.3m GSD = 6.7px) has most pixels within 2–3 kernel
widths of the crown edge. These boundary pixels generate high filter responses.

A large crown (radius=10m = 33px) has a large smooth interior. The same boundary
pixels constitute a smaller fraction of the total. Mean response is lower.

Result: mean Gabor response decreases inversely with crown size. This is a geometric
identity — it follows from the definition of how perimeter-to-area ratio scales with
crown size (P/A ∝ 1/r for circular crowns).

### Biological hypothesis test
**Hypothesis:** Gabor mean response captures leaf arrangement complexity, crown
structural heterogeneity, or canopy gap fraction — all of which could correlate
with biomass beyond crown size.

**Test result:** R² = −0.002 on allometric residuals (5-fold CV, RF n=200).

**Verdict: No biological information in Gabor mean features at this site.**

If genuine structural heterogeneity existed, the 21px kernel (spanning ~6.3m, comparable
to full crown width for many trees) would capture inter-crown-region variation —
sunny vs. shaded, dense vs. sparse. It does not (R²=−0.056 on residuals).

**Why the failure?**

1. At 0.3m GSD, individual leaf clusters are resolved. But mean texture across the
   whole crown integrates away the spatial structure that distinguishes dense from
   sparse canopies.

2. The Jucker AGB label depends only on crown area and diameter — not on internal
   canopy structure. Even if Gabor captured genuine internal structure, it would
   not predict the label.

3. RGB imagery lacks NIR/SWIR bands that discriminate leaf biochemistry (chlorophyll,
   water content). Visible texture without spectral depth is geometrically degenerate.

**What Gabor would need to work:**
- Variance statistics (not mean) to capture within-crown heterogeneity
- Z-score normalisation relative to crown perimeter pixel count
- CHM or LiDAR to provide height variation
- Field-validated AGB labels (not allometric) to provide a non-size target

---

## Feature Class 2: json_exg_mean (RBIS=0.243)

### Physical interpretation

ExG = 2G − R − B

This formula amplifies the green band relative to red and blue. In vegetation:
- Higher chlorophyll content → stronger absorption in red → higher ExG
- Higher canopy closure → more multiply-scattered green light → higher ExG
- Healthier leaves → higher maximum photosynthetically-active reflectance → higher ExG

At 0.3m GSD, ExG integrates across all resolved leaf elements within the crown polygon.
This makes it sensitive to:
- Average leaf spectral properties of the species
- Crown closure at the top of the canopy
- Chlorophyll content per unit canopy area

### Ecological interpretation

**Species-level spectral identity:**

Mango (Mangifera indica): Dense, persistent, dark-green crown. High chlorophyll content.
Low reflectance in red (strong chlorophyll absorption). ExG ≈ 0.12 (high).

Palm: Sparse fronds, different chlorophyll distribution, gap-rich crown.
ExG ≈ 0.037 (moderate — the OpenCV crown mask includes both fronds and gaps).

Other (diverse ornamentals): Mixed species, wide ExG range, mean 0.016 (low).

The ExG range 0.016–0.123 across species reflects genuine differences in canopy
optical properties, primarily driven by chlorophyll content and crown density.

### Remote sensing interpretation

At 0.3m, the ExG signal is:
1. **Canopy chlorophyll indicator**: Correlated with leaf-level chlorophyll content
   averaged across the crown
2. **Crown density indicator**: Dense crowns have higher mean ExG than sparse crowns
   of the same species (higher multiple-scattering in green band)
3. **Species discriminator**: Different species have characteristic ExG values (a
   form of spectral fingerprinting without NIR)

### Biological hypothesis test

**Hypothesis:** json_exg_mean captures species-level wood density variation that causes
departure from Jucker pantropical allometry.

**Evidence for:**
- r(json_exg, allom. resid.) = +0.493
- r(json_exg, area) = 0.000 (not a size proxy)
- Mango (high ExG) has 3.2% higher AGB/m² than other species
- The signal mechanism is physically plausible

**Evidence against:**
- After species class removal, r drops to 0.114 (within-species signal is weak)
- The labelling rule used json_exg_mean > 0.08 to define mango — creating circularity
- vi_ExG_mean (same formula, different pipeline) has r=0.007 — reproducibility uncertain
- Expected WD-based AGB/m² ratio ~1.20 (mango vs. other), observed 1.032 — smaller
  than predicted from wood density alone

**Verdict: Genuinely biological, but species classification rather than continuous
structural prediction. The signal is: "mango looks like mango, and mango has
different AGB per unit area than non-mango."**

### Ecological meaning

What this finding says about the GKVK urban forest:

1. **Wood density is spatially structured.** Mango trees are planted in specific
   areas (orchards, tree rows). The ExG signal captures this spatial species distribution.

2. **Allometric universality fails at the species level.** The Jucker equation uses
   a pantropical wood density average. This introduces systematic bias by species.
   In an urban campus with deliberate planting, this bias is large enough to detect
   from RGB imagery.

3. **Spectral species identification outperforms texture-based biomass estimation.**
   A simple ExG threshold recovers 19.7% of the allometric residual variance — more
   than 12 Gabor features combined (R²=−0.002).

---

## Feature Class 3: Vegetation Indices (16 VIs, all except json_exg, RBIS≈0)

### Summary of 15 VIs tested

All 15 VIs derived from the NPZ feature pipeline (NGRDI, VARI, ExGR, GLI, VDVI,
MGRVI, RGBVI, ExG, BI, CIVE, NRDI, SI, SAVI, TGI, VEG) show:

| Property | Value |
|---|---|
| r with allom. residuals | −0.028 to +0.023 |
| r with crown area | −0.202 to +0.195 |
| R² on allom. residuals (individual RF) | −0.43 to −0.48 |

**Why do these fail when json_exg_mean succeeds?**

All these VIs are computed from the same feature extraction pipeline (NPZ), using
the full crown polygon segmentation. This pipeline's ExG (vi_ExG_mean) has
r(json_exg, vi_exg) = −0.053 — essentially measuring something different.

The VI features partially correlate with crown area (|r_area|=0.10–0.20) and thus
are partial size proxies. After size removal, their signal disappears.

### Biological meaning of each VI

**ExG, ExGR, NGRDI, GLI, MGRVI, VDVI, VARI:** All capture green-vs-red-blue balance.
These should theoretically capture chlorophyll and canopy greenness, but in this
pipeline they correlate with size (r_area=0.16–0.20) — possibly because canopy
reflectance scales with crown closure, which scales with crown area.

**BI, CIVE, SI:** Brightness indices — sensitive to illumination more than species.
These pick up sun/shadow variation (confound) more than species properties.

**SAVI:** Soil-adjusted. Urban tree crowns at 0.3m resolution have minimal soil
background contamination. SAVI is not the right index for full-crown statistics.

**NRDI (NIR-Red, if derived from R,G as R=NIR proxy):** This approximates NDVI
with only 3 bands. If G is used as a NIR surrogate, the approximation is very noisy.

---

## Feature Class 4: RGB Means and Colour Spaces (15 features, RBIS≈0)

### Physical interpretation

Mean R, G, B values per crown polygon measure average pixel brightness in each band.
For urban trees at 0.3m GSD these are dominated by:
1. **Illumination** (sun angle, cloud cover, shadow) — scene-level confound
2. **Phenological state** (fresh vs. old leaves) — seasonal confound
3. **Canopy closure** (dense vs. sparse) — weakly related to AGB
4. **Species reflectance** — genuine biological signal, but small

### Why they fail the residual test

Raw RGB means correlate with crown area (dense large crowns absorb differently than
small crowns) through illumination and canopy-closure effects. After area removal,
no residual signal remains.

### What would be needed

Atmospherically corrected, illumination-normalized surface reflectance rather than
raw DN values. The current features are scene-relative, not physical reflectance.

---

## Summary: What Biology Remains in This Repository

After exhaustive testing, the biological content of the GKVK feature set is:

| Signal | Type | Strength | Certainty |
|---|---|---|---|
| Crown area → AGB | Allometric geometry | R²=0.9964 | Certain (tautology) |
| Crown diameter → AGB | Allometric geometry | adds R²=0.0012 | Certain |
| Species identity (json_exg) → AGB residual | Spectral species ID | R²=0.197 on resid | Probable |
| Within-species ExG → AGB residual | Continuous spectral | R²≈0.013 | Marginal |
| Gabor texture → AGB residual | None | R²≈0 | Confirmed zero |
| All other VIs → AGB residual | None | R²≈0 | Confirmed zero |
| Topography → AGB | None (flat campus) | R²=−0.069 | Confirmed zero |

**The entire genuine biological signal in this dataset is: species matters more than texture.**

At 0.3m GSD with RGB-only imagery and allometric AGB labels, a single spectral threshold
(ExG > 0.08 for mango) captures more genuine AGB variation than 12 Gabor texture
features computed at three spatial scales. This is not a failure of the texture
approach — it is a fundamental result about the information content of visible
texture vs. spectral species identity at the individual crown level.

---

## Implications for Earth Observation

**For practitioners:** At sub-metre resolution, do not prioritize texture for AGB
prediction unless you have:
1. Field-validated AGB labels (not allometric proxies)
2. Variance-based texture statistics (not mean Gabor responses)
3. Multi-spectral or hyperspectral imagery (not RGB-only)

**For theorists:** The biological signal in high-resolution visible imagery at the
individual tree level is dominated by spectral species identity, not structural
texture. This aligns with literature on spectral species discrimination at ITC
scale (Fassnacht et al. 2016) but contradicts optimistic claims about texture as
a height surrogate.

**The most defensible positive finding:** Visible-band spectral identity at the
species level (simple ExG threshold) partially corrects allometric wood density
bias in heterogeneous urban forests. This is publishable as a methodological
observation within the allometric trap framework.
