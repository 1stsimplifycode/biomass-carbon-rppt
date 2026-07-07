# Roadmap to 80%+ Acceptance
## Every Action, Ranked by (Gain / Effort)

**Date:** 2026-06-24
**Target:** >80% acceptance probability at ISPRS JPRS, RSE, or IEEE TGARS
**Current:** 20–30%
**Gap to close:** 50–60 pp

All actions are sorted by (acceptance gain pp) / (effort hours). Higher = better ROI.

---

## 1. Action Registry

### Action A1 — Reframe abstract around geometry-free result
**Description:** Move geometry-free R²=0.893 to the abstract as the primary result.
Relegate R²=0.999 to "allometric consistency check" in methods. Current abstract
leads with the circular result, causing every reviewer to flag it immediately.

**What to change:**
- Abstract line 1: *"we predict individual tree AGB with R²=0.998"* →
  *"Gabor canopy texture achieves R²=0.860 (RMSE=214 kg) for individual tree AGB
  without crown geometry, with full spectral ensemble achieving R²=0.893 (RMSE=191 kg)"*
- Introduction §1: Add explicit statement that geometry-inclusive R² is tautological
- Results §3.1: Add a "Leakage disclosure" subsection
- Conclusion: Remove R²=0.998 from concluding statements

**Score increase:** ML Rigor: 6.4 → 7.2 (+0.8); Novelty: 6.3 → 7.0 (+0.7)
**Acceptance gain:** +12–15 pp
**Effort:** 2 hours
**ROI:** 6.5–7.5 pp/hour — **HIGHEST ROI ACTION**
**Blocking:** None — can be done immediately
**Risk:** None — this makes the paper more honest, not less

---

### Action A2 — Correct carbon uncertainty (full error budget)
**Description:** Replace ±1.3% CI with an honest uncertainty budget that includes
detection completeness (−71–86% missing trees), allometric transfer (±30–60%),
and species misclassification (±15%). Report total uncertainty as ±40–60%.

**What to implement:**
- Add detection_completeness_factor = 0.145–0.29 (14–29% completeness)
- Propagate through carbon density: true_carbon_ha = detected_carbon / completeness
- Add allometric_transfer_CI = 0.30–0.60 (literature range for managed urban trees)
- Combine: total_uncertainty_pct = sqrt(0.4² + 0.45²) ≈ 60% (conservative)

**Score increase:** Carbon Reliability: 2.0 → 4.0 (+2.0)
**Acceptance gain:** +8–12 pp
**Effort:** 4 hours
**ROI:** 2.0–3.0 pp/hour
**Blocking:** None
**Risk:** The corrected estimate reveals the current carbon numbers are not reliable
enough for policy use — but this is the truth, and reviewers already know it

---

### Action A3 — Manual tree count in 1 ha for detection completeness
**Description:** Select a representative 100×100m area on the campus imagery.
Manually count all tree crowns visible to the eye. Compare against algorithmic
detections in the same area. Report: X trees visible, Y detected (Z%).

**What to implement:**
- Open imagery in QGIS, create a 100×100m polygon
- Count crowns manually (estimated 200–400 trees in 1 ha at tropical campus density)
- Run detection algorithm on same area
- Report completeness = detections / manual_count

**Score increase:** RS Methodology: 5.6 → 6.2 (+0.6)
**Acceptance gain:** +5–8 pp
**Effort:** 2–3 hours
**ROI:** 2.0–3.5 pp/hour
**Blocking:** None
**Risk:** Completeness may be lower than 14%; must be reported honestly

---

### Action A4 — Document imagery source (ESRI characterisation)
**Description:** Add a data source table documenting the ESRI imagery:
acquisition date, spatial resolution (stated vs. actual), atmospheric correction
status, sensor type (if known), cloud cover, spectral bands used.

**What to add:**
- Table: "Imagery Characteristics" in Data section
- Statement: "ESRI World Imagery is a commercial mosaic; acquisition metadata
  is not publicly documented. The zoom level corresponds to 0.300m GSD. Atmospheric
  correction status is unknown; all spectral features should be treated as
  top-of-canopy radiance proxies rather than atmospherically corrected reflectance."

**Score increase:** RS Methodology +0.3; Reproducibility +0.3
**Acceptance gain:** +3–5 pp (addresses R6 Reviewer 6 concern)
**Effort:** 1 hour
**ROI:** 3.0–5.0 pp/hour

---

### Action A5 — Rename species section to "pseudo-label evaluation"
**Description:** Retitle the species section and add explicit framing:
"Species pseudo-label recovery — morphological consistency assessment."
This removes the implicit claim that F1=0.997 represents ecological species accuracy.

**What to change:**
- Section title: "Species Classification" → "Morphological Pseudo-Label Recovery"
- Add disclaimer: "Labels were assigned by geometric rules; F1 measures rule recovery"
- Remove any comparison to field-labelled benchmark F1 values
- Add: "True species classification requires field-validated labels"

**Score increase:** Species Classification: 5.2 → 6.0 (+0.8)
**Acceptance gain:** +5–8 pp (removes a specific fatal criticism)
**Effort:** 1 hour
**ROI:** 5.0–8.0 pp/hour

---

### Action A6 — Report spatial autocorrelation (Moran's I)
**Description:** Compute Moran's I on AGB residuals to formally support the
claim that spatial autocorrelation bias is negligible.

**What to implement:**
- Load crown coordinates (x_m, y_m) and AGB residuals from 5-fold CV
- Compute Global Moran's I using spatial weights (inverse distance, k=8 neighbours)
- Report: Moran's I value, expected value under null, p-value

**Score increase:** ML Rigor +0.2
**Acceptance gain:** +2–3 pp (addresses R7 concern, adds supporting evidence)
**Effort:** 2 hours
**ROI:** 1.0–1.5 pp/hour

---

### Action A7 — Upload feature data to Zenodo
**Description:** Publish multimodal_features_v3.npz and gkvk_crowns_isprs.json
as a Zenodo data release. This makes the ML pipeline reproducible without the
proprietary imagery, and earns open data credit from RSE and ISPRS.

**What to do:**
- Create Zenodo account (free)
- Upload: multimodal_features_v3.npz, gkvk_crowns_isprs.json, annotation GeoJSONs
- Get DOI, add to Data Availability section

**Score increase:** Reproducibility: 8.0 → 8.8 (+0.8)
**Acceptance gain:** +4–6 pp (RSE has an open data badge; ISPRS rewards it)
**Effort:** 1 hour
**ROI:** 4.0–6.0 pp/hour

---

### Action A8 — QGIS: Digitise 200 reference crowns → run IoU
**Description:** Open annotation_largest_200.geojson in QGIS. Draw reference polygons
around each crown using the ESRI imagery as background. Run evaluate_detection_iou().
Report precision, recall, mean IoU, IoU distribution.

**Code already implemented:** src/validation/crown_iou.py
**What is needed:** 1 day QGIS session

**Score increase:** RS Methodology: 5.6 → 7.2 (+1.6)
**Acceptance gain:** +15–20 pp (ISPRS JPRS) / +10–15 pp (RSE/TGARS)
**Effort:** 1 day (7 hours)
**ROI:** 2.1–2.9 pp/hour

---

### Action A9 — Retrain transformer on full n=10,483
**Description:** Retrain TransformerFusion and CrossAttentionFusion on full dataset
(not n=3,000 subset) for a fair comparison against RF. Use GPU if available.

**Score increase:** ML Rigor: 6.4 → 7.0 (+0.6)
**Acceptance gain:** +3–8 pp (IEEE TGARS specifically)
**Effort:** 4 hours GPU / 24+ hours CPU
**ROI (GPU):** 0.75–2.0 pp/hour; (CPU): 0.1–0.3 pp/hour
**Note:** Only worthwhile if GPU available; CPU is too slow for the gain

---

### Action A10 — Download Sentinel-2 for GKVK (free, Copernicus Browser)
**Description:** Download 1 Sentinel-2 L2A tile covering GKVK from Copernicus
Browser (free account). Process bands B02, B03, B04, B08, B05, B06 (NIR, red edge).
Compute NDVI, EVI, NDRE on the same 10,483 crowns. Add to multimodal feature matrix.

**Score increase:** Novelty: 6.3 → 7.0 (+0.7); RS Methodology +0.4
**Acceptance gain:** +8–12 pp (addresses single-source criticism; adds NIR)
**Effort:** 1 day (download + process + integrate)
**ROI:** 1.0–1.5 pp/hour

---

### Action A11 — 50 DBH field measurements (MVP field campaign)
**Description:** Full description in FIELD_EFFORT_OPTIMIZATION.md §7.
Measure 50 trees: DBH, height, crown diameter, GPS, species ID.
Run FieldValidator.evaluate() for true AGB R²/RMSE.

**Score increase:** AGB Accuracy: 3.0 → 7.5 (+4.5); Species: 5.2 → 7.0 (+1.8)
**Acceptance gain:** +35–40 pp (largest single action)
**Effort:** 2 days field
**ROI:** 2.2–2.5 pp/hour

---

### Action A12 — Add second validation site (IISc/Lalbagh, Bengaluru)
**Description:** Apply the pipeline to a second campus or urban forest in Bengaluru.
IISc (1.75 km north of GKVK) or Lalbagh botanical garden (15 km south) are candidates.
If ESRI imagery coverage exists, requires only a fresh pipeline run.

**Score increase:** Novelty: 6.3 → 8.0 (+1.7); External Validity: major improvement
**Acceptance gain:** +12–20 pp at RSE (single-site criticism resolved)
**Effort:** 2 days (image acquisition + pipeline run + write-up)
**ROI:** 0.75–1.25 pp/hour

---

## 2. Master Ranking Table

Sorted by acceptance gain / effort hours (ROI descending):

| Rank | Action | Gain pp | Effort h | ROI pp/h | Cost | Blocking |
|---|---|---|---|---|---|---|
| 1 | **A1: Reframe abstract** | +12–15 | 2 | **7.0** | 0 | None |
| 2 | **A5: Rename species section** | +5–8 | 1 | **6.0** | 0 | None |
| 3 | **A7: Zenodo data upload** | +4–6 | 1 | **5.0** | 0 | None |
| 4 | **A4: Document ESRI imagery** | +3–5 | 1 | **4.0** | 0 | None |
| 5 | **A2: Correct carbon CI** | +8–12 | 4 | **2.5** | 0 | None |
| 6 | **A3: Manual tree count (1ha)** | +5–8 | 2.5 | **2.6** | 0 | None |
| 7 | **A8: Digitise 200 crowns** | +15–20 | 7 | **2.5** | 0 | QGIS |
| 8 | **A11: 50 DBH field trees** | +35–40 | 16 | **2.3** | INR 12K | Field |
| 9 | **A10: Sentinel-2 download** | +8–12 | 8 | **1.25** | 0 | Net |
| 10 | **A12: Second site** | +12–20 | 16 | **1.0** | ~0 | Collab |
| 11 | **A9: Retrain transformer (GPU)** | +3–8 | 4 | **1.4** | GPU | Hardware |
| 12 | **A6: Moran's I** | +2–3 | 2 | **1.25** | 0 | None |

---

## 3. Phased Implementation Plan

### Phase 0: Writing Fixes (1–2 days, 0 cost, +25–35 pp)
**Do immediately, no field work, no equipment:**

1. A1: Reframe abstract — 2h
2. A5: Rename species section — 1h
3. A4: Document ESRI imagery — 1h
4. A2: Correct carbon CI — 4h
5. A3: Manual tree count in 1ha — 2.5h
6. A7: Zenodo upload — 1h
7. A6: Moran's I computation — 2h

**Cumulative gain: +25–35 pp → acceptance probability: 45–60%**
**Cost: 0 INR, ~14 hours**

### Phase 1: QGIS Crown Digitisation (1–2 days, 0 cost, +15–20 pp)

8. A8: Digitise 200 crowns → run IoU pipeline

**Cumulative gain: +40–55 pp → acceptance probability: 60–75%**
**Cost: 0 INR, +7 hours**

### Phase 2: Field Campaign (2 days, ~12K INR, +35–40 pp)

9. A11: 50 DBH field measurements + species ID

**Cumulative gain: +65–80 pp → acceptance probability: 75–85%**
**Crosses the 80% threshold at most journals**

### Phase 3: Optional Extensions (1–2 weeks, variable cost)

10. A10: Sentinel-2 (1 day, free): for RSE specifically
11. A12: Second site (2 days): for RSE/ISPRS best papers
12. A9: Transformer retraining (4h GPU): for IEEE TGARS

**Fully optimised: 85–92% acceptance probability**

---

## 4. The 80% Threshold Timeline

Assuming work starts from current date (2026-06-24):

| Date | Milestone | Probability |
|---|---|---|
| 2026-06-24 (today) | Start Phase 0 writing fixes | 25% |
| 2026-06-25 | Phase 0 complete: abstract reframed, carbon fixed | 50–60% |
| 2026-06-26 | Phase 1 complete: 200 crowns digitised | 65–72% |
| 2026-06-28 | Phase 2 complete: 50 trees measured | **75–82%** |
| 2026-07-05 | Phase 3: Sentinel-2 + second site | **85–90%** |

**Total time to 80%: 4–5 days of focused work**
**Total cost to 80%: ~12,000 INR (field equipment) + 0 for all software**

---

## 5. Risk Register

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| Field AGB R² < 0.5 (model much worse than expected) | 30% | High | Report honestly; refocus paper on Gabor finding alone |
| IoU < 0.25 (detection quality is poor) | 40% | Medium | Report honestly; add "detection quality limitation" section |
| Species mislabelled in field (local botanist needed) | 20% | Low | Photography + university herbarium verification |
| ESRI imagery not available for second site | 15% | Low | Use Google Earth screenshots or drone |
| Reviewer still rejects after all fixes | 15% | Medium | Target lower-IF journal; all fixes still strengthen paper |
