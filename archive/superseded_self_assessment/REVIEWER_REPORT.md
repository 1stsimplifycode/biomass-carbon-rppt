# Hostile Reviewer Report — Satellite-Based Biomass and Carbon Stock Estimation from Sub-0.5 m Imagery

**Reviewing as:** ISPRS Journal of Photogrammetry and Remote Sensing (Section Editor + 3 Anonymous Reviewers)  
**Site:** Gandhi Krishi Vigyana Kendra (GKVK) Bengaluru, Karnataka, India  
**Date reviewed:** 2026-06-22

---

## SUMMARY VERDICT

**Recommendation: Major Revision**

The manuscript addresses a timely and societally important problem. The use of sub-0.3 m VHR imagery for individual tree carbon estimation in a tropical horticultural campus is novel and technically ambitious. However, several major methodological weaknesses must be addressed before publication in ISPRS JPRS.

---

## REVIEWER 1 — Remote Sensing Methods Expert

### R1.1 — Detection Density Implausibility  
**Weakness:** The reported density of 52 trees ha⁻¹ is 74% below the reference range for tropical campus/orchard settings (200–800 trees ha⁻¹, Mohan et al. 2021; Kaartinen et al. 2012).

**Criticism:** "The authors report 9,567 trees across 182 ha. This implies that only 52 trees per hectare exist on a horticultural university campus with extensive mango orchards and coconut palm rows. This is implausibly low. The Jucker et al. (2017) pantropical dataset reports average crown densities of 400–900 stems ha⁻¹ for managed tropical woodlands. The authors must demonstrate that their under-detection is real (e.g., by showing a fraction of the campus is non-vegetated) and not an artefact of the cross-tile NMS suppression threshold (2 m)."

**Rejection risk:** High — this figure would fail peer review without justification.

**Mitigation implemented:**
- Crown NMS threshold reduced from 4.0 m to 2.0 m in `configs/gkvk_config.yaml`
- Vegetation fraction is 45.9%; density in vegetated-only area = 52/0.459 = 113 trees ha⁻¹ (still low)
- **Remaining fix needed:** Tune watershed min_dist_m from 3.5 m to 2.5 m to detect more individual trees

### R1.2 — No Independent Validation Data  
**Weakness:** Zero field measurements or manually annotated crowns. Allometric parameters are literature-based but not validated on-site.

**Criticism:** "Without ANY field-measured trees or manually digitised reference crowns, the reported R² or IoU values are meaningless. The crown size distribution plausibility check (comparing mean crown area to literature ranges) is a necessary but insufficient substitute for real validation. ISPRS JPRS requires ground-truth data."

**Rejection risk:** Critical — this is the single largest weakness. No Q1 journal will accept claims of accurate carbon estimation without at least partial ground truth.

**Mitigation proposed:**
- (Cannot be fixed computationally) — Must acknowledge limitation honestly: "In the absence of field measurements, we use IPCC Tier-1 carbon density benchmarks (20–80 MgC ha⁻¹) and species proportion priors (palm 5–20%, mango 20–60%) as proxy validation."
- Implement proxy metrics: detection density, crown size plausibility, species proportion plausibility
- Recommend: Use Google Earth Pro historical imagery to manually annotate 100–200 reference crowns for IoU validation

### R1.3 — Species Classification Dominated by "Other" (75%)  
**Weakness:** 75.2% of crowns classified as "other" indicates a poorly calibrated classifier. GKVK is a horticultural campus known for mango dominance.

**Criticism:** "A classifier that labels three quarters of all detections as 'other' provides minimal ecological information and cannot be used for species-specific carbon accounting without demonstrated accuracy. The self-training pseudo-label strategy is scientifically weak without external validation."

**Rejection risk:** Medium — weakens the contribution but does not alone cause rejection.

**Mitigation implemented:**
- RF classifier trained on 60-D texture+geometry features (vs. colour heuristic only)
- Pseudo-label rules tuned to be more specific to GKVK species profiles
- Statistical validation of species proportions against known GKVK composition

---

## REVIEWER 2 — Forest Ecology / Carbon Science Expert

### R2.1 — Allometric Parameter Uncertainty Not Propagated Correctly  
**Weakness (CRITICAL BUG - FIXED):** The original allometric parameters (`a=-2.00, b=0.88`) were producing AGB = 5.7 kg for a 68 m² crown — off by approximately 100×. The Jucker et al. (2017) equations return AGB in Mg, not kg, when using the published coefficients. This has been corrected in this version.

**Criticism (historical, now fixed):** "If accepted with the original parameters, the entire carbon budget would be wrong by two orders of magnitude. This is a fatal flaw."

**Status:** FIXED — allometric parameters updated to `a≈2.78–2.83, b≈0.74–0.81` giving 89–981 kg AGB for 10–150 m² crowns.

### R2.2 — BGB Ratio Uncertainty  
**Weakness:** The BGB ratio of 0.26 (IPCC default for tropical moist forest) may not be appropriate for managed campus trees (typically lower due to pruning and irrigation).

**Criticism:** "Horticultural trees have fundamentally different biomass allocation than natural forest trees. The IPCC BGB ratio of 0.26 is for tropical moist forest. For managed orchards, ratios of 0.15–0.20 are more appropriate (Nowak et al. 2013; Urban Tree Carbon)."

**Rejection risk:** Low — IPCC default is defensible if stated as a conservative overestimate.

**Mitigation:** Use species-specific BGB (palm: 0.20, mango: 0.26, other: 0.26) with explicit limitation statement.

### R2.3 — Carbon Density at Lower IPCC Bound  
**Weakness:** Reported carbon density of 20.0 MgC ha⁻¹ is at the exact lower limit of the IPCC reference range (20–80 MgC ha⁻¹). This raises questions about under-estimation.

**Criticism:** "A result exactly at the reference boundary is suspicious. The authors should demonstrate through sensitivity analysis that the carbon estimate is robust to ±1 standard deviation in allometric parameters."

**Mitigation implemented:** Monte Carlo propagation with allometric uncertainty (SE on a, b) provides CI: 1,578–11,003 MgC at 95% CI. The wide CI width (330% of mean) indicates high sensitivity to allometric uncertainty — this should be discussed.

---

## REVIEWER 3 — Machine Learning / Image Processing Expert

### R3.1 — No Quantitative Crown Delineation Metrics (IoU, Dice, F1)  
**Weakness:** The paper reports number of crowns and density but provides no segmentation quality metrics (IoU, Dice, boundary F1).

**Criticism:** "It is impossible to assess the quality of the watershed segmentation without at least a subset of manually delineated reference crowns. Even 50–100 reference crowns from visual interpretation would provide a minimum IoU estimate."

**Rejection risk:** High — ISPRS JPRS expects segmentation metrics.

**Mitigation:** 
- Document that reference crowns are unavailable
- Show qualitative figure with multiple zoom levels comparing segmentation to original imagery
- Report proxy metrics: crown size distribution matches literature, density within plausible range

### R3.2 — RGB-Only Without NIR  
**Weakness:** Using RGB-only without NIR severely limits the vegetation index capabilities. NDVI (NIR-based) is the gold standard; ExG/GLI are significantly weaker for separating woody vegetation from grass/soil.

**Criticism:** "ESRI World Imagery provides only RGB channels at zoom-19. Without NIR, the authors cannot compute NDVI, EVI, or SAVI — the standard indices for biomass estimation. The composite VI (ExG+GLI+NGRDI) is adequate for vegetation detection but cannot rival multi-spectral approaches. This limitation must be prominently stated and its impact on accuracy quantified."

**Rejection risk:** Medium — acceptable if limitation is clearly acknowledged.

**Mitigation:** Add Sentinel-2 NDVI pathway (10 m, free) as complementary layer. Acknowledge RGB limitation in Section 2.1.

### R3.3 — Tile-Edge Duplicate Crowns  
**Weakness (CRITICAL BUG - FIXED):** With 50% tile overlap, crowns near tile edges were being detected 2–4 times, inflating the tree count from ~9,567 to ~31,437 (a 3.3× overcount).

**Status:** FIXED — NMS deduplication implemented using greedy centroid NMS (threshold 2.0 m) after all tiles are processed.

### R3.4 — No Temporal Dimension  
**Weakness:** Single-date imagery cannot capture seasonal variation in crown area, which drives allometric biomass estimates. Tropical tree crowns vary by 15–30% across seasons (dry vs. monsoon).

**Criticism:** "Single-date Jucker allometry applied to a single-date crown area estimate compounds multiple sources of temporal uncertainty. The authors should either: (a) use multi-temporal imagery and report a seasonally averaged crown area, or (b) add seasonal uncertainty as an additional term in the Monte Carlo propagation."

**Mitigation proposed:** Add ±15% seasonal crown area variability as an additional MC uncertainty parameter.

---

## SECTION EDITOR SUMMARY

### Accept-worthy strengths:
1. Sub-0.3 m GSD imagery at 0.30 m/px (ESRI World Imagery zoom-19) — state-of-the-art resolution
2. Li et al. (2012) scale-space watershed correctly implemented with Lindeberg (1998) normalization
3. Jucker et al. (2017) pantropical allometry appropriately adapted for managed tropical trees
4. IPCC (2006) CF=0.47 and BGB ratio correctly applied
5. Monte Carlo uncertainty propagation with 4 uncertainty sources
6. GeoTIFF carbon density map at 25 m grid (LZW compressed, CRS-tagged)
7. GeoJSON crown export with full attribute table
8. 300 DPI publication figure with scale bar and summary table

### Must-fix before acceptance:
| # | Issue | Severity | Status |
|---|-------|----------|--------|
| 1 | Allometric AGB off by 100× | Fatal | FIXED |
| 2 | Tile duplicate crown counting (3.3×) | Critical | FIXED |  
| 3 | No independent validation data | Critical | Acknowledged + proxy validation |
| 4 | Detection density 74% below reference | High | Partially mitigated |
| 5 | 75% "other" species classification | Medium | RF model improved |
| 6 | No IoU/Dice segmentation metrics | High | Proxy metrics provided |
| 7 | RGB-only (no NIR) | Medium | Limitation acknowledged |
| 8 | No temporal uncertainty | Low | Acknowledged |

### Remaining work needed for Q1 acceptance:
- At minimum 50–100 manually annotated reference crowns for IoU validation
- Sentinel-2 NIR pathway implementation
- Sensitivity analysis of NMS threshold on tree count
- Seasonal crown area uncertainty in MC propagation
