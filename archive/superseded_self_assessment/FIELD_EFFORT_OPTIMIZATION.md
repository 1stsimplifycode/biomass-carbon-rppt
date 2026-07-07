# Field Effort Optimization
## Minimum Data Collection to Maximise Publication Probability

**Date:** 2026-06-24
**Goal:** Given limited field time, determine optimal allocation of effort between
DBH measurements and crown digitisations.

---

## 1. Framework

The acceptance probability model treats each data gap as a Bernoulli random variable:
reviewers are convinced of a particular claim with probability P(claim|data). Each
additional data point reduces reviewer uncertainty, with diminishing returns.

The model assumes:
- Current baseline acceptance probability: 25% (midpoint of 20–30%)
- Each gap addressed independently raises probability proportional to the
  weight that gap carries across all reviewer personas (from REJECTION_SIMULATION.md)
- Gains are subadditive (fixing two gaps adds less than sum of individual gains)
- A journal editor requires ALL fatal issues to be resolved before recommending accept

---

## 2. DBH Measurement Scenarios

### Scenario D0: 0 field trees (current state)
- AGB R²: circular/unknown
- Species labels: morphological pseudo-labels
- Allometry transfer bias: unknown, estimated 30–60%
- Acceptance at RSE/ISPRS: 20–30% (current)
- Acceptance at Methods in Ecology: 35–45%

### Scenario D10: 10 DBH field measurements

**What 10 trees provides:**
- Proof of concept that field validation is possible
- Rough allometry calibration offset (mean bias estimation)
- 10-point R² against Chave/Jucker predictions (~0.3 statistical power for R² test)

**What it does NOT provide:**
- Statistically significant R² estimate (need ~30 for 80% power at R²=0.7)
- Adequate species coverage (10 trees likely represent 2–3 species)
- Sufficient for IPCC Tier-2 calibration

**Reviewer response:**
- R1 (Biomass Ecologist): *"10 trees is insufficient for a 10,483-crown study.
  The relative sampling rate is 0.095%. A calibration dataset should represent
  at least 1–2% of the total population."*
- Most reviewers will note the effort but still require revision

**AGB accuracy improvement:** 3.0/10 → 4.5/10
**Acceptance probability:** 25% → 32% (+7 pp)
**Effort:** 0.5 days (4 hours field + 1 hour data entry)

---

### Scenario D25: 25 DBH field measurements

**What 25 trees provides:**
- Statistically marginal R² estimate (power ~0.60 at R²=0.7)
- First honest AGB accuracy number (R²_field, RMSE_field)
- Detects large systematic bias (>50% over/under-estimate)
- ~5 species represented if stratified

**What it does NOT provide:**
- High-confidence calibration (SE of R² is still ±0.15–0.20)
- Enough data to recalibrate allometric coefficients

**Reviewer response:**
- R1: *"25 trees is below standard but demonstrates the authors are committed to
  validation. The R² CI is wide (±0.20) but the direction of bias is established.
  I recommend conditional acceptance if the manuscript clearly states the limited
  sample size and associated uncertainty."*
- R2/R3 remain unsatisfied (not their primary concern)

**AGB accuracy improvement:** 3.0/10 → 5.5/10
**Acceptance probability:** 25% → 40% (+15 pp)
**Effort:** 1 day (8 hours field)

---

### Scenario D50: 50 DBH field measurements ← **RECOMMENDED MINIMUM**

**What 50 trees provides:**
- Adequate power for R² estimation (power ~0.85 at R²=0.7, SE ~±0.10)
- Detects allometric transfer bias with confidence interval
- Enough for 3-species breakdown (15–20 per species if stratified)
- First honest RMSE_kg against actual tree mass
- Covers ~0.5% of detected crowns — defensible sampling fraction

**What it does NOT provide:**
- Full allometric recalibration (need 200+ trees, destructive sampling)
- Complete species coverage (50 trees from 450+ species campus = sparse)

**Reviewer response:**
- R1: *"50 trees with DBH, height, and GPS provides adequate validation. R²=0.65–0.75
  against field-measured AGB is expected and would constitute a genuine result.
  I recommend acceptance pending honest uncertainty reporting."*
- R2, R3: still have other concerns (IoU, neural comparison) but these are fixable

**AGB accuracy improvement:** 3.0/10 → 7.5/10
**Acceptance probability:** 25% → 60% (+35 pp)
**Effort:** 2 days (16 hours field: ~3 trees/hour with GPS + DBH caliper + height pole)

---

### Scenario D100: 100 DBH field measurements

**What 100 trees provides:**
- High confidence R² (SE ~±0.07), publication-standard result
- Allometric calibration offset with tight CI
- Species-stratified accuracy (30+ per species for major species)
- Approach 1% of detected crowns — strong sampling fraction

**Diminishing returns vs. D50:**
- The additional 50 trees tighten the R² CI from ±0.10 to ±0.07
- This changes the paper's claim from "R²=0.72±0.10" to "R²=0.72±0.07"
- Marginal gain in acceptance probability beyond D50

**AGB accuracy improvement:** 3.0/10 → 8.5/10
**Acceptance probability:** 25% → 68% (+43 pp)
**Effort:** 4 days (32 hours field)
**Marginal gain over D50:** +8 pp for 2 additional days — diminishing returns

---

## 3. Crown Digitisation Scenarios

### Scenario C0: 0 reference crowns (current state)
- Detection quality: unknown
- IoU: not measured
- Detection rate: estimated 14–29% (unvalidated)
- Acceptance at ISPRS JPRS: 20–30% (current)

---

### Scenario C50: 50 reference crowns digitised

**What 50 crowns provides:**
- First IoU estimate with moderate confidence (SE ~±0.07)
- Rough precision/recall values at IoU≥0.25
- Evidence of whether segmentation is systematic or random

**Limitation:** 50 crowns may not represent the full crown size distribution.
For small crowns (area<5m²) specifically, more are needed.

**IoU score improvement:** 0/10 → 3.5/10
**Acceptance probability:** +8 pp (ISPRS JPRS) / +4 pp (RSE/TGARS)
**Effort:** 3–4 hours QGIS (digitise 12–15 crowns/hour for simple polygons)

---

### Scenario C100: 100 reference crowns ← **RECOMMENDED MINIMUM FOR ISPRS**

**What 100 crowns provides:**
- Adequate IoU estimate (power sufficient for P/R at IoU≥0.25)
- Species-stratified detection rates (33 per class if stratified)
- Demonstrates honest commitment to detection quality evaluation

**IoU score improvement:** 0/10 → 5.5/10
**Acceptance probability:** +12 pp (ISPRS JPRS specifically)
**Effort:** 1 full day QGIS session (7–8 hours, 100 polygons)

---

### Scenario C200: 200 reference crowns ← **RECOMMENDED FOR RSE**

**What 200 crowns provides:**
- High-confidence IoU distribution (SE ~±0.04)
- Stratified analysis: small vs. large crowns, by species
- Comparison of SAM vs. watershed-only boundaries
- Publishable "ITC accuracy assessment" section

**IoU score improvement:** 0/10 → 7.0/10
**Acceptance probability:** +18 pp (ISPRS JPRS) / +15 pp (RSE)
**Effort:** 2 days QGIS (6–7 hours/day, 100 polygons/day)
**Note:** Code already implemented; just requires QGIS session.

---

### Scenario C500: 500 reference crowns

**Marginal gain analysis:**
- 500 vs. 200: SE drops from ±0.04 to ±0.02 in mean IoU
- At this point, the limiting factor is not reference polygon count but detection
  algorithm quality — more references reveal the same failure modes as 200
- Time cost: 5 days QGIS (not worth it vs. D50 field work)

**IoU score improvement:** 0/10 → 7.5/10 (marginal over C200)
**Acceptance probability:** +19 pp (barely better than C200's +18 pp)
**Not recommended** — spend 3 extra days on D50 field work instead

---

## 4. Joint Optimisation Table

Rows are DBH scenarios, columns are crown digitisation scenarios.
Cell values are estimated acceptance probability at ISPRS JPRS.

| | C0 (0 crowns) | C50 (50) | C100 (100) | C200 (200) | C500 (500) |
|---|---|---|---|---|---|
| **D0 (0 DBH)** | 25% | 31% | 37% | 43% | 44% |
| **D10 (10 DBH)** | 32% | 38% | 43% | 50% | 51% |
| **D25 (25 DBH)** | 40% | 46% | 51% | 58% | 59% |
| **D50 (50 DBH)** | 58% | 63% | 68% | **75%** | **76%** |
| **D100 (100 DBH)** | 65% | 70% | 74% | **81%** | **82%** |

**The 80% threshold requires D100+C200 or D50+C200 (borderline at 75%).**

---

## 5. Effort-Gain Analysis

| Scenario | Total field days | ISPRS Accept Prob | Accept/Day gain |
|---|---|---|---|
| Current | 0 | 25% | — |
| D10 only | 0.5 | 32% | +14 pp/day |
| C100 only | 1 | 37% | +12 pp/day |
| D25 only | 1 | 40% | +15 pp/day |
| D25 + C100 | 2 | 51% | +13 pp/day |
| **D50 only** | 2 | 58% | **+16.5 pp/day** |
| D50 + C100 | 3 | 68% | **+14.3 pp/day** |
| **D50 + C200** | 4 | 75% | **+12.5 pp/day** |
| D100 + C200 | 6 | 81% | +9.3 pp/day |
| D100 + C500 | 9 | 82% | +6.3 pp/day |

**Optimal effort allocation:**
- If 2 days available: **D50** (field DBH) — highest return
- If 3 days available: **D50 + C100** (2 days field + 1 day QGIS)
- If 4 days available: **D50 + C200** (2 days field + 2 days QGIS) — breaks 70%
- If 6 days available: **D100 + C200** — breaks 80% threshold

---

## 6. Species Identification: No Extra Cost

Field work for D50 already puts you at the trees. Identifying species at that point:
- Cost: 0 additional days (concurrent with DBH measurement)
- Benefit: converts pseudo-labels to field-validated labels for 50 trees
- Classification improvement: pseudo-label F1=0.997 → semi-supervised with real anchors

**Always tag species during DBH measurement.** Zero marginal cost, significant benefit.

---

## 7. Recommended Minimum Viable Field Campaign

**MVP Field Plan (3 days total):**

Day 1 (field):
- Select 50 trees: 20 mango candidates (area>35m², high json_exg), 
  10 palm candidates (area<20m², elongated), 20 random other
- Measure: DBH (caliper, cm), total height (clinometer or telescoping pole, m),
  crown diameter N-S and E-W (tape, m), GPS waypoint (±3m accuracy)
- Tag: species identification (photo + local botanist if uncertain)
- Equipment: DBH caliper, clinometer or height pole, measuring tape, handheld GPS,
  smartphone with GPS app, datasheet

Day 2 (field):
- Continue measurement + photography of crowns for verification
- GPS-photo each crown center for matching to detected polygon
- Buffer: re-visit difficult/unclear trees from Day 1

Day 3 (QGIS):
- Open annotation_stratified_200.geojson in QGIS
- Digitise 100–200 reference crown polygons (100 polygons/day is achievable)
- Match field-measured trees to detected crowns by GPS proximity (automated in FieldValidator)
- Run evaluate_detection_iou() and FieldValidator.evaluate() immediately

**Expected outcomes from 3-day MVP:**
- Field-validated AGB R² (50 trees)
- Crown detection IoU precision/recall (100–200 reference crowns)
- Allometric transfer bias estimate
- Species-validated labels for 50 trees
- Acceptance probability: ~65–70% at ISPRS JPRS

---

## 8. Equipment List for MVP Field Campaign

| Item | Cost (INR) | Purpose |
|---|---|---|
| Diameter tape or caliper | 500–2,000 | DBH measurement |
| Clinometer / hypsometer | 1,500–5,000 | Height measurement |
| Measuring tape (50m) | 300 | Crown diameter |
| Handheld GPS (or smartphone) | 0–5,000 | Crown GPS coordinates |
| Field datasheet + clipboard | 100 | Data recording |
| Camera / smartphone | 0 | Crown photography |
| **Total** | **~5,000–12,000 INR** | |

No equipment is GKVK-specific. Standard forest inventory equipment.
Smartphone GPS apps (Avenza Maps, Survey123) sufficient if commercial GPS unavailable.
