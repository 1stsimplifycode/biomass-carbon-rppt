# Cross-Dataset Validation Thought Experiment
## Would the framework detect proxy learning across different datasets, sensors, and ecosystems?

**Date:** 2026-06-27
**Method:** Structured reasoning from first principles for each scenario.
**Honesty standard:** Where the framework would FAIL, state so explicitly.

---

## Framework Core Claim

The framework claims that in any dataset where:
(a) AGB labels are derived from crown area/diameter via allometric equations, AND
(b) Features are computed as per-crown polygon means (geometry or spectral),

then: r(label, crown_area) will be high, and feature-level RPPT will reveal
size proxy behavior (LSI → 1) or genuine biological signal (RBIS > 0).

This claim must be tested against nine dataset types.

---

## Dataset 1: LiDAR-Based Biomass (Point Cloud)

### Description

AGB estimated from: 3D point cloud → crown volume estimation → allometric equation
using crown volume and/or height. Examples: Ferraz et al. 2016, Dalponte et al. 2016.

Common allometric models at ITC level use:
- Height (from LiDAR CHM) as primary predictor
- Crown projected area as secondary predictor
- DBH estimated from height-DBH relationships

### Framework Application

**LFDT:** r(label, crown_area) depends on the specific equation:
- Jucker with LiDAR crown area+diameter: same as GKVK, R²_allom ≈ 0.99+
- Chave with LiDAR height + field DBH: r(label, crown_area) ≈ 0.80–0.90

**Dominant variable changes:** Height (from CHM) becomes an additional or primary dominant variable.

**RPPT modification needed:** Residualize on BOTH area AND height, not just area.

**Modified LFDT:** R² (area + height → AGB) would be computed. For many LiDAR-based
allometric equations, this would give R² = 0.96–0.998.

**What the framework finds:**

Features computed from LiDAR point clouds:
- Mean height, crown volume, vertical structure metrics (CV features)
- These would show high PDS against (area + height) as dominant variables
- Return-density features (pulse density per crown area) might be genuine

For spectral features co-registered with LiDAR:
- Gabor on LiDAR intensity or spectral imagery: same proxy mechanism
- NIR reflectance from ALS: might carry genuine signal (leaf biochemistry)

**Verdict: Framework APPLIES with modification.** The RPPT must residualize on
all dominant variables (area + height for LiDAR-allometric). If this is done,
the framework correctly identifies which features carry genuine signal beyond
the combined geometric label.

**Framework reliability: HIGH (modification needed but straightforward).**

---

## Dataset 2: UAV RGB Datasets (General, Beyond GKVK)

### Description

Pan-tropical or temperate UAV surveys at 0.1–0.5m GSD. Datasets from:
- NEON (US forests at ~10cm GSD)
- Dalponte et al. (Alpine forests)
- Brazilian Amazon UAV surveys

### Framework Application

**The Gabor proxy mechanism is universal for any RGB UAV ITC dataset using Jucker or
Larjavaara allometry.** The boundary-edge-density effect operates at any GSD because
it depends on the ratio of crown radius to kernel size, not on absolute scale.

For NEON data (10cm GSD, deciduous forests):
- Crowns are larger in pixels (a 5m radius crown = 50px)
- Gabor kernels at "21px" = 2.1m (vs. 6.3m at GKVK 0.3m GSD) — finer-scale texture
- The proxy mechanism still operates through edge-pixel fraction
- r(Gabor_21px, area) might be lower at 10cm GSD (larger crowns → less edge fraction at same pixel kernel)
  but still substantially correlated

**Expected LSI across UAV RGB ITC datasets:** 0.90–1.00 for Gabor/texture features.
The specific value depends on GSD and crown size distribution.

**What would be different from GKVK:**
- Forest structure: deciduous canopy with more irregular crown shapes → slightly more texture-AGB independence
- Crown delineation: worse quality → lower r_allom, lower statistical power
- Species composition: more variable → possibly higher RBIS for spectral features

**Verdict: Framework APPLIES directly. Results would be quantitatively different
(LSI = 0.90–1.00 rather than exactly 1.000) but qualitatively identical.**

**Framework reliability: VERY HIGH for UAV RGB.**

---

## Dataset 3: UAV Multispectral (RGB + NIR + RedEdge)

### Description

5-band UAV data (e.g., Parrot Sequoia, MicaSense RedEdge-MX). Adds NIR (840nm)
and RedEdge (720nm) to standard RGB.

### Framework Application

**LFDT:** Label-area dependency same as RGB case (allometric equation unchanged).

**Feature changes:**

NDVI = (NIR - R) / (NIR + R):
- Correlates with LAI (physiological relationship)
- LAI correlates with crown closure which correlates with crown area
- Expected r(NDVI, area) ≈ 0.25–0.45 in forest settings
- Expected PDS ≈ 0.15–0.30 (partial proxy — genuine NIR signal mixed with size)

RedEdge (720nm) indices (NDRE, CIre):
- More sensitive to chlorophyll content than NDVI
- Lower r(NDRE, area) expected ≈ 0.15–0.35
- Expected PDS ≈ 0.10–0.25 (predominantly genuine signal)

RBIS for NIR features: Expected 0.02–0.10 (small but non-zero genuine signal)

**Key finding for multispectral:** The framework would show LSI = 0.6–0.8 for
multispectral models — substantially lower than RGB (LSI=0.99). This is CORRECT:
multispectral models have genuine spectral content, though still substantially
contaminated by size proxy.

**The framework's multispectral conclusion: "40–50% of multispectral model performance
is size-proxy; 50–60% is genuine spectral AGB signal. Specifically, NIR and RedEdge
indices carry genuine signal (RBIS=0.02–0.10); Gabor and RGB-based texture remain proxies."**

This is a STRONGER positive result than GKVK — the framework reveals where multispectral
adds genuine value over RGB-only.

**Verdict: Framework APPLIES and gives informative results. The multispectral case
is where the framework's value is highest for practitioners.**

**Framework reliability: VERY HIGH for UAV multispectral.**

---

## Dataset 4: Sentinel-2 Plot Biomass (30m pixels)

### Description

Sentinel-2 at 10m resolution (resampled or native), with AGB estimated per 0.25-ha or 1-ha
plot from field inventory data or allometric models of plot-level stems.

### Framework Application

**Critical difference: Scale mismatch.**

At 30m plots:
- Individual crowns are NOT resolved (diameter 5–20m << 30m pixel)
- "Crown area" is not measurable from imagery
- The dominant variable is NOT crown area but PLOT-LEVEL CANOPY COVER FRACTION

**LFDT modification needed:** r(plot_AGB, canopy_cover) computed instead of r(AGB, crown_area).

**Does the framework apply?**

Yes, but with significant modifications:
- Dominant variable: canopy cover fraction (measurable from Sentinel-2 spectral data)
- RPPT: residualize on canopy cover, then test if remaining features predict residual AGB
- The "proxy" in plot-level biomass: any spectral feature correlated with canopy cover

**Example:** NDVI at plot level correlates with canopy cover → plot AGB allometric labels.
RPPT would show: does NDVI predict beyond canopy cover? Probably yes, weakly (wood density
variation at plot level is real). Does EVI add beyond NDVI? Probably yes (different
sensitivity range). Does SAR backscatter add beyond optical? Yes, for dense stands.

**Framework reliability at Sentinel-2 plot level: MODERATE.**
The concept applies but requires complete reformulation of the dominant variable. The
boundary-edge-density Gabor mechanism is irrelevant at plot scale (individual crowns
not resolved). A different proxy mechanism dominates: canopy cover fraction.

**Verdict: Framework REQUIRES MAJOR ADAPTATION for plot-level remote sensing.
Cannot be applied directly. This limits the claimed scope.**

---

## Dataset 5: Tropical Forests (High Diversity, Sub-Metre UAV)

### Description

Species-rich tropical forests: Amazon, Congo, Southeast Asia. Sub-metre UAV imagery.
AGB estimated from: field DBH + height measurements + species-specific allometry or Chave et al.

### Framework Application

**Advantages at tropical forests:**
1. High species richness (WD variation: 0.2–1.0 g/cm³) → larger allometric residuals
2. More genuine spectral species signal possible (NIR + visible differences among species)
3. Field-measured DBH reduces tautology (if available)

**Complications:**
1. Crown delineation quality is substantially worse (overlapping canopies, multi-layer structure)
2. Background contamination: understory visible through canopy gaps
3. r(label, crown_area) lower if Chave equation with field DBH: maybe 0.80–0.90 (vs. 0.9976 for Jucker)
4. Higher genuine biological signal: RBIS might be 0.05–0.20 for NIR features

**RPPT result prediction:**
- Gabor: LSI = 0.85–0.97 (lower than GKVK's 1.000, but still high proxy content)
- NIR/RedEdge: LSI = 0.4–0.7 (meaningful genuine signal)
- Species identity (if spectral discriminant available): RBIS = 0.10–0.30

**Framework's most powerful application: Tropical forests with mixed allometric labels.**

If a researcher uses Jucker (area-only) on diverse tropical forest and reports
R²=0.85 from a CNN, the framework would show LSI ≈ 0.92 (mostly proxy) — despite
the model appearing to "work well." This is exactly the situation where the framework
provides the most value.

**Verdict: Framework APPLIES with high value. Results would be noisier but the proxy
detection mechanism is valid. The tropical forest case is the MOST IMPORTANT application.**

**Framework reliability: HIGH for tropical forests (slight adaptation for dominant variable).**

---

## Dataset 6: Temperate Forests

### Description

Temperate deciduous or coniferous forests. European or North American UAV studies.
Strong seasonal signal (deciduous: bare, leaf-flush, mature, senescent canopy).

### Framework Application

**Key complication: Phenological spectral leakage.**

At GKVK (tropical), canopy is effectively evergreen. Spectral features represent
a stable species/density signal.

In temperate deciduous forests:
- Spectral reflectance changes dramatically across growing season
- ExG, NDVI, any green-sensitive index shifts by 0.3–0.5 NDVI units between April and September
- A feature acquired in May (full leaf-out) encodes different information than August acquisition

This means: spectral features in temperate systems have strong TEMPORAL confounds
that the framework cannot separate from genuine biological signal.

**Effect on RPPT:** If acquisition date varies across crowns (unlikely within one flight
but possible in multi-date studies), spectral residuals encode phenology, not biology.

**RBIS for temperate spectral features:** May appear non-zero but driven by acquisition
timing, not genuine AGB signal.

**Framework modification needed:** Phenological normalization (base-period correction)
before RPPT in temperate systems.

**Verdict: Framework APPLIES but phenological correction is mandatory for temperate
forest spectral features. Without this correction, false positive RBIS values are possible.**

**Framework reliability: MODERATE for temperate forests. Adaptation required.**

---

## Dataset 7: Agroforestry

### Description

Trees interspersed in agricultural landscapes. Examples: cocoa-shade systems,
coffee-shade systems, multistrata agroforests in Ethiopia or Indonesia.

### Framework Application

Agroforestry combines:
- High-diversity tree composition (genuine WD variation → larger RBIS possible)
- Regular agricultural matrix (clean crown delineation possible)
- Known species composition (species labels available for RPPT interpretation)
- Multi-date imagery possible (monitoring carbon sequestration over time)

**LFDT at agroforestry site:** r(AGB, crown_area) depends on allometric equation used.
For cocoa-shade trees (e.g., Erythrina, Gliricidia): Jucker-type → R²_allom ≈ 0.97–0.99.

**Framework application:** Most similar to GKVK urban forest scenario. Species composition
is known, deliberate, and spatially structured (similar to mango orchard effect).

**Prediction:** Framework would show LSI = 0.90–0.98 for Gabor. RBIS for species-
discriminating spectral features: 0.10–0.25. The orchard-clustering spatial autocorrelation
concern applies equally here.

**Verdict: Framework APPLIES directly. Agroforestry is the second-closest analog to GKVK.**

**Framework reliability: HIGH for agroforestry.**

---

## Dataset 8: Orchards

### Description

Commercial orchards: mango, apple, olive, citrus, walnut. Single-species plots.
UAV RGB or multispectral at sub-metre GSD.

### Key Property

Single-species orchards have UNIFORM SPECIES COMPOSITION within a plot. This means:
- json_exg_mean type finding would NOT exist (no species discrimination needed)
- All crowns same species → same WD → no residual WD variation

**RPPT result prediction:**
- Gabor: LSI ≈ 1.000 (same proxy mechanism as GKVK mango)
- Spectral features: RBIS ≈ 0 (no species variation to discriminate)
- Genuine signal: possibly within-tree health variation (stressed vs. healthy trees differ in NDVI/NDRE)

**Framework's conclusion at orchards:** Allometric tautology fully applies; no spectral feature
carries genuine AGB signal for single-species orchards with allometric labels. UNLESS the target
is tree HEALTH (not AGB), which is a different regression problem.

This is a predictable and correct result. Single-species orchards are the purest
demonstration of the tautology — if all trees are the same species and WD is uniform,
all remaining AGB variation IS crown geometry variation.

**Verdict: Framework APPLIES and gives the cleanest possible result. Orchards are the
ideal empirical test case for demonstrating the core claim.**

**Framework reliability: VERY HIGH for orchards.**

---

## Dataset 9: Mangroves

### Description

Coastal mangrove forests (Rhizophora, Avicennia, Bruguiera species). Sub-metre UAV
imagery or metre-scale satellite (WorldView, Planet).

### Key Properties

Mangroves have:
- Prop roots visible at sub-metre (Rhizophora): pneumatophore density correlates with AGB
- Low species diversity within a patch (often monospecific)
- Complex 3D structure not well-captured by crown area alone
- AGB allometry: typically uses stem DBH + height, not crown area (mangrove allometry is species-specific)

### Framework Application

**LFDT:** If mangrove AGB uses stem-based allometry (DBH primarily):
- r(AGB, crown_area_from_imagery) would be LOWER than Jucker-based estimate (0.70–0.85)
- The tautology is less severe

**Feature specific considerations:**
- Crown area less defined (overlapping prop roots → fuzzy boundaries)
- Texture features at 0.3m might capture prop root density → genuine structural signal!
- At Rhizophora sites: aerial root density correlates with age and AGB independently of crown area

**This is the scenario where the framework might FAIL TO DETECT GENUINE TEXTURE SIGNAL:**
If Gabor features capture prop root density patterns (a genuine structural correlate of AGB
not mediated by crown area), then:
- r(Gabor_3px, area) might be LOW (prop roots are independent of crown area)
- r(Gabor_3px, AGB_resid) might be HIGH (prop root density → AGB beyond crown size)
- Framework would correctly show RBIS > 0 for fine-scale Gabor — a genuine finding

But: if crown polygons include prop roots in their area measurement, the proxy mechanism
could re-emerge. The specific measurement setup determines the result.

**Verdict: Framework APPLIES but requires careful consideration of what "crown area"
means in mangrove systems. May reveal genuine fine-scale texture signal (prop root density)
not present at GKVK. This would be the first case where Gabor survives RPPT.**

**Framework reliability: MODERATE for mangroves. High uncertainty due to unique structure.**

---

## Summary: Cross-Dataset Applicability

| Dataset | Framework applies? | Reliability | Adaptation needed | Expected LSI |
|---|---|---|---|---|
| LiDAR-based AGB | YES | HIGH | Add height as dominant variable | 0.90–0.99 |
| UAV RGB (general) | YES | VERY HIGH | None | 0.90–1.00 |
| UAV multispectral | YES | VERY HIGH | None | 0.60–0.85 |
| Sentinel-2 plot | PARTIAL | MODERATE | Complete reformulation needed | N/A (different dominant var) |
| Tropical forests | YES | HIGH | None for Jucker; adapt for Chave+field | 0.80–0.97 |
| Temperate forests | YES | MODERATE | Phenological normalization required | 0.75–0.95 |
| Agroforestry | YES | HIGH | None | 0.88–0.98 |
| Orchards | YES | VERY HIGH | None | 0.95–1.00 |
| Mangroves | UNCERTAIN | MODERATE | Mangrove-specific allometry needed | 0.50–0.90 |

---

## Critical Conclusion

The framework is NOT universal in its current form.

It is valid for:
- ITC-scale (individual tree crown) measurements
- Allometric labels derived primarily from crown area and/or diameter
- Allometric equations of the Jucker or similar (not Chave with independent field DBH)
- Any spectral or texture features computed as per-crown polygon statistics

It requires adaptation for:
- Plot-level biomass (different dominant variable)
- Systems with field-measured independent DBH/height (Chave equation)
- Phenologically variable temperate forests (temporal normalization needed)
- Mangroves (unique structure, different allometry)

It cannot claim:
- Empirical validation for deep learning architectures (theoretical only)
- Applicability to non-biomass regression problems without additional derivation
- That 70–85% of published papers fail the framework without a systematic audit

**The defensible scope is: "ITC AGB models using imagery-derived allometric labels,
validated empirically on RF/Ridge, with well-reasoned extension hypotheses."**

This scope is still scientifically important. It covers the majority of UAV biomass
papers published since 2015 and represents a growing body of work in the Earth
observation community.
