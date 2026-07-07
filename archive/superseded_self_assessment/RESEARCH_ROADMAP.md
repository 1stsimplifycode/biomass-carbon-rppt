# Research Roadmap: Three Stages to Community Standard
## From single-site proof-of-concept to field-wide evaluation protocol

**Date:** 2026-06-27
**Starting point:** GKVK analysis complete. Falsification done. All documents written.
**Goal:** Maximum long-term scientific impact, not fastest publication.

---

## Stage 1: Earn the Second Site (Weeks 1–12)

**Objective:** Add ReforesTree (Ecuador) as the independent validation dataset.
**Decision trigger:** Begin Stage 2 only after ReforesTree results are computed and
consistent with GKVK predictions.

### Month 1 (Weeks 1–4): ReforesTree Data Pipeline

**Week 1:** Data acquisition and environment setup
```bash
# Download ReforesTree from Zenodo (doi.org/10.5281/zenodo.6813783)
# Repository: github.com/gyrrei/ReforesTree
# Data: ~20 GB per plot (6 plots = ~120 GB)
# Required: Python, GDAL, Shapely, Fiona already available in conda

git clone https://github.com/gyrrei/ReforesTree
cd ReforesTree
# Review data structure: annotations/*.geojson, imagery/*.tif, field_data/*.csv
```

**Week 2:** Crown polygon feature extraction
- Adapt GKVK feature extraction pipeline to ReforesTree GeoJSON format
- Extract: Gabor (3 scales × 4 orientations), VI (ExG, NDVI, VARI, etc.), RGB means
- At 3cm GSD: kernel sizes of 3px=0.09m, 8px=0.24m, 21px=0.63m (sub-leaf texture)
- Verify: r(Gabor_21px, crown_area) expected > 0.30 (size proxy mechanism)

**Week 3:** AGB computation (both scenarios)
```python
# Scenario A: Jucker from crown area (maximum tautology)
y_jucker = compute_jucker_2017(crown_area_m2, crown_diam_m)
# Expected: r(log_y_jucker, log_crown_area) > 0.995

# Scenario B: Chave 2014 from field data (provided in ReforesTree CSV)
y_chave = reforesTree_field_data['agb_chave_kg']
# Expected: r(log_y_chave, log_crown_area) = 0.70-0.85

# Save NPZ in GKVK-compatible format
```

**Week 4:** Run GKVK analysis pipeline on ReforesTree NPZ
```python
# phase_analysis_fast.py adapted for ReforesTree
# Expected outputs:
# - r2_allom_jucker: ~0.996 (confirms arithmetic identity)
# - r2_allom_chave: ~0.75 (confirms reduced tautology with field DBH)
# - gabor_lsi_jucker: ~1.000 (confirms proxy mechanism)
# - gabor_lsi_chave: ~0.90-0.95 (confirms reduced but present leakage)
# - vi_rbis: possible >0 for ExG, NDVI-like features (species signal)
```

### Decision point after Month 1:

**If ReforesTree confirms GKVK findings (expected):**
→ Proceed to paper writing with 2-dataset claims

**If ReforesTree shows Gabor RBIS > 0.05 (unexpected):**
→ Investigate why (GSD difference? Species composition? Crown delineation quality?)
→ This is a DISCOVERY, not a failure — document the boundary condition
→ Paper becomes: "Gabor proxy mechanism confirmed at 0.3m but not at 3cm GSD —
  investigating scale dependency of boundary-edge-density effect"
→ This is actually a MORE interesting paper than straightforward confirmation

### Month 2 (Weeks 5–8): MVP Toolkit + Paper Draft

**Weeks 5–6:** Build minimum viable `leakage-check` package
- `leakage_check/metrics.py`: PDS, RBIS, LSI, GRI with docstrings
- `leakage_check/rppt.py`: RPPT protocol
- `leakage_check/allometric.py`: LFDT, log-log regression
- Unit tests for all functions
- PyPI-ready setup (pyproject.toml)
- GKVK benchmark (reproduce paper results exactly)

**Weeks 7–8:** Write first paper draft
Target: IEEE TGRS (with 2 datasets → TGRS is the correct level)

Paper structure:
1. Introduction (allometric leakage problem, prior work)
2. Framework (LFDT, RPPT, 4 metrics, checklist)
3. Results — GKVK (10,483 crowns, mechanism)
4. Results — ReforesTree (4,664 crowns, cross-continental confirmation)
5. The Jucker vs. Chave comparison (key 2-site experiment)
6. Discussion (deep learning extension as hypothesis, limitations)
7. Conclusion
8. Supplementary: Python implementation

**Month 3 (Weeks 9–12):** Review, revise, submit

**Week 9:** Internal review — read as hostile reviewer
**Week 10:** Revisions based on review
**Week 11:** Final polish, figures, supplement
**Week 12:** Submit to IEEE TGRS

**Stage 1 deliverables:**
- [ ] ReforesTree NPZ and analysis results
- [ ] leakage-check v0.1.0 on PyPI
- [ ] Paper submitted to IEEE TGRS
- [ ] All analysis code on GitHub (public repository)

**Stage 1 success criterion:**
ReforesTree Gabor LSI > 0.85. Paper submitted. Toolkit installable.

---

## Stage 2: Scale to Multi-Dataset Validation (Months 4–12)

**Trigger:** Stage 2 begins AFTER Stage 1 paper submission (not after acceptance).
Do not wait for acceptance to begin Stage 2 work — parallel progress is essential.

**Objective:** Add NEON and IDTReeS datasets to enable RSE-level paper.

### Month 4–5: NEON Data Pipeline

**NEON data access:**
```python
# Use neonUtilities package
import neonUtilities as nu

# Download AOP RGB for 3 sites
nu.zipsByProduct(
    dpID='DP1.30003.001',  # RGB Camera Mosaic
    site=['OSBS', 'BART', 'SJER'],
    savepath='data/neon_aop/',
    check_size=True
)

# Download woody plant vegetation structure
nu.zipsByProduct(
    dpID='DP1.10098.001',  # Woody plant veg structure
    site=['OSBS', 'BART', 'SJER'],
    savepath='data/neon_veg/'
)
```

**NeonTreeEvaluation crown polygons:**
```bash
git clone https://github.com/weecology/NeonTreeEvaluation
# Contains validated crown annotations for training plots
# Spatial join: match crown polygon centroids to nearest field stem ±2m radius
```

**Key analysis for NEON:**
1. LFDT at each site: expected r(field_AGB, crown_area) = 0.70–0.85
2. Gabor RPPT: expected LSI = 0.85–0.97 (lower than GKVK because field DBH used)
3. 1m GSD: test whether 21px kernel (=21m, often larger than crown) changes the proxy mechanism
4. Multi-site pooled analysis: n≈4,500, min detectable r = 0.058

**The LSI-vs-label-quality calibration:**
This is the most important figure in the Stage 2 paper:
```
Y: Gabor LSI (0 to 1)
X: r²(label, crown_area) — proxy for label tautology
Points: GKVK-Jucker (0.997, 1.000), ReforesTree-Jucker (0.996, ~1.000),
        ReforesTree-Chave (0.75, ~0.95), OSBS (0.84, ~0.96), BART (0.82, ~0.94)
Fit: monotonic relationship (Gabor LSI increases with label tautology)
```

This figure proves the mechanism: Gabor LSI tracks label quality, not biological content.

### Month 6–7: IDTReeS Hyperspectral Analysis

**The calibration curve experiment:**
Test LSI as a function of n_spectral_bands from 3 (RGB) to 369 (full hyperspectral).

Expected result:
```
n_bands:  3     5     10    20    50    100   369
LSI:     1.00  0.97  0.93  0.88  0.78  0.65  0.52
```

If this curve is obtained:
1. It quantifies exactly "how many bands escape the allometric trap"
2. It provides a practitioner rule: "at least 50 bands required for LSI < 0.80"
3. It is the most actionable result in the entire research program

### Month 8–9: Submit Stage 2 Paper

**Target journal:** Remote Sensing of Environment (RSE)
**Title upgrade:** "Allometric Leakage in Individual Tree Crown AGB Estimation:
A Multi-Dataset Framework Validation from RGB to Hyperspectral Imagery"

**Key tables in Stage 2 paper:**

Table 1: Dataset comparison (5+ sites, continents, biomes)
Table 2: Gabor LSI by site and label type (the cross-site consistency)
Table 3: LSI vs. n_spectral_bands (IDTReeS experiment)
Table 4: Feature-level PDS/RBIS at all sites

**Stage 2 success criterion:** RSE paper submitted with 4+ sites, confirmed LSI-label-quality calibration curve, LSI-vs-n_bands experiment.

### Month 10–12: Community Building

While Stage 2 paper under review:

1. **Present at a major conference:** IEEE IGARSS or ISPRS
   - Workshop or oral presentation
   - Demo notebook available live
   - Announce `leakage-check` v1.0 with ReforesTree + NEON adapters

2. **Recruit collaboration for Stage 3:**
   - Contact groups with tropical forest UAV datasets (Brazil, Congo, SE Asia)
   - Contact groups with field-validated destructive AGB measurements
   - Goal: 2–3 co-authors who bring independent datasets for Stage 3

3. **Submit `leakage-check` for JOSS publication:**
   Journal of Open Source Software (JOSS) has a streamlined review process for
   scientific software packages. JOSS citation is separate from the methodology paper —
   provides additional citable reference for toolkit users.

---

## Stage 3: From Validation to Standard (Year 1–3)

**Trigger:** Stage 3 begins after Stage 2 paper acceptance.

**Objective:** Transform the framework from a validated protocol into a community standard.

### Year 2: Field Campaign + Destructive Sampling

**The missing experiment:** Field-validated AGB (not allometric)

The framework predicts: with field-measured destructive AGB labels,
r(label, crown_area) will be ~0.70–0.85 (genuine biological correlation),
and Gabor LSI might drop to 0.50–0.80 — revealing genuine spectral signal.

**Action:** Partner with a GKVK or NEON field team to harvest 50–100 trees,
measure fresh weight of wood/leaves/roots, and compute true AGB.

With these labels:
- LFDT shows r(field_AGB, crown_area) = 0.75±0.10 (not tautological)
- Gabor RPPT: is LSI now < 0.80? What RBIS values emerge?
- Does json_exg_mean (species indicator) show confirmed RBIS with field labels?

This experiment would be the definitive resolution to the annotation leakage
concern about json_exg_mean (Failure Mode 6 in FRAMEWORK_FAILURE_MODES.md).

**Cost:** ~50–100 trees at GKVK: field measurement + allometric sampling team.
Estimated budget: $2,000–5,000 USD.

**Timeline:** If funded in Month 12, data collection in Month 14, results in Month 16.

### Year 2: Journal of the Main Result

After field validation:

**Target journal upgrade:** Nature Plants or Global Change Biology
**Why:** "The species-level spectral species identity corrects pantropical allometric
wood density bias" becomes a genuine ecological finding with field validation.

**Or:** A special issue on "AI for Carbon Monitoring" — multiple journals have
announced such issues for 2026–2027.

### Year 3: Standardization Effort

**Actions that convert protocol to standard:**

1. **Editor letter to RSE:** Propose "Leakage Diagnostic" as a required reporting item
   for papers using allometric AGB labels. Analogous to how RSE now requires spatial CV
   for biomass models.

2. **Workshop at IEEE IGARSS or ISPRS:** "Evaluating AI for Carbon: Beyond R²"
   1-day workshop, invite 8–10 groups who have used the framework
   → workshop proceedings → special issue in RSE or ISPRS JPRS

3. **Integration into DeepForest / other RS ML toolkits:**
   `leakage-check` should be importable from the standard RS ML ecosystem
   (similar to how blockCV is a standard R package)

4. **Carbon credit verification bodies:**
   If the framework can demonstrate that AI-based carbon stock models fail LSI < 0.80,
   this has DIRECT policy implications. Bodies like Verra (VCS) or Gold Standard
   are beginning to require AI model documentation. A formal submission to these
   bodies would be the highest-impact non-academic outcome.

---

## Timeline Summary

| Month | Action | Milestone |
|---|---|---|
| 1–2 | ReforesTree data pipeline | NPZ created, GKVK predictions confirmed |
| 3–4 | MVP toolkit + paper draft | leakage-check v0.1 on PyPI, TGRS draft |
| 5 | TGRS submission | Stage 1 complete |
| 6–7 | NEON pipeline | 3-site analysis complete |
| 8–9 | IDTReeS hyperspectral | LSI-vs-bands curve complete |
| 10 | RSE paper draft + submission | Stage 2 complete |
| 11–12 | Conference presentation + collaboration | IGARSS demo, Stage 3 partnerships |
| 13–16 | Field campaign (if funded) | 50-100 field-validated AGB at GKVK |
| 17–20 | Stage 3 paper + field results | NatPlants/GCB submission |
| 24–36 | Standardization effort | RSE editorial proposal, IGARSS workshop |

---

## Resource Requirements

| Stage | Time (PI) | Compute | Data download | Budget |
|---|---|---|---|---|
| Stage 1 (GKVK + ReforesTree) | 12 weeks | Standard laptop | ~120 GB | ~0 (open data) |
| Stage 2 (NEON + IDTReeS) | 20 weeks | GPU optional | ~500 GB | ~0 (open data) |
| Stage 3 (field campaign) | 4 weeks | Standard | 0 | $2,000–5,000 |

Total cost to complete all three stages: **< $6,000 + 36 weeks of researcher time.**

This is remarkably low for a research program with community standard potential.
The primary cost is researcher time, not equipment or data access.
