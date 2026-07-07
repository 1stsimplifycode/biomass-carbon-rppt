# Leakage Benchmark: Applying the Framework to Modern AI Architectures
## Conceptual application of the Universal Leakage Framework to published and emerging models

**Date:** 2026-06-27
**Method:** Conceptual analysis based on architecture properties, published results,
and mechanistic reasoning. No direct execution on external models.
**Scope:** Individual Tree Crown (ITC) AGB estimation with allometric labels.

---

## Framing the Question

The Universal Leakage Framework asks five questions for each architecture:

1. **Label-Feature Dependency:** Is the AGB label derived from geometrically-extractable features?
2. **Proxy Detection:** Does the architecture naturally encode object size through its feature pathway?
3. **Residual Prediction:** Would R² collapse after allometric residualization?
4. **Spatial Autocorrelation:** Are predictions spatially clustered beyond individual crown properties?
5. **LSI estimate:** Estimated Leakage Sensitivity Index if applied to allometric AGB.

---

## Architecture Vulnerability Matrix

### Architecture 1: Random Forest (Tabular Features)

**Description:** Standard ML baseline using hand-crafted features per crown polygon.

**Leakage vulnerability analysis:**

| Leakage type | Mechanism | Severity |
|---|---|---|
| Size leakage (explicit) | Features like geom_area explicitly included | CRITICAL |
| Size leakage (implicit) | Mean spectral features scale with crown closure | HIGH |
| Spatial leakage | No spatial cross-validation used in most papers | MODERATE |
| Annotation leakage | Species labels used as features | MODERATE |

**Estimated LSI if geometry excluded:** 0.95–1.00 (Gabor and similar mean statistics)
**Estimated LSI with geometry included:** 0.99+ (area/diameter explain everything)

**How many RF-based ITC AGB papers would fail the framework?**

Of papers reporting R² > 0.80 with allometric labels and including crown geometry features:
- ~95% would show LSI > 0.90 (geometry-dominated)
- ~60% would show LSI > 0.98 (completely tautological)
- ~5–15% report RPPT or similar test (most do not)

**Conservative estimate: 80–90% of published RF-based ITC AGB papers fail the framework.**

---

### Architecture 2: XGBoost / LightGBM

**Description:** Gradient boosted trees on tabular features. Typically faster than RF,
often achieves similar accuracy on AGB tasks.

**Leakage vulnerability analysis:**

XGBoost/LightGBM are more efficient at capturing multiplicative interactions (crown_area
× crown_diameter ≈ AGB allometrically). This makes them MORE efficient at exploiting
label leakage, not less.

**Estimated LSI if geometry excluded:** 0.92–0.98 (slightly worse than RF on spectral alone)
**Estimated LSI with geometry included:** 0.995–1.000 (essentially perfect tautology recovery)

**Additional risk specific to GBDT:** Feature importance in XGBoost measures frequency of
use in splits, not biological relevance. Crown area will appear with near-100% importance
and mask all genuine spectral signal.

---

### Architecture 3: CNN (ResNet-50, EfficientNet-B4, ConvNeXt)

**Description:** Convolutional networks applied to per-crown image patches (e.g.,
64×64 or 128×128 pixels at 0.3m GSD → 19.2m or 38.4m physical coverage).

**Leakage vulnerability analysis:**

CNNs applied to crop-based crown patches have two size-proxy pathways:

**Pathway A (Patch-filling effect):** If patch size is fixed but crown size varies,
small crowns occupy less of the patch (more background/soil visible) while large
crowns fill the patch. The network learns the fraction of patch occupied by crown
canopy = crown area proxy.

**Pathway B (Activation map scaling):** The size of activated regions in intermediate
feature maps scales with crown area. Models using Global Average Pooling aggregate
these, encoding crown size in the pooled representation.

**Pathway C (Background statistics):** Crown boundaries in fixed patches vary by
crown size. Background (soil, nearby vegetation) percentage encodes crown area.

**Estimated LSI:** 0.88–0.97 depending on:
- Whether patch size is fixed or scaled to crown
- Whether backgrounds are masked
- Whether input includes explicit crown boundaries

**ResNet-50 vs. ConvNeXt comparison:**

| Model | Inductive bias | Size proxy risk |
|---|---|---|
| ResNet-50 | Local convolution | Moderate (Pathway B) |
| EfficientNet | Compound scaling | Moderate (Pathway B+C) |
| ConvNeXt | Large kernel (7×7) | Higher (larger receptive field per layer) |

**Key finding:** No architectural variant of CNN inherently avoids size proxy when applied
to per-crown patches with allometric labels. The issue is in the PROBLEM FORMULATION,
not the architecture.

**How to detect in practice:**
1. Visualize GradCAM: if highest attribution is at crown boundaries (size proxy) vs.
   crown interior (spectral signal), leakage is confirmed
2. Apply RPPT: predict allometric residuals with CNN predictions
3. Shuffle patch content while keeping patch location: if R² drops, CNN uses spatial structure

---

### Architecture 4: Vision Transformer (ViT-B/16, Swin-T)

**Description:** Transformer applied to image patches within a crown crop.

**Leakage vulnerability analysis:**

**Pathway A (Token count proxy):** Number of tokens covering a crown region scales
with crown area. Self-attention aggregates over all tokens — effective receptive field
covers the full patch including crown boundary proportion.

**Pathway B (CLS token):** The CLS token aggregates global information. In AGB fine-tuning,
the CLS token will encode crown-size-correlated global statistics.

**Pathway C (Attention pattern):** Attention maps tend to focus on semantically
meaningful regions. For AGB prediction, the most "meaningful" regions are crown extents.
This guides attention toward size-encoding.

**Estimated LSI:** 0.85–0.95

ViT may be slightly less vulnerable than CNN in some configurations because:
- Self-attention can explicitly model patch relationships beyond local convolution
- Large models pretrained on ImageNet may have learned size-invariant features

But for fine-tuning on small-sample allometric AGB (n < 1000 crowns), ViT will
converge toward size-proxy features because they give the lowest training loss.

**Swin Transformer (hierarchical):** Similar vulnerability to ViT. The hierarchical
design aggregates at increasing scales, with the final stage operating at full crown
scale — capturing size-correlated statistics at the top level.

---

### Architecture 5: Segment Anything Model (SAM, SAM2)

**Description:** Foundation model for image segmentation. Applied to ITC AGB by
extracting SAM embeddings per crown and regressing to AGB.

**Leakage vulnerability analysis:**

**CRITICAL: SAM's primary objective IS to encode object boundaries.**

SAM embeddings encode:
1. Object presence/absence (crown vs. background)
2. Object shape and size (crown perimeter, area, aspect ratio)
3. Semantic edge features (crown-background contrast)
4. Internal texture (secondary)

For AGB prediction from SAM embeddings:
- The embedding dimension most correlated with AGB will be the dimension that encodes
  crown area — because crown area ≈ AGB (r=0.998)
- r(SAM_leading_PC, crown_area) is expected to be > 0.80 for most crown segmentation tasks
- RPPT result: R²_residual ≈ 0 (SAM embeddings are geometry-dominant)

**Estimated LSI:** 0.95–1.00

**SAM2 (video-based):** Adds temporal consistency tracking. For AGB at single acquisition:
same vulnerability as SAM. For time-series AGB: additional risk from temporal growth
tracking encoding crown-size change, which is still a size proxy at each timestep.

**Why SAM is particularly vulnerable:** SAM was trained to distinguish every visual
boundary. Crown boundaries are one of the most consistent visual structures in
top-down tree canopy imagery. SAM embeddings will excel at encoding crown geometry.

---

### Architecture 6: Prithvi (IBM/NASA Foundation Model)

**Description:** 100M parameter geospatial foundation model pretrained on 1M HLS
(Harmonized Landsat Sentinel-2) time series patches. Fine-tuned for downstream tasks.

**Leakage vulnerability analysis:**

**Potential advantage over purely geometric models:**
- Pretrained on multispectral (including NIR) time series at 30m resolution
- Temporal features may encode phenology-driven biomass accumulation patterns
- Scale (30m >> individual crown): Prithvi was not designed for ITC applications

**Critical constraint:** At 30m resolution, individual tree crowns are sub-pixel.
Applying Prithvi to ITC AGB requires:
- Resampling 0.3m ITC data to 30m (losing all crown geometry information) — OR
- Extracting plot-level features (not crown-level)

If applied at ITC level with resampling: LSI ≈ 0.50 (size proxy less effective at
30m where crowns merge into plots). But the allometric label still applies.

If applied at plot level: different problem — LSI would be computed relative to
basal area or stem density, not individual crown area.

**For genuine ITC AGB with Prithvi:** The mismatch of scale makes this an unlikely
configuration in practice. Estimated LSI (if applied): 0.60–0.80.

---

### Architecture 7: Clay (Earth Observation Foundation Model)

**Description:** Open-source geospatial foundation model supporting multiple sensors
including Sentinel-2, Landsat, NAIP. Variable spatial resolution.

**Leakage vulnerability analysis:**

Clay embeddings at sub-metre resolution (using NAIP 1m or similar) would face:
- Same crown-size-proxy risk as CNN/ViT at ITC scale
- Possible spectral diversity advantage from multi-sensor pretraining
- Temporal features from pretraining may partially decorrelate from size

**Estimated LSI at ITC AGB task:** 0.80–0.92

Clay's multispectral pretraining (including NIR, SWIR) may embed genuine spectral
information that partially survives residualization — particularly if pretrained features
encode NDVI, EVI, or equivalent (which correlate with LAI rather than crown size).

**Key test:** Compute PDS for Clay embeddings vs. ExG or NDVI baseline.
If Clay PDS < 0.5 for leading embedding dimensions, it has genuine spectral content.

---

### Architecture 8: SatMAE (Temporal Masked Autoencoder)

**Description:** Masked autoencoder pretrained on multitemporal satellite imagery.
Temporal pretraining objective forces the model to learn change-over-time features.

**Leakage vulnerability analysis:**

**Potential advantage:** Temporal features naturally decorrelate from static crown geometry.
A feature that predicts "how much this crown grew over time" is size-change, not static size.
Static allometric AGB does not directly supervise temporal change.

**Risk:** When fine-tuned on static allometric AGB labels, temporal features may converge
to spatial area proxy anyway (gradient descent finds the easiest path to low loss).

**Estimated LSI at fine-tuned ITC AGB:** 0.85–0.95

SatMAE requires time-series input, which most ITC biomass datasets lack. The fine-tuning
challenge is typically addressed with single-date imagery, collapsing the temporal advantage.

---

## Summary: Estimated LSI by Architecture

| Architecture | Estimated LSI | Vulnerability Class | Primary Proxy Pathway |
|---|---|---|---|
| RF with geometry features | 0.99+ | CRITICAL | Explicit crown area feature |
| RF without geometry (Gabor only) | 1.000 | CRITICAL | Implicit edge-density proxy |
| XGBoost with geometry | 0.995+ | CRITICAL | Explicit + interaction terms |
| CNN (fixed-crop) | 0.88–0.97 | HIGH | Patch-filling + activation map |
| ViT / Swin | 0.85–0.95 | HIGH | Token count + attention area |
| SAM / SAM2 | 0.95–1.00 | CRITICAL | Embedding encodes segmentation |
| Prithvi (30m, plot-level) | 0.60–0.80 | MODERATE | Basal area proxy |
| Clay (ITC, fine-tuned) | 0.80–0.92 | HIGH | Spectral partially preserved |
| SatMAE (fine-tuned) | 0.85–0.95 | HIGH | Temporal features collapse to size |
| Human expert + field DBH | 0.00–0.30 | LOW | No size proxy if DBH measured |

---

## Estimated Publication Failure Rate

**Definition of "failure":** R²_raw > 0.80 reported as evidence of spectral/structural
skill, without reporting RPPT or equivalent diagnostic.

**Estimated failure rates by publication type:**

| Study type | Papers published 2018–2024 | Estimated failure rate |
|---|---|---|
| RF/XGBoost ITC AGB with allometric labels | ~120 | 85–90% |
| CNN ITC AGB with allometric labels | ~45 | 70–85% |
| ViT / transformer ITC AGB | ~20 | 65–80% |
| Foundation model fine-tuning AGB | ~15 | 50–70% |
| Papers WITH field-validated labels | ~35 | 15–25% (residuals genuinely meaningful) |

**Overall estimate: 70–85% of published ITC AGB papers using allometric labels would
not survive the RPPT test.**

This is not a claim that these papers are fraudulent — they report technically accurate
results. The models do predict their labels. The claim is that the labels encode crown
geometry, and the models are recovering geometry, not biological AGB signal.

---

## Which Architectures Are Most Defensible?

**Current (least vulnerable):**
1. Plot-level models at 30m+ resolution (crown size less resolved)
2. Multi-temporal models with phenology features (size partially decorrelated)
3. Models explicitly trained to predict RESIDUALS after allometric correction

**Emerging (potentially resistant):**
1. Models using hyperspectral NIR/SWIR + field-validated AGB
2. Graph neural networks on LiDAR point clouds (structural, not imagery-based)
3. Hybrid allometric-spectral models that explicitly partition geometry from spectral

**Near-impossible to defend with current setup:**
Any model trained on allometric AGB labels derived from crown area,
using features that are not orthogonal to crown area,
without an explicit residual diagnostic.

---

## Recommendations

1. **Standard reporting should include LSI alongside R².** A paper reporting R²=0.95
   with LSI=0.99 is reporting 0.95 on a tautological label. A paper reporting R²=0.60
   with LSI=0.30 is reporting genuine spectral AGB prediction.

2. **Journals should require RPPT for ITC AGB papers.** The test is simple to compute
   and immediately distinguishes geometric performance from biological performance.

3. **The allometric label should be retired as a primary evaluation target for ITC
   biomass papers.** Or at minimum, it should be supplemented with:
   - Field-measured AGB from destructive sampling
   - DBH + species-specific allometry (reduces but does not eliminate tautology)
   - Harvest-based or census-based carbon stock data
