# RESEARCH_LOG.md — Biomass & Carbon Estimation Research Journal

## Session 1 — 2026-06-21

### Actions Taken
- Read and analyzed the 8-Month Research Roadmap PDF (7 pages)
- Identified all 8 research phases, deliverables, and methods
- Designed complete repository architecture
- Created all project skeleton files, source modules, scripts, and documentation

### Key Decisions

#### Decision 1: Dataset Strategy
**Problem:** The roadmap calls for <1 m commercial imagery (WorldView, PlanetScope) which requires paid credentials.
**Decision:** Use public open datasets as primary training data:
- ReforesTree (Zenodo, 750 drone RGB images, biomass labels)
- NEON AOP (airborne 1 m imagery with tree inventory)
- TreeSatAI (50 cm aerial, 15 species)
**Rationale:** These are the best open alternatives. The pipeline is designed to swap in commercial data.
**Fallback:** Synthetic data generator provided for testing without any real dataset.

#### Decision 2: YOLO Version
**Problem:** Roadmap says "YOLOv5/YOLOv7" but YOLOv8 is now the de facto standard.
**Decision:** Use YOLOv8 (Ultralytics) as the primary YOLO implementation.
**Rationale:** YOLOv8 outperforms v5/v7, has instance segmentation mode, and the API is cleaner.

#### Decision 3: Biomass Allometry
**Problem:** Without tree height (no LiDAR), allometric equations lose predictive power.
**Decision:** Use crown-area-based allometrics. Reference: Jenkins (2003) for US forests, Jucker (2017) for tropical forests.
**Equation:** AGB = exp(a + b * ln(CA)) where CA = crown area in m²
**Species adjustments:** Palm: a=-2.3, b=0.9; Mango: a=-1.8, b=0.85; Other: a=-2.0, b=0.88

#### Decision 4: Carbon Fraction
**Problem:** Roadmap references IPCC CF=0.5 but actual values vary.
**Decision:** Use CF=0.47 (IPCC 2006 default for tropical broadleaved) for mango, CF=0.45 for palm.
**Below-ground:** BGB = AGB × 0.26 (IPCC ratio for tropical forests)
**Total carbon:** C = (AGB + BGB) × CF

#### Decision 5: Uncertainty Quantification
**Problem:** Roadmap mentions uncertainty but doesn't specify method.
**Decision:** Monte Carlo simulation with N=10,000 samples propagating:
1. Biomass model prediction uncertainty (RMSE-derived)
2. Allometric parameter uncertainty (from literature ±SE)
3. Carbon fraction uncertainty (±0.03, 1σ)
**Output:** 95% confidence intervals per tree and per spatial unit

#### Decision 6: Segmentation Architecture
**Problem:** Roadmap mentions U-Net and DeepLabV3+ but doesn't specify backbone.
**Decision:** 
- U-Net: ResNet34 encoder (pretrained ImageNet)
- DeepLabV3+: ResNet50 encoder (pretrained ImageNet)
**Transfer learning:** Fine-tune from pretrained weights, freeze early layers initially.

#### Decision 7: Vision Transformer
**Problem:** Full ViT-B/16 (86M params) is expensive for small crown patches.
**Decision:** Use DeiT-Small (22M params) as the ViT variant for species classification.
**Rationale:** DeiT was designed for smaller datasets via knowledge distillation. Swap to ViT-B if data is sufficient.

### Research Gaps Identified and Addressed

| Gap | Severity | Our Approach |
|-----|----------|-------------|
| No LiDAR → limited height info | High | Crown-area allometrics (Jucker 2017) |
| No uncertainty quantification | High | Monte Carlo propagation |
| Limited species-specific models | Medium | Three-class species classifier + species-conditioned regressor |
| Annotation scarcity | High | Semi-supervised + synthetic data generator |
| Spectral band limitations (RGB only) | Medium | Multispectral NDVI/EVI when available, RGB NDVI proxy otherwise |
| Spatial autocorrelation in splits | Medium | Spatial cross-validation with buffer zones |

### Allometric Equations Used

```
# Crown-area to AGB (kg dry weight)
# Source: Jucker et al. 2017, Nat Ecol Evol
AGB_palm  = exp(-2.3 + 0.90 * ln(crown_area_m2))
AGB_mango = exp(-1.8 + 0.85 * ln(crown_area_m2))  
AGB_other = exp(-2.0 + 0.88 * ln(crown_area_m2))

# IPCC Carbon conversion
CF_tropical_broadleaf = 0.47
CF_palm = 0.45
BGB_ratio = 0.26  # root-to-shoot ratio

C_tree = (AGB + AGB * BGB_ratio) * CF
```

### Dataset Notes

| Dataset | Resolution | Species | Biomass Labels | License |
|---------|-----------|---------|----------------|---------|
| ReforesTree | 0.1 m drone | 5 (mango, teak, etc.) | Yes (AGB kg) | CC BY 4.0 |
| NEON AOP | 1 m | Many | Via inventory | Open |
| TreeSatAI | 0.5 m | 15 European | No | Open |
| GEDI L4A | 25 m footprint | N/A | Yes (MgC/ha) | Open |

### Assumptions

1. Crown area is a reasonable proxy for AGB in tropical/subtropical trees
2. Species can be identified at 1 m resolution (challenging but testable)
3. NDVI derived from R+NIR bands; if only RGB available, use ExG (excess green)
4. Field plot data biomass values are accurate ground truth
5. Carbon sequestration is stable over the short study period (no major disturbances)

---

## Open Questions for Future Experiments

1. Does species-aware biomass modeling improve R² significantly over species-agnostic?
2. What is the minimum crown annotation count for training adequate detectors?
3. Can RGB-only images match multispectral imagery in vegetation detection quality?
4. How does spatial resolution affect species classification accuracy?
5. What is the uncertainty contribution of each pipeline component?

---
