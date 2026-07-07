# Threats to Validity

---

## Internal Validity Threats

### T1 — Allometric Model Assumption
**Threat:** The Jucker et al. (2017) pantropical allometric equations are calibrated on natural forest trees, not managed horticultural campus trees. GKVK mango trees may have lower height-to-crown-area ratios than forest trees, leading to AGB overestimation.

**Evidence:** Our calibration anchors (mango 50 m² → 400 kg, 100 m² → 700 kg) are based on literature for Indian managed orchards, not direct measurement. Without DBH or height measurements from GKVK, the true AGB per tree is unknown.

**Mitigation:** Conservative allometric parameters; acknowledge limitation; recommend field calibration.

### T2 — Crown Detection Completeness
**Threat:** Statistical analysis estimates only ~23% of trees are detected (57 vs ~250 expected trees/ha). Missing 77% of trees would cause a 4× underestimate of total carbon if detection rate is constant.

**Evidence:** Poisson density test shows observed count is outside 95% CI of expected count at mid-range reference density.

**Mitigation:** Report carbon as conservative lower-bound estimate; add detection-completeness uncertainty.

### T3 — Self-Supervised Species Labels
**Threat:** Pseudo-labels generated from geometry rules (area, elongation) may not accurately reflect true species identity. Chi-square test confirms species proportions significantly differ from campus priors.

**Evidence:** Mango detected at 15.7% vs expected 20–60%; "other" at 75% dominates.

**Mitigation:** Acknowledge classification uncertainty; note that species composition bias has limited carbon impact because allometric parameters are similar across species.

---

## External Validity Threats

### T4 — Single Site and Date
**Threat:** Results may not generalize to other tropical campuses, land cover types, or seasons.

**Evidence:** All results are from a single acquisition of a single campus.

**Mitigation:** Report as a pilot study; describe pipeline as general; test transferability in future work.

### T5 — RGB-Only Imagery
**Threat:** ESRI World Imagery provides only RGB channels. NIR-based indices (NDVI, EVI) are stronger predictors of vegetation structure and biomass than RGB indices (ExG, GLI).

**Evidence:** Multiple published studies show 5–15% improvement in classification accuracy when NIR is available.

**Mitigation:** Acknowledge explicitly; provide Sentinel-2 pathway in code; report that RGB-only is a design constraint, not a weakness in principle.

### T6 — ESRI Imagery Date Unknown
**Threat:** The acquisition date of ESRI World Imagery tiles is not available in the tile metadata. Seasonal variation in crown area (±15–30%) introduces unknown systematic error.

**Evidence:** ESRI tiles do not expose individual scene metadata.

**Mitigation:** Add seasonal uncertainty to Monte Carlo propagation; recommend repeat analysis with known-date imagery.

---

## Construct Validity Threats

### T7 — Carbon Density Metric
**Threat:** Carbon density (MgC/ha) averaged over the full 182 ha includes non-vegetated areas (buildings, roads). This dilutes the estimate relative to vegetation-only areas.

**Evidence:** Vegetation fraction = 45.9%; tree carbon in vegetated area would be 22/0.459 = 47.9 MgC/ha.

**Mitigation:** Report both total area density and vegetated-area density; document vegetation fraction.

### T8 — Crown Area as AGB Proxy
**Threat:** Crown projected area is a 2D proxy for 3D crown volume. Shadow effects, crown layering, and multi-stemmed trees can cause crown area to be a poor proxy.

**Evidence:** Literature shows R² = 0.45–0.65 for AGB vs. crown area alone; improved to 0.70–0.85 when height is also available (Jucker et al. 2017).

**Mitigation:** Acknowledge height as missing variable; recommend UAV-derived DSM for improved allometry.
