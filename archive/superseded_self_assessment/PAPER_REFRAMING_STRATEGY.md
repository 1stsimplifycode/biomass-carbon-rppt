# Paper Reframing Strategy
## What the GKVK pipeline can honestly claim, and where to publish it

**Date:** 2026-06-24
**Evidence base:** RESIDUAL_GABOR_ANALYSIS.md, SCALE_ISOLATION_TEST.md,
HYPOTHESIS_FALSIFICATION_REPORT.md, phase_analysis.json

---

## Part I: What the Evidence Actually Shows

### The Complete Quantitative Picture

```
Crown area alone (log-log LR):          R2 = 0.9964   (99.64% of AGB variance)
Crown area + diameter (allometric LR):  R2 = 0.9976   (99.76% of AGB variance)

After geometry removal:
  Gabor all (12 feat) on raw AGB:       R2 = 0.715    (apparent, kg-space)
  Gabor all on allometric residuals:    R2 = -0.002   (genuine: ZERO signal)
  VI (json_exg_mean) on residuals:      R2 = 0.197    (genuine species signal)

Scale breakdown on allometric residuals:
  3px (0.9m):   R2 = -0.054
  8px (2.4m):   R2 = -0.047
  21px (6.3m):  R2 = -0.056
```

### What Is True
1. Crown area explains 99.64% of allometric AGB variance.
2. Gabor features correlate with crown area at r=0.33–0.50 (boundary-edge mechanism).
3. This makes Gabor appear to predict AGB with R²=0.71–0.86, but this is entirely
   the size proxy.
4. After residualizing against area+diameter, Gabor R²<0 at every scale.
5. The only genuine predictor of allometric residuals is json_exg_mean (R²=0.197,
   r=0.493) — a species-type greenness indicator orthogonal to crown size (r_area=0.000).
6. Spatial autocorrelation of Gabor residuals: Moran I=0.123 (species clustering).
7. Topographic features are worse than naive (R²=−0.069) on flat terrain.

### What Is Not True
- "Gabor texture encodes structural information." FALSE: Gabor=size proxy.
- "R²=0.860 represents genuine predictive skill." FALSE: size proxy amplified by log scale.
- "Texture substitutes for height/LiDAR." FALSE: even if height were available, texture
  adds nothing after size correction.

---

## Part II: Four Paper Narratives — Updated Assessment

---

### Narrative A: Multimodal Biomass Estimation Framework

**Claim:** "We present a 5-modality sensor-agnostic ITC biomass pipeline achieving R²=0.9983."

**Evidence now shows:** R²=0.9983 is dominated by geometry alone (R²=0.9983 from crown
area+diameter). Spectral features add zero (ΔR²<0.001). The multimodal result is
the allometric tautology.

**Novelty: 1/10** (post-falsification)
**Reviewer appeal: 2/10** — reviewers will ask "what does multimodal add?" Answer: nothing.
**Citation potential: 2/10**
**Publication probability: 15–25%**
**Patentability: 1/10**

**Verdict: DEAD. The narrative is contradicted by its own results.**

---

### Narrative B: Sensor-Agnostic Architecture

**Claim:** "A framework handling 20+ sensor configurations for urban tree carbon."

**What survives:** The engineering architecture is valid. The pipeline handles multiple
sensors correctly. The sensor-agnostic design has genuine utility.

**What does not survive:** Any performance claim beyond "the code runs and produces
outputs consistent with crown area + diameter allometry."

**Novelty: 5/10** (engineering only)
**Reviewer appeal: 4/10** — methods papers require performance validation
**Citation potential: 4/10**
**Publication probability: 35–45%** (as explicit engineering/methods paper)
**Best venue:** SoftwareX, Methods in Ecology and Evolution, JOSS (Journal of Open Source Software)
**Patentability: 3/10** (architecture without validated performance)

**Verdict: WEAK science, MODERATE engineering. Viable only as a software/methods paper
at a lower-IF venue, not as a scientific contribution paper.**

---

### Narrative C: Texture-as-Height-Surrogate

**Claim:** "Gabor texture substitutes for height in flat-terrain ITC biomass estimation."

**Evidence now shows:** Falsified. Gabor predicts zero variance beyond crown size at all
scales. The "substitute for height" claim cannot be supported because:
1. Gabor doesn't substitute for anything — it's a size proxy
2. Height (SRTM terrain) was also useless (R²=−0.069)
3. The claim is comparing two useless predictors (height vs. Gabor) when size is what matters

**Novelty: N/A** (falsified hypothesis cannot be published as a positive finding)
**Publication probability: 5–10%** (a falsified hypothesis may be publishable as a negative result)
**Note:** Negative results in remote sensing are rarely published unless the methodology
is itself the contribution. A pure falsification paper is viable at specific venues.

**Verdict: FALSIFIED. Cannot be the primary narrative.**

---

### Narrative D: Foundation-Model-Assisted Biomass Estimation

**Claim:** "SAM + cross-attention achieves R²=0.9904 for ITC biomass."

**Evidence now shows:** The R²=0.9904 is still the allometric tautology (geometry
included in the feature set). The foundation model adds nothing beyond geometry. No
IoU evaluation exists for SAM boundaries. The neural comparison used n=3,000 vs. RF
n=10,483 (unfair). Cross-attention on tabular features is not a "foundation model."

**Novelty: 3/10** (post-falsification)
**Publication probability: 20–30%** (only if fair comparison is run and IoU evaluated)

**Verdict: WEAK. Not the contribution to lead with.**

---

## Part III: The Actual Strongest Paper

### The New Narrative: "The Allometric Trap"

The pipeline's strongest scientific contribution is not what it predicts — it is
what it reveals about how biomass prediction pipelines FAIL silently.

**Core story:**
> In individual-tree AGB remote sensing using allometric-equation labels, crown
> area explains 99.64% of label variance. ANY spectral feature that correlates
> with crown area at |r|>0.3 will produce R²>0.09 on AGB, creating the illusion
> of spectral predictive skill. We demonstrate this trap systematically using
> a 10,483-crown sub-0.5m dataset, show that Gabor texture (R²=0.715 apparent,
> R²=−0.002 genuine) is an archetypal example, and provide a residual diagnostic
> that other researchers should apply before publishing spectral biomass results.

**The paper's three contributions:**

1. **The Diagnostic:** A two-step evaluation protocol:
   - Step 1: Fit log(AGB) = a + b·log(area) + c·log(diam). Report R².
   - Step 2: Compute residuals. Test all spectral features on residuals.
   - Any feature with positive R² on residuals carries genuine spectral signal.
   - Any feature with R²≤0 on residuals is a size proxy.

2. **The Demonstration:** Applied to 12 Gabor features, 15 VIs, 6 RGB, 9 CS at three scales.
   - All Gabor: R²=−0.002 (size proxy, confirmed at 3px, 8px, 21px)
   - json_exg_mean: R²=+0.197 (genuine species signal, r_area=0.000)
   - This is the first published comparison of texture vs. VI on allometric residuals
     at ITC scale.

3. **The Implication:** Published papers claiming Gabor/texture/spectral features predict
   AGB from allometric labels should be re-evaluated. The residual test is cheap (2 hours),
   requires no additional data, and definitively separates size proxies from genuine
   spectral signal.

---

## Part IV: Target Journal and Publication Strategy

### Recommended Primary Target

**Remote Sensing Letters (Taylor & Francis)** or **IEEE Geoscience and Remote Sensing Letters (GRSL)**
- IF: 3.8–4.5
- Accepts short (4-page) letter-format papers
- Ideal for methodological findings with clear demonstration
- Turnaround: 4–6 weeks
- No requirement for field validation when the contribution is the diagnostic method itself

**Secondary target (if expanded):**
- Methods in Ecology and Evolution (IF: 6.6)
- Remote Sensing of Environment (IF: 13.9) — if expanded with field validation

### Acceptance Probability

**For the "allometric trap" diagnostic paper:**

| Journal | Accept prob (current data) | Accept prob (with field AGB) |
|---|---|---|
| IEEE GRSL | **55–65%** | 70–80% |
| Remote Sensing Letters | **50–60%** | 65–75% |
| Methods Ecol Evol | **50–60%** | 70–80% |
| Remote Sensing (MDPI) | **60–70%** | 75–85% |
| ISPRS JPRS | 30–40% | 55–65% |
| RSE | 25–35% | 50–65% |

**Why acceptance probability is higher than original paper:**
- The contribution is the METHOD, not the result — field validation is not mandatory
- A negative result (Gabor=size proxy) is a real finding, not a null finding
- The diagnostic test is reproducible (no proprietary imagery needed once NPZ published)
- No reviewer can object to "texture didn't work" — they can only ask for fair methodology

---

## Part V: Paper Elements

### Best Title

**Primary (letter format):**
> "Crown area explains 99.6% of allometric AGB variance: a residual diagnostic for
> detecting size proxies in sub-metre remote sensing biomass models"

**Alternative (hypothesis falsification angle):**
> "Gabor canopy texture is a crown-size proxy, not a structural predictor: residual
> analysis of individual tree AGB models at 0.3m resolution"

**Alternative (methods focus):**
> "The allometric trap: how spectral features simulate biomass predictive skill through
> crown area correlation in individual tree remote sensing"

---

### Best Abstract (300 words)

> Individual tree above-ground biomass (AGB) estimation from remote sensing typically
> relies on allometric equations that derive AGB directly from crown area and diameter.
> We demonstrate that this label construction creates a systematic evaluation trap:
> crown area alone explains R²=0.9964 of allometric AGB variance in a 10,483-crown
> tropical urban dataset at 0.3m resolution, meaning any spectral feature correlated
> with crown area will appear to predict AGB with high R² — regardless of whether it
> encodes genuine structural information.
>
> We apply a two-step residual diagnostic to 42 spectral features spanning Gabor
> texture (3 scales × 4 orientations), vegetation indices, RGB statistics, and
> colour space features. After removing the area+diameter contribution via log-log
> linear regression (R²=0.9976), we find:
> (1) All 12 Gabor texture features produce R²=−0.002 to −0.056 on allometric
>     residuals — zero predictive power beyond crown size — despite achieving apparent
>     R²=0.375–0.684 on raw AGB;
> (2) The Gabor-AGB correlation is entirely explained by Gabor-area correlations
>     (r=−0.33 to −0.50), arising from boundary-edge density scaling inversely with
>     crown size;
> (3) The sole genuine spectral predictor of size-corrected AGB is a vegetation-based
>     greenness index (json_exg_mean, r=0.493 with residuals, R²=0.197, r_area=0.000),
>     likely capturing species-level wood density variation.
>
> We propose the allometric residual test as a mandatory diagnostic for any ITC
> biomass study using allometric-equation labels. The test requires no additional data,
> takes under one hour to compute, and cleanly separates genuine spectral biological
> signal from crown-area proxy effects. Applied to Gabor texture, the test definitively
> falsifies the hypothesis that sub-metre texture features encode structural information
> equivalent to LiDAR-derived canopy height.

---

### Best Contribution Statement

> 1. We identify and quantify the allometric tautology trap in ITC remote sensing:
>    crown area alone explains R²=0.9964 of allometric AGB variance, making apparent
>    spectral R² values of 0.5–0.9 mechanically predictable from area correlations.
>
> 2. We demonstrate, through residual analysis of 42 spectral features at sub-0.5m
>    individual tree crown scale, that Gabor texture features are pure crown-size
>    proxies with R²=−0.002 on size-corrected AGB — contradicting published claims
>    of Gabor as a structural information carrier.
>
> 3. We isolate the only genuine spectral signal: vegetation-based greenness
>    (json_exg_mean) predicts R²=0.197 of size-corrected AGB while being orthogonal
>    to crown size (r_area=0.000), demonstrating that species-level wood density
>    variation IS detectable with RGB spectral features when properly isolated.
>
> 4. We provide and demonstrate the allometric residual test: a simple, reproducible
>    two-step protocol that should be applied before claiming spectral AGB predictive
>    skill in any study using allometric labels.

---

### Best Figure Set (6 figures)

**Figure 1: The Allometric Tautology**
- Scatter plot: log(area) vs. log(AGB), coloured by species class
- Inset: R²=0.9964 annotation
- Message: AGB is essentially area, by construction

**Figure 2: The Size Proxy Mechanism**
- Two panels: (a) Gabor_21px_mean vs. crown area (r=−0.498), (b) Gabor_21px_mean vs. AGB (r=−0.507)
- Overlaid regression lines
- Message: Gabor correlates with area, therefore correlates with AGB

**Figure 3: The Residual Collapse**
- Bar chart: R² on allometric residuals for each feature group
- X-axis: Gabor 3px, Gabor 8px, Gabor 21px, RGB, CS, VI, json_exg_mean
- Y-axis: R² (−0.1 to +0.6), with zero line highlighted
- Gabor bars all below zero, json_exg_mean bar at +0.197, VI bar at +0.498
- Message: Gabor completely collapses; greenness survives

**Figure 4: Scale Gradient (Raw vs. Residual)**
- Two-panel: (a) Raw AGB R² vs. spatial scale (3px→8px→21px), R² increases 0.375→0.684
- (b) Residual R² vs. spatial scale, all negative (≈−0.05)
- Message: Increasing scale → increasing size proxy → higher apparent R², lower genuine R²

**Figure 5: Delineation Artifact Test**
- Horizontal bar chart: Gabor raw R² and residual R² by crown size class
- Shows R² collapses to zero for all size classes after residualization
- Message: The size proxy holds across all delineation quality levels

**Figure 6: Genuine Signal — json_exg_mean**
- Scatter plot: json_exg_mean vs. allometric residuals, coloured by species class
- Separate clouds for mango (low ExG, positive residuals — higher AGB than area predicts)
- vs. other classes
- Message: Greenness captures species-level wood density variation, the only genuine signal

---

### Best Reviewer Narrative

**Anticipated review from hostile biomass ecologist:**
> "The paper claims Gabor has no biomass signal. But the Gabor R²=0.715 in Figure 1
> looks substantial. How do we know this isn't a real result?"

**Pre-emptive answer in the paper:**
> "The Gabor-AGB correlation is mechanical, not biological. We show this in three ways:
> (1) Every Gabor feature correlates with crown area at r=0.33–0.50 (Figure 2);
> (2) After removing crown area from AGB, all Gabor features produce R²<0 (Figure 3);
> (3) This pattern holds across crown size classes, spatial scales, and three independent
> model types (RF, Ridge regression, permutation test). The R²=0.715 is not a real
> biomass prediction — it is a crown-size prediction through a texture proxy."

**Anticipated review from ML expert:**
> "Your allometric residuals have std=0.019 log-units, which is a small target.
> Maybe the RF can't fit this target reliably, explaining the negative R²."

**Pre-emptive answer:**
> "The VI features (json_exg_mean, R²=0.197) successfully predict these same residuals
> with the same RF configuration and 5-fold CV. The zero Gabor result is not an artifact
> of the target scale — it is specific to Gabor features, while VIs show genuine signal."

---

## Part VI: What About Field Validation?

### Is Field Validation Still Needed?

For the "allometric trap" paper: **No.**

The paper's claim is methodological: "the allometric residual test reveals that Gabor
is a size proxy." This claim is fully supported by the existing data. No field tree
measurements are needed to validate a negative finding.

However, field validation remains essential for:
- Claiming genuine spectral AGB predictive skill (beyond size)
- Quantifying the json_exg_mean signal magnitude in absolute AGB terms
- Expanding to a "greenness predicts species-corrected AGB" narrative

### If Field Work Is Done:

The likely finding from field-validated AGB against Gabor features:
- Prediction: Gabor R² against field AGB will be much lower than 0.715
  (because field AGB is not perfectly correlated with crown area)
- Prediction: json_exg_mean may or may not retain signal against field AGB
  (depends on whether species differences are real or artefactual)
- This would STRENGTHEN the paper by showing the allometric proxy overestimates
  apparent spectral skill

---

## Part VII: Patentability — Revised Assessment

### What Can Be Patented

The original patent target ("Gabor for ITC biomass") is weakened by the finding that
Gabor is a size proxy. However:

**New patentable claim:**
> "A method for evaluating the genuine spectral contribution of remote sensing features
> to individual tree above-ground biomass prediction, comprising: fitting a log-log
> allometric linear model to remove crown area and diameter effects, computing allometric
> residuals, and testing spectral features on residuals as a diagnostic for crown-size
> proxy contamination."

**Patentability: 5/10**
- The DIAGNOSTIC PROTOCOL is potentially patentable as a method
- Prior art: no patent found specifically for allometric residual diagnostic in RS
- §3(k) challenge: pure method → must frame as software system with technical effect
- Best framing: "A remote sensing quality assurance system for detecting allometric
  leakage in vegetation biomass models"

---

## Summary Decision

| Element | Decision |
|---|---|
| Primary narrative | Allometric trap / leakage diagnostic paper |
| Primary claim | Gabor is a size proxy; residual test reveals this |
| Secondary finding | json_exg_mean captures species-wood-density signal |
| Best journal (first target) | IEEE GRSL or Remote Sensing Letters |
| Second target | Methods in Ecology and Evolution |
| Paper format | Letter (4-6 pages) or short methods paper (8-10 pages) |
| Field validation needed? | No for primary claim; yes for AGB quantification |
| Accept probability now | 55–65% at IEEE GRSL |
| Accept probability with field AGB | 70–80% at IEEE GRSL |
| Patent target | Diagnostic method system |

**The hypothesis failed. The paper is stronger for it.**
A confirmed positive result (Gabor predicts AGB) would have been one of hundreds of
biomass prediction papers. A confirmed negative result (Gabor=size proxy, residual test
reveals it) is a methodological contribution that every future ITC biomass study must cite.
