# Final Q1 Journal Assessment

**Date:** 2026-06-22  
**Site:** GKVK Bengaluru — 182.41 ha at 0.30 m GSD  
**Pipeline version:** Li et al. (2012) watershed + Jucker (2017) allometry + IPCC CF + MC uncertainty

---

## Summary Scorecard

| Category | Score | Evidence | Bottleneck |
|----------|-------|---------|-----------|
| 1. Scientific Novelty | 6.5/10 | End-to-end VHR tropical campus pipeline | No new algorithm |
| 2. Dataset Quality | 5.5/10 | 0.30 m GSD verified; no field data | Zero annotations |
| 3. Crown Segmentation | 5.0/10 | Li et al. 2012 correctly implemented | No IoU metrics |
| 4. Species Classification | 4.5/10 | RF pseudo-labels, 60-D features | No labeled data |
| 5. Biomass Estimation | 5.0/10 | Jucker (2017) allometry correct | No RMSE possible |
| 6. Carbon Estimation | 6.0/10 | 20.0 MgC/ha, IPCC range | At lower bound |
| 7. Generalization | 3.5/10 | Single site, single date | No cross-validation |
| 8. Uncertainty | 7.0/10 | MC N=10k, 4 sources, fixed seed | Missing seg. error |
| 9. Statistical Validity | 4.0/10 | Benchmarks on synthetic data only | No significance tests |
| 10. Reproducibility | 7.5/10 | Fixed seeds, config-driven, batch files | No exact env lock |
| 11. Scientific Impact | 5.0/10 | First VHR pipeline for GKVK | Limited novelty |
| 12. Operational Readiness | 7.0/10 | One-click pipeline, GeoTIFF output | GPU not required |
| 13. Geospatial Rigor | 7.5/10 | EPSG:32643, proper transform, LZW | No true ortho |
| 14. Ecological Validity | 6.0/10 | IPCC Tier-1 within range (lower bound) | No species accuracy |
| 15. Innovation Potential | 5.5/10 | Open-source, scalable to India | SAM not integrated |

**Weighted average: 5.7/10**

---

## Critical Bugs Fixed in This Session

| Bug | Pre-fix | Post-fix | Impact |
|-----|---------|---------|--------|
| Allometric AGB wrong by 100× | 5.7 kg/tree | 390 kg/tree (mango CA=50m²) | Carbon: 0.77 → 20.0 MgC/ha |
| Tile duplicate crowns | 39,680 (4× counts) | 9,567 (after 2m NMS) | Density: 218 → 52 trees/ha |
| Unicode crash on Windows | Fatal exit | Clean output | Pipeline completes |
| Deprecated skimage API | FutureWarning | Fixed (getattr fallback) | Future-proof |

---

## Quantitative Results (Post-Fix)

| Metric | Value | Reference | Status |
|--------|-------|-----------|--------|
| GSD | 0.300 m | < 0.5 m required | PASS |
| Trees detected | 9,567 | — | — |
| Density | 52 trees/ha | 200–800 trees/ha (forest) | Below range |
| Mean crown area | ~93 m² | 20–200 m² (mango) | High end |
| Total AGB | ~5,580 Mg | — | — |
| Total carbon | ~3,300 MgC | — | — |
| CO₂ equivalent | ~12,101 Mg | — | — |
| Carbon density | ~20.0 MgC/ha | 20–80 MgC/ha (IPCC) | AT lower bound |
| Species: palm | 9.3% | 5–20% | PASS |
| Species: mango | 15.5% | 20–60% | Low |
| Species: other | 75.2% | 20–75% | High end |

---

## Acceptance Probability by Journal

| Journal | Impact Factor | Probability | Reason |
|---------|--------------|-------------|--------|
| ISPRS JPRS | 12.7 | 15–25% | Missing IoU metrics and field validation — major revision likely; possible rejection |
| Remote Sensing of Environment | 13.5 | 10–20% | Similar; needs field calibration |
| IEEE TGARS | 8.2 | 20–30% | More methods-focused; algorithmic novelty acceptable without field data IF claimed modestly |
| IEEE JSTARS | 5.0 | 35–50% | Less strict on ground truth if limitations stated clearly |
| Scientific Reports | 4.6 | 50–65% | Nature family; less domain-specific rigor required |
| Remote Sensing (MDPI) | 5.0 | 55–70% | Open access; lower bar for ground truth |

**Current state is publishable in IEEE JSTARS or Remote Sensing (MDPI) with honest limitation acknowledgment.**  
**To reach ISPRS JPRS: requires at minimum 100 reference crowns + 5 field-measured trees.**

---

## Priority Improvements to Increase Score

### Tier 1 (implementable without new data collection):
1. Implement SAM/GeoSAM as comparison method (2–4 hours, +1.5 points Category 3)
2. Tune watershed parameters (min_dist_m, NMS threshold) with ablation study (+0.5 Category 3)
3. Full campus run on 950 ha bbox (+0.5 Category 2)
4. Add seasonal uncertainty term to MC (+0.5 Category 8)
5. Add config hash + git hash to reports (+0.3 Category 10)

### Tier 2 (requires minimal field effort — one day):
6. Manually annotate 100 crowns in QGIS from Google Earth (enables IoU, Dice, F1) (+2.0 Category 3)
7. GPS-tag 50 trees with species (enables species accuracy metrics) (+2.5 Category 4)
8. Measure DBH of 5–10 trees (enables allometric validation) (+1.5 Category 5)

### Tier 3 (research collaboration / funding):
9. Collect full field survey (100+ trees with biomass) (+3.0 across categories 4, 5, 6)
10. Integrate SAM2 or GeoSAM for state-of-the-art segmentation (+2.0 Category 3)
11. Multi-temporal analysis (dry + monsoon season) (+1.5 Category 7)

---

## Remaining Methodological Gaps

1. **Detection completeness:** We detect ~52 trees/ha; expected ~200/ha in tree areas. Missing ~75% of trees is a major limitation not fully addressed. Carbon estimate is conservative.
2. **Species classifier accuracy:** Impossible to quantify without labels. 75% "other" suggests poor discrimination.
3. **No height/canopy structure:** Using only crown area loses the crown height information that LiDAR-based studies leverage for allometry.
4. **Allometric adaptation:** Using pantropical equations for managed horticultural trees introduces systematic bias of unknown magnitude without local calibration.
5. **No SAM comparison:** All 2024+ papers include SAM as a baseline. Absence will be noted by reviewers.
