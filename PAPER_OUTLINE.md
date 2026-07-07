> **SUPERSEDED (2026-07-07):** this document's title and IEEE GRSL target reflect an
> earlier iteration. The current, authoritative title, author, and target journal are
> in `MANUSCRIPT_DRAFT.md`'s header (title: "A Diagnostic Framework for Allometric
> Leakage in Image-Derived Individual Tree Biomass Models"; target: iForest —
> Biogeosciences and Forestry, Diamond OA — see `JOURNAL_SUITABILITY_ANALYSIS.md` for
> why the venue changed from the shortlist below). Kept for the scoping reasoning,
> which remains relevant, not as a current title/venue reference.

# Paper Outline — IEEE Geoscience and Remote Sensing Letters Submission

**Title:** Per-Crown Mean Gabor Texture Features are Crown-Size Proxies in
Sub-Metre Individual Tree AGB Models: Allometric Residual Diagnostics and
Four Novel Leakage Metrics

**Short title (IEEE GRSL):** Detecting Allometric Leakage in Sub-Metre ITC AGB Models

**Target journal:** IEEE Geoscience and Remote Sensing Letters (GRSL)
- Letter format: 5 pages + 1 supplementary
- Review time: 4–8 weeks
- Acceptance rate: ~35%

**Backup journals (in priority order):**
1. Remote Sensing Letters (Taylor & Francis) — similar letter format
2. IEEE JSTARS — longer format, more room for full methodology
3. Science of Remote Sensing (Elsevier) — newer open-access, active portfolio
4. Remote Sensing (MDPI) — diamond OA track available; APC waiver for Indian institutions

---

## Honest Scoping Statement

The paper's defensible claim, in one sentence:

> We demonstrate that per-crown-mean Gabor texture features are crown-size proxies
> in individual tree crown AGB models using Jucker-derived allometric labels —
> confirmed by complete R² collapse (R²=−0.002) on allometric residuals at three
> spatial scales in RF and Ridge regression on 10,483 urban tree crowns at 0.3m GSD —
> and we introduce four diagnostic metrics (PDS, RBIS, LSI, GRI) and a practitioner
> checklist for detecting allometric leakage in such models.

**NOT claimed:**
- That deep learning architectures have been empirically tested and found to fail
- That the framework is validated on multiple sites or ecosystems
- That any specific published paper is wrong
- That field-validated AGB results are available (they are not yet)

---

## Abstract (250 words, final)

Individual tree crown (ITC) biomass estimation from sub-metre aerial imagery
frequently reports R²>0.80, but these results may reflect recovery of allometric
geometry from imagery rather than genuine spectral AGB prediction. We investigate
this "allometric leakage" problem on 10,483 urban tree crowns at 0.3m ground
sampling distance (GSD) in Bengaluru, India.

When above-ground biomass (AGB) labels are derived from the Jucker (2017)
pantropical allometric equation, crown area alone explains R²=0.9964 of AGB
variance. We introduce the Residual Predictive Power Test (RPPT): after removing
allometric geometry via log-log regression (R²=0.9976), features predicting the
residuals carry genuine biological AGB signal; features collapsing to R²≤0 are
pure size proxies.

Applying RPPT to twelve Gabor texture features at three spatial scales (0.9m,
2.4m, 6.3m) using Random Forest and Ridge regression, we find R²=0.715 on
allometric AGB but R²=−0.002 on allometric residuals — a complete collapse
consistent across all scales and both architectures. The mechanism is analytically
derived: mean Gabor filter response scales inversely with crown size through
boundary-edge-density effects, making per-crown-mean Gabor statistics
geometrically equivalent to noisy crown-area estimates.

We introduce four diagnostic metrics: Proxy Dependence Score (PDS), Residual
Biological Information Score (RBIS), Leakage Sensitivity Index (LSI), and
Geometry Reliance Index (GRI). For the Gabor feature group: PDS=0.965,
RBIS=0.000, LSI=1.000. Open-source Python implementations and a practitioner
checklist are provided, applicable to any ITC AGB model using imagery-derived
allometric labels.

---

## Section 1 — Introduction

1.1 Individual tree crown AGB from sub-metre imagery: the state of the field
    - Review of R²>0.80 results from UAV/satellite RGB data
    - The allometric equation as label source: Jucker (2017), Chave (2014)
    - Known limitation: crown area ↔ AGB correlation inflates apparent R²

1.2 The allometric leakage problem
    - Definition: when imagery features recover allometric geometry rather than
      independent spectral AGB signal
    - Why it matters: conclusions about spectral AGB prediction are not supported
    - Connection to prior work: Ploton et al. (2020) on spatial CV; label quality
      vs. generalization quality are complementary issues

1.3 Objectives
    - Quantify the fraction of Jucker-derived AGB variance that is geometric (R²)
    - Demonstrate that Gabor texture features are crown-size proxies (LSI=1.000)
    - Provide practitioners with four implementable diagnostic metrics

1.4 Study site and data
    - GKVK Bengaluru: 182 ha campus, 10,483 crowns, 0.30m GSD RGB imagery

---

## Section 2 — Methods

2.1 Study site and crown detection pipeline
    - GKVK campus, India; Gaussian scale-space + watershed segmentation
    - 10,483 crowns accepted; 51 features extracted (geometry removed in v3)

2.2 AGB label construction and allometric baseline
    - Jucker (2017) pantropical equation: log(AGB) = a + b·log(crown_area)
    - Allometric R²: log-log regression achieves R²=0.9976, residual std=0.0186 log-units
    - **The R²=0.9964 figure is not a model result — it is a label property**

2.3 Residual Predictive Power Test (RPPT)
    - Step 1: fit allometric baseline, extract residuals (std=0.0186)
    - Step 2: train RF and Ridge on each feature group → R²_raw and R²_resid
    - Step 3: compute LSI = 1 − max(R²_resid,0) / max(R²_raw,ε)
    - 5-fold stratified CV; random seed=42; no data leakage

2.4 Gabor proxy mechanism (analytical derivation)
    - Per-crown Gabor mean = (f_edge × μ_edge + f_interior × μ_interior)
    - Edge fraction f_edge ∝ perimeter/area ∝ 1/r (for disk-like crowns)
    - Therefore: E[Gabor_mean] ∝ 1/r → negative correlation with area
    - Confirmed: r(Gabor_21px, log_area) = −0.498

2.5 Four diagnostic metrics
    - PDS(f, area, AGB) = r²(f, area) / r²(f, AGB)
    - RBIS(f, residuals) = max(r²(f, residuals), 0)
    - LSI(model) = 1 − R²_resid / R²_raw
    - GRI(model) = 1 − R²_spectral / R²_full
    - All formulas, interpretations, and Python code in supplementary

---

## Section 3 — Results

**Table 1: Allometric tautology baseline**

| Model | Target | R² | RMSE |
|---|---|---|---|
| Crown area OLS | log(AGB) | 0.9964 | 0.025 log-units |
| Crown area + diameter OLS | log(AGB) | 0.9976 | 0.019 log-units |
| Naive mean predictor | AGB (kg) | 0.000 | 402.2 kg |

**Table 2: RPPT results — the central finding**

| Feature group | R²_raw | R²_resid | LSI | Verdict |
|---|---|---|---|---|
| Gabor all (12 features) | 0.715 | −0.002 | **1.000** | Pure proxy |
| Gabor 3px (4 features) | 0.375 | −0.054 | **1.000** | Pure proxy |
| Gabor 8px (4 features) | 0.496 | −0.047 | **1.000** | Pure proxy |
| Gabor 21px (4 features) | 0.684 | −0.056 | **1.000** | Pure proxy |
| VI ensemble (16 features) | 0.373 | +0.498 | **−0.335** | Genuine signal |
| Full model (51 features) | 0.998 | ~0.001 | **0.999** | Near-complete proxy |
| Spectral only (no geometry) | 0.892 | +0.605 | **0.322** | Mixed |

**Table 3: Feature-level PDS and RBIS (top diagnostic features)**

| Feature | r(f, area) | r(f, AGB) | PDS | RBIS |
|---|---|---|---|---|
| Gabor_0_21px_mean | −0.498 | −0.507 | **0.965** | 0.000 |
| Gabor_0_8px_mean | −0.428 | −0.447 | **0.916** | 0.000 |
| Gabor_0_3px_mean | −0.329 | −0.341 | **0.931** | 0.000 |
| vi_ExG_mean | +0.195 | +0.007 | 778 | 0.000 |
| json_exg_mean* | ~0.000 | ~+0.10 | 0.000 | **0.243** |

*json_exg_mean is presented as exploratory; annotation leakage confound not resolved.

**GRI = 0.107** — spectral features implicitly recover 89% of geometry R².

---

## Section 4 — Discussion

4.1 The Gabor result in context: why this matters
    - Literature routinely reports R²=0.60–0.90 for Gabor in ITC models
    - Our result explains WHY: the features are size proxies, not spectral sensors
    - Implication: switching from Jucker to field-validated AGB would likely
      collapse Gabor R² to chance level (LSI→1 is the testable prediction)

4.2 The VI result: LSI < 0 is the honest finding
    - Vegetation indices (ExG, GLI, NGRDI) cannot predict raw AGB (R²=0.373)
      because they do not encode crown size
    - BUT they predict allometric residuals at R²=0.498 — genuine species signal
    - A review system demanding high raw R² would reject the only genuine predictor

4.3 Connection to prior work
    - Ploton et al. (2020): spatial CV addresses spatial leakage; RPPT addresses
      label leakage — they are complementary, both necessary
    - Jucker et al. (2017) acknowledged label-geometry correlation; RPPT
      quantifies its consequence systematically

4.4 Extension to deep learning (hypothesis, not result)
    - Boundary-edge-density mechanism is architectural: any model computing
      per-crown polygon means will exhibit same proxy behavior
    - CNN/ViT: mechanism differs (activation map scaling), but RPPT applies at
      the prediction level — LSI testing is a testable hypothesis

4.5 Limitations
    1. Single site (GKVK): metric values are GKVK-specific; mechanism is general
    2. Jucker labels only: scope limited to imagery-derived allometric targets
    3. RF/Ridge only: deep learning extension is untested
    4. json_exg_mean: annotation leakage confound not resolved
    5. Non-linear proxies: PDS is linear; non-linear size mediation requires MI test
    6. Statistical power: allometric residual signal < R²=0.005 is undetectable

---

## Section 5 — Conclusions

Three sentences:
1. Gabor texture features achieve R²=0.715 on Jucker-derived AGB but R²=−0.002
   on allometric residuals, confirming complete size-proxy behavior (LSI=1.000).
2. The boundary-edge-density mechanism provides an analytical derivation of this
   result, explaining why per-crown Gabor means are geometrically equivalent to
   noisy crown-area estimates at all tested spatial scales.
3. The four diagnostic metrics (PDS, RBIS, LSI, GRI) and open-source RPPT
   protocol enable any ITC AGB study to separate genuine spectral prediction from
   allometric tautology before publication.

---

## References (target: 25–35 for GRSL letter)

Core references:
- Jucker T. et al. (2017) Glob. Change Biol. 23:177–190
- Ploton P. et al. (2020) Nature Communications 11:5373
- Zhen Z. et al. (2016) RSE 173:418–429
- Li W. et al. (2012) RSE 125:447–455
- Lindeberg T. (1998) Int. J. Computer Vision 30:117–154
- Chave J. et al. (2014) Glob. Change Biol. 20:3177–3190
- Fassnacht F.E. et al. (2016) RSE 186:64–87
- Kaartinen H. et al. (2012) RSE 123:246–262
- Mohan M. et al. (2021) Forests 8(9):340
- Singh et al. (2010) Urban Forestry & Urban Greening 9:289–294

---

## Supplementary Material

S1. Complete Python implementation of PDS, RBIS, LSI, GRI
    → src/evaluation/leakage_metrics.py (open source, this repository)

S2. RPPT practitioner checklist (5-step flowchart)
    → Appendix to this document

S3. Crown detection pipeline technical details
    → outputs/gkvk/reports/ (reproducible outputs)

S4. Full feature correlation table (51 features × area, AGB, residuals)
    → outputs/gkvk/reports/leakage_diagnostics.json

---

## RPPT Practitioner Checklist (5 Steps)

```
Step 1: Compute r(AGB_label, crown_area)
        If |r| > 0.90 → proceed with RPPT (allometric leakage risk)
        If |r| < 0.90 → standard R²/RMSE sufficient

Step 2: Fit allometric baseline
        log(AGB) = a + b·log(area) [+ c·log(diam)]  via OLS
        Record R²_allom and residual std

Step 3: For each feature (or feature group):
        Compute PDS = r²(f, area) / r²(f, AGB)
        Compute RBIS = max(r²(f, residuals), 0)
        Flag as PROXY if PDS > 0.80

Step 4: Train model on full feature set; run 5-fold CV:
        Compute R²_raw (on AGB label)
        Compute R²_resid (on allometric residuals)
        Compute LSI = 1 − max(R²_resid, 0) / max(R²_raw, ε)

Step 5: Report in paper:
        If LSI > 0.80: "Model exhibits substantial allometric leakage (LSI=X).
        R²=Y reflects prediction of allometric geometry, not independent
        spectral AGB skill."
        If LSI < 0:    "Model predicts genuine AGB variance beyond allometric
        geometry (LSI=X). Spectral R²_resid = Y."
```
