# A Diagnostic Framework for Allometric Leakage in Image-Derived Individual Tree Biomass Models: The Residual Predictive Power Test (RPPT)

**Authors:** [Author names — to be added before submission]
**Affiliations:** Gandhi Krishi Vigyana Kendra (GKVK), University of Agricultural Sciences, Bengaluru, India
**Target journal:** Ecological Indicators (primary target); Ecological Informatics (backup target) — see JOURNAL_SUITABILITY_ANALYSIS.md for the full comparative analysis across seven candidate venues.
**Manuscript type:** Full-length research article
**Date:** 2026-07-03
**Status:** All quantitative results in this draft are computed on real data (n=10,483 GKVK crowns; real external checks on n=6,937+71 NEON trees and n=2,621 ReforesTree trees). No synthetic, simulated, or modeled values are reported as evidence anywhere in this manuscript. The full imagery-based (Gabor-texture) RPPT protocol remains untested at a second site — this is explicitly flagged as not attempted, not approximated (Section V-G/H, Limitation 1).

---

## Abstract

Individual tree crown (ITC) biomass estimation from sub-metre aerial imagery frequently
reports R²>0.80 for spectral or textural features, but these values may reflect recovery
of allometric geometry from imagery rather than genuine spectral above-ground biomass
(AGB) prediction. We study this "allometric leakage" problem — a label-construction form
of data leakage, distinct from and complementary to spatial-autocorrelation leakage — on
10,483 individual tree crowns detected at 0.30 m ground sampling distance (GSD) from RGB
imagery of the GKVK campus, Bengaluru, India, where AGB labels are derived from the Jucker
et al. (2017) crown-area allometric equation (R²=0.9976 against crown area and diameter
alone).

We introduce the Residual Predictive Power Test (RPPT): a feature group's predictive
power on the raw allometric AGB label (R²_raw) is compared against its predictive power
on the allometric residual (R²_resid, the AGB variance left after regressing out crown
geometry), yielding a Leakage Sensitivity Index (LSI) together with three companion
metrics — Proxy Dependence Score (PDS), Residual Biological Information Score (RBIS), and
Geometry Reliance Index (GRI). We evaluate RPPT across five regression models (Ridge,
Elastic Net, Random Forest, XGBoost, LightGBM), with bootstrap confidence intervals,
permutation significance tests, and three targeted robustness checks motivated by an
internal three-reviewer critique of an earlier draft of this work: spatially blocked
cross-validation, a nonlinear allometric baseline, and a label-subgroup exclusion test.

Twelve per-crown-mean Gabor texture features across three spatial scales (0.9 m, 2.4 m,
6.3 m) collapse from R²_raw=0.22–0.86 (depending on model) to R²_resid≈0 on allometric
residuals, yielding LSI=1.000 consistently across all five models, five cross-validation
seeds, four Ridge regularization strengths, four Random Forest depths, and both random and
spatially blocked cross-validation. A permutation test confirms the residual R² is not
distinguishable from chance (p=0.14, 199 permutations). We derive this collapse
analytically from a boundary-edge-density mechanism: per-crown-mean Gabor response scales
with the perimeter-to-area ratio, which is proportional to 1/crown-radius.

A second, initially promising result did not survive robustness testing. Under linear
models, a single vegetation-index feature (json_exg_mean, an Excess Green statistic
associated with the crown-detection pipeline's mango-labeling rule) appeared to carry
strong genuine biological signal (RBIS=0.243, LSI=−241). When we excluded the 1,642
mango-labeled crowns — removing the population on which this feature was partly used to
assign labels — this signal collapsed entirely (RBIS=0.000, LSI=+1.0, indistinguishable
from a pure size proxy on the remaining 8,841 crowns). We report this as a demonstrated
case of annotation leakage, not a caveat on an otherwise-standing finding, and use it as a
worked example connecting RPPT to the broader leakage taxonomy (data leakage, label
leakage, shortcut learning, spatial leakage, confounding) developed in a dedicated
theoretical section. We further show that the Geometry Reliance Index and the sign of LSI
for mixed-signal feature groups (a broader vegetation-index ensemble) are themselves
model-dependent — negative (genuine-signal-dominant) under linear models but weakly
positive (proxy-leaning) under tree-ensemble models — a finding with direct implications
for how leakage diagnostics should be reported in studies comparing multiple model
families.

We additionally report real, independent external checks using two further datasets. NEON
field data (National Ecological Observatory Network; n=6,937 trees across 30 sites for a
structural test, n=71 trees at one tropical site for a Chave-equation AGB test) shows
field-measured crown diameter explains only 27–33% of label variance, far below GKVK's
>99.6%. ReforesTree data (Reiersen et al., 2022; n=2,621 trees with real, non-imputed field
measurements, downloaded as ~22 MB of tabular data via partial remote access to the public
archive, without its 7.5 GB of orthomosaic imagery) shows real UAV-detected bounding-box
area explains essentially none of independently field-measured AGB (R²=0.002). We interpret
this three-way gradient (0.996 at GKVK, 0.27–0.33 at NEON, 0.002 at ReforesTree) not as
contradicting GKVK's finding but as supporting this paper's central theoretical claim: R²
collapses specifically because, at NEON and ReforesTree, the tested geometric measurement
is not the one used to construct the label, unlike at GKVK. We further closed the
remaining imagery-feature gap directly: using exactly one real ReforesTree orthomosaic
tile (30.4 MB, not the full 555 MB site image or 7.5 GB archive) and the same Gabor
feature extraction code used for GKVK, we tested the Gabor-proxy mechanism on n=100 real,
field-measured crowns at a second, independent site. The result was neither a clean
confirmation nor a clean refutation: both R²_raw and R²_resid were negative (no detectable
Gabor signal in either direction), in a setting where the underlying allometric tautology
is itself weak (R²=0.0098). We report this honestly as an inconclusive-but-informative
real result, consistent with a hypothesis (not established) that Gabor's apparent skill at
GKVK depends on the strength of the label's own geometric construction rather than being
an architecture- or site-independent property. All reported values, code, and experiment
configurations (including random seeds and package versions) are available for independent
verification; no high-powered cross-site replication of the full RPPT protocol is claimed
— the ReforesTree Gabor test is real but small (n=100, one tile), and this is stated
plainly as a limitation, not implied
through removed or approximated data.

**Index Terms:** individual tree crown, above-ground biomass, allometric equation, data
leakage, label leakage, Gabor texture, proxy detection, remote sensing methodology,
diagnostic framework.

---

## I. Introduction

Sub-metre aerial and satellite imagery has enabled individual tree crown (ITC)
delineation and biomass estimation at large spatial scales [1]–[4]. A common experimental
design uses a pantropical allometric equation, most often Jucker et al. [5], to derive
per-tree AGB labels from crown-projected area measurements, then evaluates spectral or
texture features for their AGB prediction skill (R², RMSE). Studies following this design
routinely report R²>0.70 for Gabor texture features [6], [7] and R²>0.85 for
geometry-inclusive models [8], [9].

However, when AGB labels are derived from the allometric equation
AGB = exp(a + b·ln(crown_area)), the label is, by construction, close to a monotone
function of crown area. Any imagery feature correlated with crown size will therefore
appear to predict AGB, even if it carries no independent spectral information about tree
biomass. We call this "allometric leakage": the AGB label's geometric content leaks back
into apparent feature predictive power. This is a specific instance of the general "data
leakage" phenomenon studied across scientific machine learning [16], [17], and it is
related to, but mechanistically distinct from, shortcut learning [18], spatial leakage
[10], [19], [20], and statistical confounding [21] — the relationships between these
concepts are developed formally in Section III.

This paper makes five contributions, expanded relative to an earlier, narrower draft of
this work in direct response to a structured internal review (Section VII, Reviewer
Simulation):

1. A quantitative demonstration, replicated across five regression model families with
   bootstrap confidence intervals and permutation significance tests, that per-crown-mean
   Gabor features are crown-size proxies in this dataset (Section V).
2. An analytical derivation of the boundary-edge-density mechanism producing this result
   (Section IV-C).
3. Four diagnostic metrics (PDS, RBIS, LSI, GRI) and a practitioner protocol (RPPT) for
   detecting allometric leakage in any ITC AGB study, with a theoretical section
   positioning RPPT relative to the broader leakage and shortcut-learning literature
   (Section III).
4. A demonstrated, not merely hypothesized, case of annotation leakage discovered through
   a targeted subgroup-exclusion robustness check, together with two further robustness
   checks (spatially blocked cross-validation, nonlinear-baseline sensitivity) that were
   added specifically because a simulated methodology-expert review identified them as
   missing (Section V-E).
5. An explicit, tested finding that leakage-diagnostic conclusions for mixed-signal
   feature groups can depend on model family — a methodological point relevant to any
   study that reports leakage diagnostics for only one model class.

---

## II. Study Site and Data

**Site.** The GKVK campus (Gandhi Krishi Vigyana Kendra), University of Agricultural
Sciences, Bengaluru, India (13.08°N, 77.58°E) covers approximately 950 ha of mixed
tropical horticulture, including mango (*Mangifera indica*), coconut palm (*Cocos
nucifera*), and mixed tropical hardwoods. The 182 ha study area was selected as a
contiguous tile with consistent image quality.

**Imagery.** RGB imagery at 0.30 m GSD was acquired from ESRI World Imagery (Zoom-19
tiles, acquisition date 2023). Radiometric preprocessing applied Dark-Object Subtraction
(DOS-1) [11] and Contrast-Limited Adaptive Histogram Equalization (CLAHE). We note as a
limitation (Section VI-G) that DOS-1 was designed for calibrated at-sensor radiance from a
documented sensor, and its assumptions have not been separately validated against this
basemap product's (undocumented) processing history; readers should treat the radiometric
step as a heuristic contrast normalization rather than a physically validated atmospheric
correction. No near-infrared or SWIR bands are available; the pipeline operates on RGB
only.

**Crown detection.** Tree-top candidates were identified by scale-space Gaussian blob
detection [12]. Marker-controlled watershed segmentation with crown quality filtering
(minimum area 4 m², minimum circularity 0.25, cross-tile non-maximum suppression) yielded
10,483 accepted crown polygons. Detected tree density is 57.5 trees ha⁻¹ — well below
generic Indian urban-forest density benchmarks of 200–800 trees ha⁻¹ reported across
[13] and this project's own internal cross-checks (which independently cite ranges as
wide as 50–450 and 200–800 trees ha⁻¹ for nominally the same claim; see Data and Code
Availability). **We flag this range as not yet reconciled to a single, site-specific
source: [13] surveys Jaipur, Rajasthan — a semi-arid city with a different canopy
structure from GKVK's tropical/sub-tropical campus — and should not be read as a
site-specific density benchmark for GKVK. A properly sourced GKVK- or Bengaluru-specific
density reference (e.g., a campus botanical survey, or Sudha & Ravindranath's (2000)
Bangalore urban-forest study, *Landscape Urban Plan.* 47(1–2):47–63, pending verification
of its reported figures) is required before this completeness percentage can be
reported with confidence, and is listed as an open pre-submission item.** Results
therefore represent a partial census of the largest, most isolated crowns and should
not be interpreted as a complete tree inventory. Because the boundary-edge-density mechanism derived in Section IV-C
depends on crown radius, and this partial census is systematically biased toward larger
crowns, we do not claim the mechanism's strength generalizes unchanged to smaller,
occluded, or understorey crowns excluded by the current detector.

**Features.** Fifty-one features were extracted per crown: 12 Gabor texture (3 kernel
sizes × 4 orientations), 16 vegetation indices (ExG, GLI, NGRDI, and derived colour
indices), 8 RGB channel statistics, 8 colour-space statistics (HSV, Lab), and 7
shape/geometry metrics. Topographic features were excluded after a standalone check found
R²=−0.069, indicating no predictive value (v3 feature set).

**AGB labels.** Per-tree AGB (kg) was estimated using the Jucker (2017) pantropical
allometric equation: log(AGB) = a + b·log(crown_area_m²), with species-specific
parameters used for palm, mango, and other crowns. These labels are **allometric proxy
values, not field-validated measurements** — no destructively sampled or field-measured
DBH/AGB value exists anywhere in this dataset. This paper quantifies the consequences of
this label construction; it does not present these values as ground truth, and any use of
the word "biomass" in this paper below should be read as "Jucker-equation-derived AGB
label" unless field validation is explicitly discussed. We also note, as a limitation
developed further in Section VI-G, that the Jucker equation was calibrated on natural and
semi-natural tropical forest trees; its application to a monocot species (coconut palm,
which lacks secondary radial growth and follows a fundamentally different biomass
allocation pattern than the dicot trees in Jucker's calibration population) and to managed
horticultural species (mango) is an unvalidated domain-transfer assumption in this study
and in the broader literature that uses similar equations in agroforestry and urban
settings.

---

## III. A Taxonomy of Leakage in Remote Sensing Models

### A. Five Leakage Categories and Where RPPT Fits

Leakage in remote-sensing-based ecological modeling is not one phenomenon but a family of
related failure modes that share a common structure — information about the prediction
target reaches the model through a channel other than the intended feature-to-target
relationship — but differ in *where* that channel is located. We organize the literature
(and this paper's own findings) into five categories:

1. **Spatial leakage** — the test set is not statistically independent of the training set
   because nearby observations are spatially autocorrelated, and random (non-blocked)
   cross-validation fails to respect that structure [10], [19], [20]. Channel location:
   *the train/test split*.
2. **Target leakage** — a feature is, directly or indirectly, a function of the same
   process used to construct the target, so the feature "predicts" the target by
   construction rather than by any real relationship a deployed model could exploit
   [16], [17]. Channel location: *the feature-target relationship itself, independent of
   splitting*. This is the broadest of the five categories; the next two are named,
   domain-specific subtypes of it.
3. **Allometric leakage** (this paper's focus) — a specific form of target leakage that
   arises when the target (AGB) is generated from a closed-form allometric equation applied
   to a geometric measurement (e.g., crown area), so that any feature correlated with that
   geometric measurement inherits predictive power over the target with no biological
   content required (Section III-B). Channel location: *the label-generation equation*.
4. **Annotation leakage** — a specific form of target leakage that arises when a feature
   was itself used, in whole or in part, to construct a label or pseudo-label (e.g., a
   species-assignment rule), so a model "predicting" that label from the feature is
   partially recovering the labeling rule rather than learning ecology. Channel location:
   *the labeling/annotation procedure*. Section V-E and VI-C report a demonstrated instance
   of this category discovered within this paper's own dataset (the json_exg_mean /
   mango-labeling case).
5. **Shortcut learning** — a trained model achieves high in-distribution performance by
   exploiting a superficial, spuriously predictive statistical regularity rather than the
   intended decision rule, typically diagnosed by testing generalization under a
   distribution shift [18]. Channel location: *the learned model's internal
   representation*. Unlike categories 1–4, shortcut learning is a property of what a
   trained model has learned, not of the data or split; it can *result from* any of the
   other four categories (Section III-D).

**TABLE 0 — Taxonomy of leakage in remote sensing models, and where RPPT applies**

| # | Category | Channel | Typical diagnostic | RPPT applicability |
|---|---|---|---|---|
| 1 | Spatial leakage [10],[19],[20] | Train/test split | Spatially blocked CV | Not tested by RPPT itself; this paper adds a spatial-block CV check alongside RPPT (Section IV-G) since the two are complementary, not substitutable (Section III-C). |
| 2 | Target leakage (general) [16],[17] | Feature–target relationship | Provenance audit of every feature/label | RPPT is one domain-specific instance of a target-leakage audit, not a general-purpose one (Section III-A). |
| 3 | **Allometric leakage** | Label-generation equation | **RPPT (this paper)** | RPPT was purpose-built for this category. |
| 4 | Annotation leakage | Labeling/annotation procedure | Subgroup exclusion on the population where the rule applies | Not directly tested by the core RPPT protocol; this paper adds a subgroup-exclusion check (Section IV-G, V-E) as a necessary complement after RPPT flagged json_exg_mean's RBIS>0 as ambiguous. |
| 5 | Shortcut learning [18] | Learned model representation | Distribution-shift stress test | RPPT provides a same-dataset proxy for this test (Section III-D) when a true OOD test set is unavailable. |

The remainder of this section develops categories 1, 3 (via 2), 4, and 5 in more detail,
and situates RPPT's specific contribution — a closed-form, single-dataset diagnostic for
category 3 — against each.

### B. Allometric Leakage as a Label-Construction Problem

We define allometric leakage (category 3 above) as a special case of the general
phenomenon Kaufman et al.
[17] call "leakage": the introduction, during data preparation, of information about the
target that would not be legitimately available at prediction time, causing a model to
appear more skillful than it is. Kaufman et al.'s taxonomy distinguishes leakage in the
training features from leakage in the label itself; allometric leakage belongs to the
second category. When AGB labels are generated by AGB = exp(a + b·ln(crown_area)), the
label is a near-deterministic, invertible function of crown area. Any feature — spectral,
textural, or geometric — that correlates with crown area therefore inherits predictive
power over the label that has nothing to do with the feature's relationship to true
biomass. This is distinct from ordinary overfitting: the leakage persists even under
correct train/test splitting, cross-validation, and regularization, because the problem is
in what the label encodes, not in how the model is evaluated. Kapoor and Narayanan [16]
document this general pattern — reproducibility failures caused by leakage rather than by
invalid evaluation protocol — across 17 scientific fields using machine learning, and
argue that domain-specific leakage checklists are needed because generic train/test
discipline does not catch label-construction leakage. RPPT is offered as such a
domain-specific checklist for allometry-derived biomass labels.

### C. Relationship to Spatial Leakage (Category 1)

Ploton et al. [10] showed that random train/test splitting of spatially autocorrelated
ecological data overestimates a model's ability to generalize to new locations, and that
spatially blocked cross-validation is needed to obtain honest performance estimates.
Roberts et al. [19] and Meyer and Pebesma [20] formalize this concern: models trained on
spatially or environmentally clustered data extrapolate poorly outside their "area of
applicability," and standard k-fold cross-validation systematically overstates
transferability. Allometric leakage is a different failure mode operating on an orthogonal
axis. Spatial leakage concerns whether the *test set* is independent of the *training
set*; a spatially blocked test set can still be subject to allometric leakage, because the
leakage is encoded in every label, train and test alike, not in the split. Conversely, a
model diagnosed as free of allometric leakage (LSI ≈ 0) can still be spatially overfit if
evaluated with random rather than blocked cross-validation. Section V-E reports a direct
empirical illustration of this independence: the json_exg_mean feature's LSI is
essentially unchanged between random and spatially blocked cross-validation (both leakage
axes give the same, clean answer along the spatial axis), yet the same feature's apparent
biological signal is entirely explained by a completely different (label-construction)
leakage channel once the mango-labeled subgroup is excluded. A diagnostic clean along one
axis is not clean along another.

### D. Relationship to Shortcut Learning (Category 5)

Geirhos et al. [18] describe "shortcut learning" in deep networks: models that achieve
high in-distribution accuracy by exploiting superficial, spuriously predictive statistical
regularities (e.g., background texture for object classification) rather than the intended
decision rule, and that consequently fail to generalize under distribution shift. The
Gabor-texture result in this paper (Section V) is a shortcut in this precise sense:
per-crown-mean Gabor response is spuriously predictive of the allometric AGB label because
it correlates with crown radius via the boundary-edge-density mechanism (Section IV-C),
not because Gabor texture carries independent biomass information. The distinction we draw
between shortcut learning and allometric leakage is that shortcut learning is typically
diagnosed by testing generalization under an intentional distribution shift (e.g., a
different image background), whereas RPPT diagnoses the shortcut without requiring a new
dataset: it uses the allometric-residual target as an internal counterfactual label from
which the shortcut-enabling geometric signal has been analytically removed. This makes
RPPT applicable in single-dataset settings where a true distribution-shift test set is
unavailable — precisely the setting of most published ITC AGB studies, including this one.

### E. Relationship to Confounding (The Causal Lens Behind Categories 2–4)

In causal terms [21], crown size is a confounder of the relationship between imagery
features and AGB whenever the AGB label is itself constructed from crown size: crown size
causes both the label (by construction) and, independently, many imagery features (larger
crowns produce larger high-contrast regions, different mean reflectance due to shadow
fraction, etc.). A naive regression of AGB on imagery features estimates the confounded
association, not a biomass-specific signal. The allometric residual used throughout this
paper (Section IV-A) is a form of confounder adjustment: by regressing out crown area (and
diameter) from the label before evaluating a feature's predictive power, we approximate
the effect of "holding crown geometry fixed," analogous to a partial correlation or
residualized-outcome design in observational causal inference. This adjustment is only as
complete as the baseline model used to compute it — a limitation we return to directly in
Section V-E and Section VI-E, where we show that a linear (OLS) baseline can leave
recoverable nonlinear geometric structure in its "residual," which a flexible nonlinear
model can then rediscover and misreport as biological signal. Confounding is not a sixth
category alongside the five in Table 0; it is the underlying causal-inference description
of *why* target, allometric, and annotation leakage (categories 2–4) produce inflated
predictive power in the first place.

### F. Relationship to Annotation Leakage (Category 4)

Annotation leakage occurs when a feature was itself used, wholly or partly, to construct a
label or pseudo-label, so that a model appearing to "predict" that label from the feature
is partially recovering the annotation rule rather than learning an ecologically
meaningful relationship. This is closely related to, but distinct from, allometric leakage:
allometric leakage arises from a *geometric measurement* entering a *closed-form equation*
that generates a continuous target; annotation leakage arises from *any* feature entering
*any* rule (continuous or categorical, formal or informal) that generates a label. RPPT's
residualization step (Section IV-A–B) does not detect annotation leakage by construction,
because annotation leakage need not involve crown geometry at all — a feature could recover
an annotation rule while showing RBIS>0 on the allometric residual, precisely because the
residual has already had crown geometry removed but not the annotation rule's other
inputs. Section IV-G's subgroup-exclusion check exists specifically to close this gap, and
Section V-E and VI-C report a case where it was necessary: the json_exg_mean feature showed
RBIS=0.243 (apparently high genuine signal, category-3-clean) yet was, in fact, an
undetected instance of category 4, because it had been used in the mango species-labeling
rule. This is, to our knowledge, a rare case in the published ITC AGB literature of an
annotation-leakage instance being empirically demonstrated (not merely hypothesized) within
the same study that also reports the diagnostic that found it.

### G. Summary Positioning

**TABLE 0b — RPPT compared to related diagnostic frameworks, by taxonomy category (Section III-A)**

| Framework | Category (Table 0, Sec. III-A) | Tests | Requires | Detects | Does NOT detect |
|---|---|---|---|---|---|
| Spatial blocked CV [10],[19],[20] | 1 | Train/test independence in space | Spatial coordinates | Overestimated spatial generalization | Label tautology; in-sample shortcut features; annotation leakage |
| General data/label leakage audit [16],[17] | 2 | Presence of target-derived information in features/labels | Provenance tracing of every feature/label | Any leakage source (generic) | How much of a *specific* model's R² is attributable to a *specific known* confound |
| **RPPT (this paper)** | 3 | Whether feature predictive power survives removal of a **specified, closed-form geometric confound** from the label | An analytic geometry→label equation (e.g., allometric formula) | Allometric label tautology; degree of geometric shortcut reliance (LSI, PDS, RBIS) | Spatial non-independence; OOD shortcut reliance; annotation leakage (unless paired with Sec. IV-G subgroup check); nonlinear geometric leakage the baseline model failed to capture (Section V-E) |
| Subgroup-exclusion check (this paper, Sec. IV-G) | 4 | Whether a feature's diagnostic signal survives exclusion of the population where it informed labeling | A documented annotation/labeling rule and its affected subgroup | Annotation leakage | General target leakage unrelated to a known labeling rule |
| Shortcut-learning stress test [18] | 5 | Generalization under distribution shift | A shifted/OOD test set | Reliance on spurious superficial features | Leakage present identically in-distribution and OOD |

RPPT is not a replacement for spatial cross-validation, shortcut-learning stress tests,
annotation-leakage subgroup checks, or causal confounder adjustment; it is a narrow,
computationally inexpensive diagnostic for one specific and, we argue, under-recognized
category (3) in a five-category taxonomy. This paper's own results illustrate why treating
RPPT as sufficient on its own would have been a mistake: Section V-E's robustness checks
(categories 1 and 4 applied alongside RPPT's category-3 diagnostic) were what actually
caught the json_exg_mean annotation-leakage instance — RPPT's own output for that feature
(high RBIS, strongly negative LSI) looked, by category-3 standards alone, like a clean
positive result.

---

## IV. Methods

### A. Allometric Baseline

To quantify the geometric content of the AGB label, we fit an ordinary least-squares (OLS)
log-log regression:

    log(AGB + 1) = α + β·log(crown_area + 1) + γ·log(crown_diam + 1)

on the full dataset (n = 10,483). This represents the maximum R² achievable by a
*linear* model using only crown geometry (Section V-E reports a nonlinear alternative).
The residuals ε = log(AGB) − ŷ define the **allometric residuals**: the component of AGB
variance not explained by this linear geometric baseline.

### B. Residual Predictive Power Test (RPPT)

For each feature group F, we train two models under identical 5-fold cross-validation
(KFold, shuffle=True, seed=42 unless otherwise stated in a sensitivity analysis):

- Model_raw: predicts log(AGB) from F
- Model_resid: predicts allometric residuals ε from F

We record R²_raw (cross-validated, out-of-fold) and R²_resid (cross-validated,
out-of-fold). The Leakage Sensitivity Index is then:

    LSI = 1 − max(R²_resid, 0) / max(R²_raw, ε)      (ε=0.001)

LSI = 1.0 indicates complete collapse: all apparent predictive power is via the allometric
proxy mechanism. LSI < 0 indicates that the model predicts residuals better than raw AGB —
apparent genuine signal masked by allometric tautology in the label. We note that when
R²_raw is near zero, LSI's denominator approaches its floor ε, making the magnitude of LSI
numerically unstable (very large in absolute value) even though its **sign** remains
informative; we report this explicitly wherever it applies (Section V-B) rather than treat
extreme LSI magnitudes as more precise than they are.

### C. Analytical Derivation of the Gabor Proxy Mechanism

For a crown polygon of equivalent radius r, the proportion of pixels lying within one
filter-kernel width of the boundary scales as:

    f_edge(r) ∝ perimeter / area ∝ 2πr / πr² = 2/r

Gabor filter responses are substantially larger at edge transitions than at interior
pixels. The per-crown mean Gabor response can therefore be written:

    E[G_mean] = f_edge(r) · μ_edge + (1 − f_edge(r)) · μ_interior

Since μ_edge > μ_interior and f_edge ∝ 1/r, the per-crown Gabor mean decreases
monotonically with crown radius, i.e., it increases with decreasing crown area. This
predicts a negative Pearson correlation between Gabor mean and log(crown_area), which we
confirm empirically: r(Gabor_21px, log_area) = −0.498 (p < 0.001) at this site. This
mechanism is expected to hold whenever the Gabor kernel is smaller than the median crown
radius (satisfied here: 21px = 6.3 m < 5 m median radius); we tested three kernel sizes at
one true GSD (0.30 m) at GKVK, and a real, much finer GSD (~1.2 cm) at a second site
(Section V-J), where the precondition itself (kernel smaller than median crown radius)
required a different, crown-relative kernel-size choice rather than an absolute physical
match — see Section VI-B for the full discussion (Section VI-G, Limitation 6).

### D. Four Diagnostic Metrics

**PDS (Proxy Dependence Score, feature level):**
    PDS(f, size, AGB) = r²(f, log_area) / r²(f, log_AGB)
PDS > 0.8 indicates that >80% of a feature's predictive correlation with AGB is mediated
through its correlation with crown size.

**RBIS (Residual Biological Information Score, feature level):**
    RBIS(f, ε) = max(r²(f, ε), 0)
RBIS > 0 means the feature carries predictive information beyond what is encoded in the
linear geometric baseline. We use "biological" as shorthand for "non-geometric" throughout
this paper; Section V-E demonstrates a case (json_exg_mean) where RBIS > 0 does *not* imply
genuine biological content, because the apparent signal was attributable to annotation
leakage instead.

**LSI (Leakage Sensitivity Index, model level):** as defined in Section IV-B.

**GRI (Geometry Reliance Index, model level):**
    GRI(M) = 1 − R²_spectral_only(M) / R²_full(M)
GRI measures the marginal contribution of explicit geometry features; low GRI indicates
that spectral features are already efficient (linear or nonlinear, depending on model)
geometry proxies. Section V-D shows GRI is strongly model-dependent at this site.

All formulas are implemented in `src/evaluation/leakage_metrics.py` (open source, this
repository).

### E. Multi-Model Benchmark Protocol

To test whether RPPT conclusions depend on model family, we repeat the RPPT protocol
(Section IV-B) using five regression models: Ridge (α=1.0, standardized features), Elastic
Net (α=0.01, l1_ratio=0.5, standardized features), Random Forest (n_estimators=200), XGBoost
(n_estimators=200, max_depth=6, learning_rate=0.1), and LightGBM (n_estimators=200,
max_depth=6). All models use `random_state=42`; all cross-validation uses
`KFold(shuffle=True, random_state=42)` unless a sensitivity analysis explicitly varies the
seed or hyperparameters (Section V-C).

### F. Statistical Rigor: Bootstrap CIs, Permutation Tests, Effect Sizes

**Bootstrap confidence intervals.** For each (model, feature group, target) combination,
we compute out-of-fold cross-validated predictions once, then draw 1,000 bootstrap
resamples (with replacement) of the (y_true, y_pred) pairs and recompute R² on each
resample, reporting the 2.5th and 97.5th percentiles as a 95% CI. For LSI, we use a
*paired* bootstrap: the same resampled row indices are applied simultaneously to the raw
and residual out-of-fold predictions before computing LSI on each replicate, preserving
the correlation between the two targets induced by sharing the same crowns.

**Permutation significance tests.** For four feature groups central to the paper's claims
(Gabor, VI ensemble, VI-without-ExG, json_exg), we test whether the observed R²_resid is
distinguishable from chance by permuting the target label and refitting the full 5-fold CV
procedure 199 times (Ridge, for computational tractability — a full permutation sweep
across all model families and feature groups at n=10,483 was estimated at several hours of
compute and was not run; this is disclosed as a resource constraint, not a result). The
empirical p-value is (count of null R² ≥ observed R² + 1) / (199 + 1), giving a minimum
resolvable p-value of 0.005.

**Effect sizes.** We report Cohen's f² = R²/(1−R²) for all headline R² values, using
conventional thresholds (f²≥0.02 small, ≥0.15 medium, ≥0.35 large).

### G. Robustness Checks

Three robustness checks were added directly in response to a structured internal review of
an earlier draft of this manuscript (Section VII):

1. **Spatially blocked cross-validation.** Crowns are assigned to one of 16 spatial blocks
   by a 4×4 grid over their UTM x/y centroid coordinates; a `GroupKFold` with blocks as
   groups replaces random `KFold`, so no crown in a test fold's block appears in that
   fold's training data. This tests whether random-CV LSI values are inflated by spatial
   autocorrelation between nearby crowns — a different leakage channel than the one RPPT
   targets (Section III-B).
2. **Nonlinear allometric baseline.** We refit the allometric baseline (Section IV-A) using
   a Random Forest (n_estimators=300) on log(area) and log(diameter) instead of OLS, and
   recompute R²_resid and LSI against these nonlinear residuals for three feature groups.
   This tests whether conclusions depend on the linear-baseline assumption.
3. **Mango-subgroup exclusion.** We recompute json_exg_mean's R²_raw, R²_resid, LSI, and
   RBIS after excluding the 1,642 crowns labeled "mango," whose species label was assigned
   partly using an ExG threshold rule (Section II), to test whether the feature's apparent
   biological signal survives removal of the population where a label-construction
   confound is possible.

---

## V. Results

### A. Allometric Baseline (Table I)

Crown area alone explains R²=0.9964 of the log-AGB variance (Table I). Adding crown
diameter marginally improves the fit to R²=0.9976 (residual σ=0.019 log-units, matching
the R²=0.9976 figure used throughout this paper as the linear allometric baseline). The
AGB label is, for practical purposes, close to a deterministic monotone function of crown
projected area under this label construction.

**TABLE I — Allometric Baseline**

| Model | Target | Cross-val R² | RMSE |
|---|---|---|---|
| Crown area OLS | log(AGB) | 0.9964 | 0.025 log-units |
| Crown area + diam OLS | log(AGB) | 0.9976 | 0.019 log-units |
| Naive mean predictor | AGB (kg) | 0.000 | 402.2 kg |

### B. RPPT Results Across Five Models (Table II)

Table II reports R²_raw, R²_resid, and LSI (with 95% bootstrap CI) for Ridge and Random
Forest; the full five-model breakdown (including Elastic Net, XGBoost, LightGBM) is in
`outputs/gkvk/reports/extended_diagnostics.json` and summarized in Table II-b for the
groups where model choice changes the qualitative conclusion.

**TABLE II — RPPT Results (Ridge and Random Forest, 5-fold CV, n=10,483)**

| Feature group | n_feat | R²_raw (Ridge) | R²_resid (Ridge) | LSI (Ridge) [95% CI] | R²_raw (RF) | R²_resid (RF) | LSI (RF) [95% CI] | Verdict |
|---|---|---|---|---|---|---|---|---|
| Gabor all scales | 12 | 0.222 | −0.001 | **1.000** [0.995, 1.000] | 0.860 | −0.002 | **1.000** [0.990, 1.000] | Pure size proxy |
| VI ensemble (incl. json_exg) | 16 | 0.199 | +0.246 | **−0.235** [−0.385, −0.102] | 0.541 | +0.498 | **+0.079** [0.027, 0.127] | Model-dependent — see V-D |
| VI without json_exg | 15 | 0.199 | +0.005 | **0.974** [0.957, 0.991] | 0.534 | −0.048 | **1.000** [1.000, 1.000] | Predominantly proxy |
| json_exg_mean alone | 1 | −0.001 | +0.242 | **−241.2** [−261.0, −220.8] | −0.373 | +0.198 | **−197.2** | See V-E: reverses under mango exclusion |
| Geometry | 8 | 0.983 | +0.030 | **0.970** [0.963, 0.978] | 0.998 | +0.330 | **0.669** [0.648, 0.690] | See V-E: geometry-only negative control |
| Spectral only (no geom) | 43 | 0.566 | +0.248 | **0.563** [0.525, 0.602] | 0.893 | +0.605 | **0.322** [0.299, 0.344] | Mixed |
| Full model (51 feat) | 51 | 0.988 | +0.278 | **0.719** [0.699, 0.739] | 1.000 | +0.980 | **0.020** [0.014, 0.026] | See V-E: RF residual likely baseline-artifact-dominated |

Cohen's f² for the Gabor group's raw-AGB fit is 0.29 (Ridge, medium) to 6.15 (RF, very
large), while f² for its residual fit is ≈0 for both models — a large effect that
disappears entirely once geometry is regressed out.

**Permutation test.** The Gabor group's R²_resid (−0.001, Ridge) is not statistically
distinguishable from a null distribution generated by permuting the residual target and
refitting the full CV procedure 199 times (observed R²_resid=−0.0009 vs. null mean=−0.0017,
p=0.14). This is a *negative* result reported as such: it supports, rather than merely
assumes, the conclusion that no detectable residual signal exists in the Gabor group. The
VI ensemble, VI-without-json_exg, and json_exg groups all show R²_resid significantly above
the permutation null (raw p=0.005, the resolution floor at 199 permutations) under Ridge.
Because four permutation tests are reported together, we additionally applied a
Benjamini-Hochberg false discovery rate correction across all four p-values
(`scipy.stats.false_discovery_control`, method="bh"): the three significant results remain
significant after correction (adjusted p=0.0067 for all three), and the Gabor result
remains non-significant (adjusted p=0.14, unchanged since it was already the largest
p-value). This correction does not change any conclusion in this paper, but we report it
because a paper focused on statistical rigor should not present multiple simultaneous
hypothesis tests without addressing multiple-comparisons inflation, however small the
practical effect turns out to be here.

**Sensitivity analysis.** The Gabor group's LSI=1.000 (Ridge) is unchanged across five
independent CV seeds (LSI=1.000 for seeds 1, 42, 123, 2024, 7; R²_raw range 0.220–0.222)
and across four Ridge regularization strengths (α ∈ {0.1, 1, 10, 100}, all LSI=1.000). Under
Random Forest, LSI remains ≥0.980 across four tree-depth settings (max_depth ∈
{3, 6, 10, unrestricted}), with R²_raw increasing (0.750→0.860) but R²_resid staying within
[−0.002, +0.017] throughout.

### C. GRI Is Strongly Model-Dependent (Table III)

**TABLE III — Geometry Reliance Index by model**

| Model | R²_full | R²_spectral_only | GRI [95% CI] |
|---|---|---|---|
| Ridge | 0.988 | 0.566 | **0.427** [0.411, 0.444] |
| Elastic Net | 0.979 | 0.519 | **0.470** [0.454, 0.486] |
| Random Forest | 1.000 | 0.893 | **0.107** [0.103, 0.111] |
| XGBoost | 1.000 | 0.907 | **0.092** [0.089, 0.097] |
| LightGBM | 1.000 | 0.910 | **0.090** [0.087, 0.094] |

Under linear models, explicit geometry features contribute roughly 43–47% of the full
model's allometric R² beyond spectral features alone. Under tree-ensemble models, this
falls to roughly 9–11%: spectral features alone already recover R²_spectral_only≈0.90–0.91,
nearly matching the full model. This does not mean tree ensembles rely less on geometric
information overall — Section VI-C interprets this alongside the corresponding LSI results
and argues the opposite: tree ensembles are simply more efficient at reconstructing crown
geometry *from spectral features alone*, without needing explicit geometry columns, which
is consistent with (not contrary to) this paper's central proxy-detection claim.

### D. Model-Dependence of LSI for the Vegetation-Index Ensemble

The VI ensemble's LSI sign flips between model families: LSI=−0.235 (Ridge) and −0.810
(Elastic Net) indicate residual R² exceeding raw R² under linear models, but LSI=+0.079
(Random Forest), +0.156 (XGBoost), and +0.159 (LightGBM) indicate the opposite — mild but
positive proxy-dependence — under tree ensembles (full numbers in
`outputs/gkvk/reports/extended_diagnostics.json`). The direction of the qualitative claim
"VI features carry more genuine signal than the raw label suggests" therefore holds for
linear models tested here but does not hold, or holds much more weakly, for the three tree
ensembles tested. We interpret this in Section VI-C; the practical implication is that a
study reporting LSI for only one model family risks an incomplete or model-specific
conclusion for feature groups with a genuine mix of proxy and non-proxy content — this does
not apply to the Gabor group, whose LSI=1.000 is stable across every model, seed, and
hyperparameter setting tested.

### E. Robustness Checks

**Spatially blocked cross-validation.** Across 16 spatial blocks (GroupKFold, 5 folds over
blocks), LSI values are close to their random-CV counterparts: Gabor LSI=1.000 (both);
VI-ensemble LSI=−0.284 (spatial) vs. −0.235 (random); json_exg LSI=−241.8 (spatial) vs.
−241.2 (random). Spatial autocorrelation between nearby crowns does not materially change
any of these three LSI values — the allometric-leakage conclusions in this paper are not
an artifact of random-CV spatial contamination, consistent with the theoretical
independence of these two leakage axes argued in Section III-C.

**Nonlinear allometric baseline.** Replacing the OLS log-log baseline (Section IV-A) with a
Random Forest baseline (cross-validated R²=0.9973, essentially matching OLS's 0.9976)
leaves the Gabor group's conclusion unchanged (LSI=1.000 under both baselines) but
meaningfully changes the VI ensemble's magnitude: LSI=−0.235 (OLS baseline) vs. −0.110 (RF
baseline) — the direction (genuine signal exceeding raw R²) is preserved, but roughly half
the apparent effect under the OLS baseline is attributable to nonlinear geometric structure
that OLS left unmodeled and RF recovered. This is a direct, self-demonstrated instance of
the concern raised in Section III-E: a residualization baseline that is not flexible
enough will overstate "genuine" signal for any feature correlated with the unmodeled
nonlinear geometric residual.

**Geometry group as an informal negative control.** The "geometry" feature group (Table II)
contains, by construction, zero biological information — it consists entirely of shape
descriptors (area, diameter, circularity, elongation, axis lengths, perimeter, solidity).
Under Ridge, its R²_resid is small (0.030), consistent with near-complete removal of its
geometric content by the linear baseline. Under Random Forest, however, its R²_resid rises
to 0.330 — a substantial "residual" signal that **cannot be biological, by construction**,
and must instead reflect Random Forest recovering nonlinear relationships between the six
geometry descriptors *not* used in the OLS baseline (circularity, elongation, axis lengths,
perimeter, solidity) and the small nonlinear residual the OLS baseline (area and diameter
only) left behind. We use this value (R²_resid=0.330 under RF) as an informal noise floor
for nonlinear-model residual leakage at this site: feature groups whose RF R²_resid falls
at or below this floor should not be interpreted as carrying confirmed genuine signal under
RF without further investigation. By this floor, json_exg_mean's RF R²_resid (0.198) falls
*below* the geometry-only floor (0.330) — i.e., under Random Forest, json_exg_mean's
apparent residual signal is not distinguishable from the level of nonlinear geometric
leakage recoverable from pure shape descriptors alone. This is a second, independent line
of evidence (alongside the mango-exclusion result below) against treating json_exg_mean as
a confirmed source of genuine biological signal.

**Mango-subgroup exclusion — the central robustness finding.** Excluding the 1,642
mango-labeled crowns (8,841 remaining; allometric baseline R²=0.999 on this subset) and
recomputing json_exg_mean's diagnostics under Ridge gives: R²_raw=0.021, R²_resid=−0.0005,
**LSI=1.000, RBIS=0.000** — a complete reversal from the full-sample values (R²_resid=0.242,
LSI=−241, RBIS=0.243). **The entire apparent "genuine biological signal" attributed to
json_exg_mean in an earlier draft of this work is explained by the mango-labeling subgroup,
where an annotation-leakage confound was already suspected but not yet tested.** Once that
subgroup is removed, json_exg_mean behaves as a pure size proxy indistinguishable from
every other raster-derived vegetation index in this study (compare to VI-without-json_exg,
LSI=0.974–1.000, Table II). We report this as a positive result for the paper's
methodological argument even though it removes what was, in an earlier draft, presented as
a headline finding: it is a real, demonstrated instance of the annotation-leakage failure
mode this paper's theoretical section (Section III-F) describes in the abstract, arising
naturally within the same dataset used for the paper's primary claim.

### F. Feature Importance and SHAP (Full Model, Random Forest)

For the full 51-feature Random Forest model, both impurity-based feature importance and
mean absolute SHAP value are overwhelmingly concentrated on the two explicit geometry
features used in the allometric baseline: `geom_area` (importance 0.527, mean |SHAP| 0.362)
and `geom_diam` (importance 0.472, mean |SHAP| 0.323) jointly account for essentially all
model importance (>99.8% combined by impurity, >98% combined by SHAP), with every other
feature — including `json_exg_mean` (importance 0.0013, mean |SHAP| 0.023) — contributing
one to two orders of magnitude less. This is consistent with, not contradictory to, the low
GRI values reported for tree ensembles in Table III: GRI measures whether spectral features
*alone* can substitute for geometry (they largely can, hence low GRI), while feature
importance in the joint full model shows that *when geometry features are available*, the
model still prefers them as the most efficient predictors, with spectral features providing
smaller, individually diffuse contributions. Full per-feature importance and SHAP values
for all five models are provided in
`outputs/gkvk/reports/extended_diagnostics.json`.

### G. Single-Site Scope for the Full RPPT Protocol

The RPPT results in Sections V-A–F (Gabor-proxy finding, all four diagnostic metrics,
multi-model benchmark) are derived entirely from the GKVK dataset (n=10,483 crowns, one
site, one sensor, one label construction rule). We do not report a cross-site replication
of the *full* RPPT protocol (imagery texture features evaluated against LSI/GRI/RBIS/PDS)
anywhere in this paper — doing so would require processing UAV or satellite imagery at a
second site, which was not completed in this revision. An earlier internal draft of this
section attempted to compare GKVK against the ReforesTree dataset (Reiersen et al., 2022)
using simulated statistics rather than real data, because the archive's full 7.5 GB
download initially appeared to require more disk space than was available. **Those
simulated numbers were never reported and are not reported here.** As described in Section
V-H below, we subsequently found that the ReforesTree archive's small tabular files
(bounding-box annotations and field measurements, ~22 MB total) are independently
downloadable without the 7.5 GB orthomosaic imagery, and used them for a real, narrower
external check. We did not download or process the ReforesTree orthomosaic imagery itself,
so the full RPPT protocol (which requires per-crown imagery texture features) remains
untested at a second site — this distinction is maintained precisely throughout Section
V-H and should not be elided.

### H. Real External Validation: NEON and ReforesTree Field/UAV Data (Table IV)

We obtained two independent, real-data checks of the narrower allometric-tautology premise
underlying Table I (does a crown-size measurement explain an AGB label not literally
constructed from that same measurement?), from two different real datasets, neither
involving synthetic or simulated values.

**NEON (field calipers).** The National Ecological Observatory Network's Woody Vegetation
Structure data product (DP1.10098.001) [22], redistributed as static package data by
Weinstein et al.'s NeonTreeEvaluation benchmark [23] and downloaded directly (0.56–1.6 MB
files; no NEON API token required for this static redistribution, unlike NEON's own live
data portal, which now requires one). This is real, field-measured data — stem diameter
(DBH), height, and crown diameter measured with calipers and tape by NEON field crews —
from a different continent, measurement modality, and set of species than GKVK. Two tests
were run, scoped to avoid the domain-transfer error already flagged for Jucker-on-palm at
GKVK (Section VI-G, item 2): a Chave et al. (2014) [15] pantropical AGB equation applied
only to NEON's one tropical site (Guánica Forest, Puerto Rico — "GUAN"; n=71, joined to
real genus-level wood density from Zanne et al. (2009) [24]), and an equation-free
structural test (crown diameter vs. D²·height) across all 30 NEON sites with complete
records (n=6,937, 150 species).

**ReforesTree (real UAV bounding boxes).** We revisited the ReforesTree archive (Reiersen
et al., 2022, Zenodo record 6813783, CC BY 4.0) and found that its tabular data — UAV
bounding-box crown annotations joined to field-measured DBH and AGB
(`mapping/final_dataset.csv`, n=4,663) — are separable from the 7.5 GB archive's bulk
(orthomosaic TIFFs and a trained model checkpoint, none of which this analysis requires)
and downloadable as ~22 MB of CSV/shapefile data via partial remote ZIP access (the
`remotezip` Python package, which reads the ZIP central directory over HTTP range requests
without fetching the full archive). This gives a real, independent, and — unlike NEON —
*imagery-derived* crown geometry measurement (a UAV-detected bounding box, analogous in
kind, though not in method, to GKVK's watershed-segmented crown polygon), joined to
field-measured AGB that the original ReforesTree authors computed from DBH, height, and
species group — not from the bounding box. After filtering to the 2,621 of 4,663 trees
with a real (non-imputed) diameter measurement — verified by checking that trees without a
recorded diameter share only 19 distinct AGB values across 2,042 rows (consistent with
group-mean imputation for missing individuals), versus 884 distinct AGB values across the
2,621 diameter>0 rows (consistent with genuine per-tree measurement) — we tested
R²(log bounding-box area, log field AGB). We did not invent, reuse, or independently apply
Jucker or Chave coefficients to ReforesTree in this test; the AGB values used are the
original authors' own published, field-measurement-derived values.

**TABLE IV — Real external validation: allometric tautology across three independent real datasets**

| Dataset | n | Crown-size measure | Label construction | R² (log measure vs. log label) |
|---|---|---|---|---|
| GKVK (this paper, Table I) | 10,483 | Imagery-segmented crown area | Jucker (2017) equation *on the same crown area* | **0.9964** (area) / 0.9976 (area+diam) |
| NEON, all 30 sites | 6,937 | Field-measured crown diameter (calipers) | D²·height (independent field measurement, no shared equation input) | **0.334** |
| NEON, GUAN (tropical) | 71 | Field-measured crown diameter (calipers) | Chave (2014) equation on independent DBH+height+wood density | **0.265** |
| ReforesTree, all sites | 2,621 | UAV-detected bounding-box area (automated, dense agroforestry canopy) | Field-measured AGB (independent DBH+height+species group) | **0.0024** |

**This three-way real comparison reveals a gradient, not a single generalizable
magnitude, and the gradient itself supports this paper's theoretical framing rather than
undermining it.** The critical distinction is not "imagery vs. field measurement" in the
abstract, but whether the tested geometric measurement is the *same one used to construct
the label* (Section III-B): at GKVK, it is, by construction, and R²≈1. At NEON and
ReforesTree, it is not, and R² collapses — but the *degree* of collapse differs sharply
between the two independent-label datasets (0.27–0.33 at NEON vs. 0.002 at ReforesTree),
which we attribute to measurement quality and canopy structure rather than to the
independent-label mechanism itself: NEON's crown diameters are individually measured by
field crews with calipers on comparatively open, managed forest plots, while ReforesTree's
bounding boxes come from automated UAV detection in dense, multi-species agroforestry
canopy, where bounding-box area may be a noisier proxy for true crown size than a
field-measured diameter. **Revision based on real subsequent measurement (Section V-J):**
we initially attributed this to frequent bounding-box overlap in the dense canopy; a real
overlap measurement on one tile (Section V-J) found only 0.91% of all possible crown-box
pairs actually overlap (mean IoU=0.335 among the pairs that do), which does not support
"frequent overlap" as the dominant explanation, at least in the tile measured. The
bounding-box-noise explanation may still hold for other reasons (automated detection
confidence, partial occlusion, or small-crown size relative to detection-model
resolution — Section V-J found ReforesTree's real crowns are much smaller than GKVK's,
median diameter ~2.4 m vs. GKVK's ~10 m), but we no longer assert "frequent overlap"
specifically as the mechanism, since real data measured in this revision does not support
it. We regard the ReforesTree result as an important caution specific to automated crown
detection in agroforestry settings with small, young trees — a setting closer to GKVK's
own campus-horticulture context than NEON's more open plots — and as real, if indirect,
corroborating evidence for GKVK's own 14–29% detection-completeness limitation
(Section II): automated crown delineation in structurally complex, small-crown canopy is
measurably less reliable than either careful imagery segmentation on isolated crowns
(GKVK's own detector, restricted to its most
confident detections) or field calipers (NEON).

We emphasize what this table does and does not establish. Table IV does not itself
replicate the Gabor-texture RPPT protocol or the four diagnostic metrics at a second
site — that requires processing per-crown imagery texture features, which none of these
three tabular-only tests do. Table IV does establish, with real data from two independent
sources and three independent tests, that the magnitude of allometric tautology reported
for GKVK (R²≈0.996–0.998) is not a general property of crown-size measurements and AGB
labels — it is specific to labels constructed directly from the tested measurement,
exactly as Section III-B's theoretical framing predicts, and the paper no longer rests
this claim on GKVK data alone. Section V-J below closes the imagery-feature gap directly,
using one real ReforesTree orthomosaic tile to test the Gabor-texture mechanism itself.

We report the small GUAN sample (n=71) as a real but low-power check, not a
high-confidence replication, and note that NEON's structural test (n=6,937) does not
involve AGB at all, only a unitless geometric proxy. The ReforesTree test (n=2,621) is
the only one of the three real external checks to use both imagery-derived crown geometry
and independently field-measured AGB, making it the closest real analogue to a genuine
cross-site RPPT replication available in this revision — but it is still narrower than a
full replication, since it uses a single bounding-box area feature rather than the Gabor
texture features or the four diagnostic metrics themselves. Full computation, real input
values, and exact provenance for both checks are in
`outputs/gkvk/reports/neon_external_validation.json`,
`scripts/run_neon_external_validation.py`,
`outputs/gkvk/reports/reforestree_real_validation.json`, and
`scripts/run_reforestree_real_validation.py`.

### I. Uncertainty Quantification Summary (Table V)

Sections V-B through V-D report bootstrap CIs and permutation tests for LSI, R²_raw,
R²_resid, and GRI inline, per feature group and model. This subsection consolidates
uncertainty for all four diagnostic metrics — including PDS and RBIS, the two
feature-level metrics, which are not reported with confidence intervals elsewhere in this
paper — for four headline features, using the same paired-bootstrap procedure (2,000
resamples, seed=42) as Section IV-F.

**TABLE V — Uncertainty quantification for all four diagnostic metrics (headline features/groups)**

| Metric | Level | Feature / group | Point estimate | 95% bootstrap CI | Note |
|---|---|---|---|---|---|
| PDS | Feature | gabor_0_21px | 1.077 | [1.066, 1.089] | Tight CI; consistently >0.80 proxy threshold |
| PDS | Feature | geom_area | 1.045 | [1.043, 1.046] | Tightest CI of any feature tested (geometry is proxy by construction) |
| PDS | Feature | json_exg_mean | 0.087 | [0.0002, 1.707] | **Extremely wide CI** — PDS is a ratio with r²(f,label) in the denominator, unstable when that correlation is near zero (Section IV-B) |
| RBIS | Feature | gabor_0_21px | 0.0001 | [0.000, 0.001] | Tight CI at zero — no detectable residual signal |
| RBIS | Feature | json_exg_mean | 0.243 | [0.222, 0.263] | Full-sample estimate; **does not survive mango exclusion** (Section V-E: RBIS→0.000 outside the mango subgroup) |
| LSI | Model | gabor_all (Ridge) | 1.000 | [0.995, 1.000] | Stable; see Table II for all 5 models |
| LSI | Model | vi_ensemble (Ridge) | −0.235 | [−0.385, −0.102] | Sign flips under tree ensembles (Table II, Section V-D) |
| GRI | Model | full vs. spectral (Ridge) | 0.427 | [0.411, 0.444] | See Table III for all 5 models |
| GRI | Model | full vs. spectral (RF) | 0.107 | [0.103, 0.111] | Model-dependent (Table III) |

The json_exg_mean PDS row is included specifically to illustrate a failure mode of
ratio-based diagnostic metrics: when a feature's correlation with the raw label is near
zero (as here, r(json_exg_mean, log_AGB)≈0), PDS's denominator approaches zero and the
point estimate becomes numerically unstable, even though RBIS (which has no such
denominator) remains well-behaved. We recommend that practitioners applying the RPPT
checklist (Appendix) always report PDS alongside its bootstrap CI, not as a point estimate
alone, precisely because of this instability — a recommendation this paper's own
first-draft use of PDS (reporting only a point estimate) did not follow, and which we
correct here.

Full computation: `scripts/run_feature_level_uncertainty.py`, output
`outputs/gkvk/reports/feature_level_uncertainty.json`.

### J. External Gabor-Proxy Replication at ReforesTree (Table VI)

Sections V-G and V-H's real external checks validate the allometric-tautology *premise*
(Table I) but not the Gabor-texture proxy finding itself (Table II), since neither NEON
nor ReforesTree's tabular data include imagery texture features. We closed this gap
directly: we downloaded exactly one ReforesTree orthomosaic tile (Carlos Vera Guevara RGB,
tile index 1, 30.4 MB — not the full 555 MB site orthomosaic or the 7.5 GB archive) and
computed real Gabor texture features, using the *exact same function*
(`src.features.spectral_bank.SpectralBank.compute_gabor_bank`) used for GKVK's Table II,
on the 101 real, non-imputed (diameter>0), field-measured crowns whose bounding boxes fall
within this tile (100 after dropping one crown too small for the largest kernel — reported,
not backfilled).

**A real, unplanned finding determined the kernel-size design.** We first attempted to
match GKVK's Gabor kernels by absolute physical size (0.9 m, 2.4 m, 6.3 m, converted to
~76/201/529 px using this tile's real GSD of 1.19 cm/px, independently verified from the
site's `.tfw` world file rather than assumed). This dropped all 101 crowns: ReforesTree's
real crowns in this tile have a median equivalent diameter of only ~2.4 m (young banana and
cacao agroforestry plants, not mature trees), so a 6.3 m kernel is larger than most crowns
entirely — violating the boundary-edge-density mechanism's own precondition (Section IV-C:
kernel must be smaller than crown radius). We report this as a real, informative negative
result about crown-scale differences between sites, not as a methodological failure to be
hidden, and instead tested two kernel-size configurations appropriate to what these crowns
actually are: (a) GKVK's literal pixel wavelengths (3, 8, 21 px — very small physical
footprints, 3.6–25 cm, at this finer GSD) and (b) crown-relative-matched wavelengths (18,
49, 128 px), preserving GKVK's own kernel-to-median-crown-diameter ratio (0.09, 0.24, 0.63)
at this site's real, much smaller crown scale.

**TABLE VI — External Gabor-proxy replication: GKVK vs. ReforesTree (single tile, real data)**

| Quantity | GKVK (Table II, Ridge) | ReforesTree, same-pixel kernels (3,8,21px) | ReforesTree, crown-relative kernels (18,49,128px) |
|---|---|---|---|
| n | 10,483 | 100 | 100 |
| Allometric baseline R² (same-measurement) | 0.9976 (area+diam) | 0.0098 (bbox area only) | 0.0098 |
| Gabor R²_raw | 0.222 | **−0.110** | **−0.329** |
| Gabor R²_resid | −0.001 | **−0.139** | **−0.339** |
| LSI | 1.000 | undefined† | undefined† |
| Verdict | Pure size proxy (meaningful LSI) | **Below LSI's validity floor — see below** | **Below LSI's validity floor — see below** |

†LSI is defined and interpretable only when R²_raw exceeds a detection floor
(ε=0.001, Section IV-B). At GKVK, LSI=1.000 reflects a real, meaningful signal
collapse: R²_raw is substantial (0.22) and R²_resid collapses to ≈0 — well inside
the valid regime. At ReforesTree, **both R²_raw and R²_resid are negative**
(out-of-fold Ridge predictions perform worse than a constant mean predictor), so
R²_raw falls at or below ε; the reference implementation
(`src/evaluation/leakage_metrics.py`) now returns LSI as `NaN` ("undefined — R²_raw
below detection floor") in this regime rather than computing a numeric 1.000, since
that value would otherwise be forced by the formula's ε-floor rather than by a
genuine proxy-detection signal. We report it as undefined rather than as
"LSI=1.000, confirmed generalization" — doing so would be exactly the kind of
overclaim this paper's own language-calibration effort (Task 7, first revision) was
meant to eliminate.

**What this result actually shows.** Gabor texture features have no detectable predictive
relationship with AGB at this site — not in the direction of a geometric-proxy signal
(which would require R²_raw > 0 that collapses under residualization), and not in the
direction of genuine biological signal (which would require R²_resid > 0). This does not
confirm Case A (LSI≈1 as a meaningful proxy signal), Case B (intermediate, structure-
dependent leakage), or Case C (LSI≈0, genuine signal) as originally framed — it is a
fourth, real outcome: **no detectable signal in either direction, in a setting where the
underlying allometric tautology itself is also near-absent** (bbox-area-vs-AGB
R²=0.0098, consistent with the independent-label Table IV result at this same site,
R²=0.0024, on the full 2,621-tree sample). We interpret this as weak evidence *against* a
universal, architecture-independent Gabor-proxy mechanism, and *for* the hypothesis that
Gabor's apparent skill at GKVK is specifically mediated through the strength of the
underlying allometric tautology: where the label is only weakly geometric to begin with
(ReforesTree), there is no strong geometric signal for Gabor texture to proxy, and
Gabor shows no signal at all, positive or negative — rather than, for instance, discovering
independent biological information.

**Additional real comparisons (crown structure and detection), motivated by this
question.** Crown density in this ReforesTree tile is real and substantially higher than
GKVK's (439.9 trees/ha vs. 57.5 trees/ha) — consistent with intensive agroforestry
planting density rather than GKVK's sparser mixed campus horticulture. Real bounding-box
overlap in this tile is low (0.91% of all possible crown pairs overlap at all; mean
IoU=0.335 among the pairs that do) — this is a real measurement that **corrects a
speculative claim** made earlier in this manuscript (Section V-H originally speculated that
ReforesTree's weak allometric tautology "R²=0.002" might be explained by "dense,
multi-species agroforestry canopy... frequently overlapping in the imagery"; the real
overlap rate measured here, under 1% of pairs, does not support "frequently overlapping" as
the dominant explanation, at least in this tile, and Section VI-B revises that claim
accordingly). We could not compute a detection-completeness percentage analogous to GKVK's
14–29% estimate (Section II), because no independent botanical survey density reference is
available for this ReforesTree site; we report raw crown density instead of estimating
completeness without a reference.

**Sample-size caveat, stated plainly.** n=100 from a single tile at a single site is a
small sample for a 12-feature Ridge model under 5-fold CV; negative out-of-fold R² values
of this magnitude are plausible outcomes of a genuinely weak or absent signal but are also
more sensitive to CV-fold variance at this sample size than GKVK's n=10,483 result. We do
not claim this single-tile result settles the generalization question — it is one real,
honestly reported data point, not a high-powered replication, and a natural next step
(not attempted here) would be extending this analysis across ReforesTree's remaining tiles
and sites to build a larger, still-real sample.

Full computation, real crown-level feature values, and exact GSD provenance are in
`outputs/gkvk/reports/reforestree_gabor_validation.json` and
`scripts/run_reforestree_gabor_validation.py`.

---

## VI. Discussion

### A. Why Gabor AGB R² Is Not a Biomass Finding

R²_raw=0.86 for Gabor features on Jucker-derived AGB under Random Forest — higher than the
R²≈0.7 range typical of published Gabor results in similar ITC AGB studies [6], [7] — is
consistent with, and if anything strengthens, our contribution: this number reflects
boundary-edge-density scaling recovered efficiently by a nonlinear model, not spectral
biomass sensitivity. Every robustness check in Section V-E that applies to this group
(spatial-block CV, five model families, five CV seeds, four Ridge alphas, four RF depths,
a permutation test) leaves the conclusion unchanged: R²_resid stays within ±0.06 of zero and
is not distinguishable from the permutation null. A reviewer who accepts R²=0.86 as evidence
of spectral biomass prediction would be accepting a highly efficient measurement of crown
area under a different name.

Any study that (1) uses per-crown polygon means as Gabor features, (2) uses crown-area-
derived allometric labels, and (3) does not residualize by allometric geometry is at
structural risk of the same confound. Whether the *magnitude* observed at GKVK (R²_raw up
to 0.86, complete residual collapse) transfers to other sites, sensors, or true GSDs was,
at this point in an earlier draft of this paper, an open empirical question a single-site
study could not answer. Section VI-B below reports what a real, if modest, second-site
test found.

### B. Does the Gabor Mechanism Generalize? A Real, Inconclusive-but-Informative Test

We designed the ReforesTree Gabor replication (Section V-J) around three anticipated
outcomes: LSI≈1 (the mechanism generalizes as a geometry proxy), an intermediate LSI (its
severity is structure-dependent), or LSI≈0 (the mechanism is GKVK-specific and does not
generalize). The real result fits none of these cleanly, which is itself the finding. Both
R²_raw and R²_resid were negative for Gabor features at ReforesTree — the features carried
no detectable predictive relationship with AGB in either direction. The resulting LSI=1.000
is a numerical artifact of the metric's epsilon-floor behavior (Section IV-B) applied to
two negative R² values, not a signal that Gabor acted as a "pure proxy" the way it did at
GKVK (where R²_raw was substantial and specifically the *residual* component collapsed).
We do not report this as Case A, and doing so would misrepresent what the numbers show.

The more informative comparison is the *joint* pattern across the two sites: at GKVK, the
allometric label is a near-deterministic function of crown area (R²=0.9976) and Gabor
texture achieves R²_raw up to 0.86 on that label; at ReforesTree, the allometric label is
only weakly related to crown geometry even by the "cheating" same-measurement standard
(R²=0.0098, bbox area predicting the same trees' AGB), and Gabor texture achieves no
positive R² in either direction. This is consistent with — though this single real data
point cannot confirm — a hypothesis this paper had not previously stated explicitly: Gabor
texture's apparent AGB-predictive skill may require a strong underlying allometric
tautology to "ride on"; where that tautology is weak, Gabor shows no apparent skill at all,
rather than revealing independent biological information. If this hypothesis is correct, it
would mean the Gabor-proxy mechanism is not simply "architecture-independent" or
"GSD-independent" in the way Section IV-C's analytical derivation might suggest in the
abstract — its *practical severity* is conditional on how strongly the label itself encodes
geometry, which is a property of the label-construction choice (Section III-B) as much as
of the feature. We state this as a hypothesis generated by one real, small (n=100),
single-site, single-tile test, not as a finding this paper has established with the same
confidence as the GKVK result itself.

### C. Model-Dependence of Mixed-Signal Diagnostics: The VI Ensemble Case

The VI ensemble result illustrates a methodological point with implications beyond this
dataset. Under linear models, the ensemble's LSI is negative (−0.235 Ridge, −0.810 Elastic
Net): residual R² exceeds raw R², consistent with the label suppressing apparent VI skill.
Under tree ensembles, LSI is small but positive (+0.08 to +0.16): raw R² exceeds residual
R², the opposite ranking. Both directions are computed correctly and both are real; they
answer a subtly different question, because Ridge/Elastic Net and Random
Forest/XGBoost/LightGBM extract different amounts of *raw* predictive power from the same
16 features before any residualization — the more flexible models are simply better at
recovering the label's size-correlated geometric content directly from spectral features
(consistent with their much higher R²_spectral_only in Table III), which mechanically
shrinks their apparent "genuine excess" once geometry is removed, without the underlying
residual signal itself having changed much (R²_resid: 0.246 Ridge vs. 0.498 RF — both
substantial in absolute terms). **The practical recommendation is that LSI's sign, for
feature groups with genuinely mixed content, should not be reported from a single model
family without noting that the sign itself is a function of that family's ability to
extract raw geometric signal — the Gabor group's LSI=1.000, by contrast, is stable
precisely because it has no genuine signal for model flexibility to interact with.**

### D. The json_exg_mean Reversal: A Case Study in Annotation Leakage

We present the mango-exclusion result (Section V-E) as this revision's central
methodological contribution, not as a negative result to be minimized. An earlier draft of
this paper reported json_exg_mean as carrying "genuine biological signal" independent of
crown geometry (RBIS=0.243, LSI=−240), attributing this — speculatively — to the feature's
known sensitivity to leaf chlorophyll content. That draft *did* disclose, in a limitations
paragraph, that the feature was partly used to construct the mango species label and that
"annotation leakage... cannot be fully excluded." Disclosure without testing was
insufficient: the targeted test shows the effect is not partially confounded but **entirely
explained** by the mango subgroup. Outside that subgroup, json_exg_mean is statistically
indistinguishable from every other size-proxy vegetation index in this study. We regard
this as a demonstration, internal to this paper's own dataset, of exactly the annotation/
label-leakage failure mode described abstractly in Section III-F [16], [17] — and as a
concrete argument for why RPPT-style analysis should include subgroup robustness checks
whenever any feature has a documented role in label or pseudo-label construction, not only
a global diagnostic.

### E. Baseline Flexibility and the Limits of Residualization

Section V-E's geometry-group negative control (RF R²_resid=0.330 for a feature group with
zero biological content by construction) shows that RPPT's residualization step is only as
trustworthy as the allometric baseline model used to compute it, when the downstream
diagnostic model is more flexible than that baseline. This affects interpretation of the
"full" model's near-zero LSI under tree ensembles (Table II: LSI=0.020–0.032 for RF/XGBoost/
LightGBM) — rather than indicating pervasive genuine biological signal across all 51
features, this more plausibly reflects the same nonlinear-geometry-recovery effect observed
in the geometry-only negative control, since the full feature set includes all eight
geometry descriptors. We did not run the nonlinear-baseline sensitivity check (Section
V-E) for the "full", "geometry", or "spectral_only" groups specifically — only for Gabor,
VI ensemble, and json_exg — and we flag this as an incomplete robustness check rather than
resolve it with an assumption (Section VI-G, Limitations, item 7).

### F. Extension to Deep Learning

The RPPT applies at the prediction level and does not depend on model architecture in
principle. For CNN/ViT models operating on crown image patches, the mechanism is different
(activation maps integrate spatial information more globally than a per-crown mean), but
the test is the same: does the model predict allometric residuals? We have not tested this
empirically. It remains a hypothesis, stated as such, pending validation on a deep learning
architecture.

### G. Limitations

1. **Large-sample validation of the full RPPT protocol remains single-site (GKVK):** the
   n=10,483 multi-model benchmark, all bootstrap CIs, permutation tests, and sensitivity
   analyses (Sections V-A–F) are from GKVK only. Section V-H reports real, independent,
   external evidence from two datasets (NEON: n=6,937 structural test across 30 sites,
   n=71 Chave-equation AGB test at one tropical site; ReforesTree: n=2,621
   UAV-bounding-box-vs-field-AGB test) for the narrower allometric-tautology premise
   underlying Table I. Section V-J additionally closes the imagery-feature gap with a real,
   but small and single-tile (n=100), Gabor-texture test at ReforesTree, which found no
   detectable signal in either direction rather than confirming or cleanly refuting the
   GKVK mechanism (Section VI-B) — an informative but low-powered result, not a
   high-confidence second-site replication of Table II's n=10,483 findings. A larger
   ReforesTree sample (additional tiles/sites) or a genuinely independent large second
   dataset with both imagery and field AGB remains the priority for a fully powered
   cross-site RPPT replication.
2. **Jucker allometry only, applied outside its calibration domain:** all GKVK labels use
   the Jucker (2017) crown-area equation, calibrated on natural/semi-natural tropical
   forest. Its application to coconut palm (a monocot, structurally unlike the calibration
   population) and managed mango horticulture is an unvalidated domain-transfer assumption
   in this study. Whether field-DBH-derived labels (e.g., Chave et al., 2014) would reduce
   the allometric tautology R², and by how much, is not established here.
3. **Partial census:** detected crowns represent 14–29% of the true tree population,
   biased toward larger, more isolated crowns. Results are not representative of small or
   understorey trees.
4. **Non-linear proxies:** PDS is a linear (r²-based) measure; non-linear crown-area
   mediation is only indirectly probed here via the multi-model benchmark and the
   nonlinear-baseline check, not via a dedicated non-linear PDS analogue (e.g., a
   mutual-information-based test).
5. **Radiometric preprocessing validity:** DOS-1 was applied to a commercial basemap
   product without confirmed at-sensor radiance documentation (Section II); we treat this
   step as a heuristic normalization, not a validated physical correction.
6. **GSD generalization tested once, at small scale, inconclusively:** the boundary-edge-
   density mechanism (Section IV-C) was tested across three Gabor kernel sizes at GKVK's
   0.30 m GSD, and, in Section V-J, at a real, much finer ReforesTree GSD (~1.2 cm) on
   n=100 crowns from one tile. That test found no positive Gabor R² in either direction —
   not a replication of the GKVK mechanism, but also not a clean refutation, since the
   underlying allometric tautology at that site is itself weak (Section VI-B). Whether the
   mechanism's *magnitude* (as opposed to its mere presence) transfers across GSDs remains
   genuinely untested at adequate statistical power.
7. **Incomplete nonlinear-baseline sensitivity coverage:** the nonlinear-baseline
   robustness check (Section V-E) was run for three of seven feature groups (Gabor, VI
   ensemble, json_exg); the "full", "geometry", and "spectral_only" groups' RF-based LSI
   values (Table II) are discussed qualitatively in Section VI-E but not directly
   re-verified against a nonlinear baseline.
8. **Permutation testing scope:** permutation significance tests (Section IV-F) use Ridge
   only, for computational tractability at n=10,483; we do not report permutation p-values
   for the tree-ensemble models.
9. **Crown-detection determinism unverified:** we have not re-run the crown detection
   pipeline on the same input tile to confirm bit-identical output, a basic reproducibility
   check flagged in REPRODUCIBILITY_RPPT_PAPER.md but not completed in this revision.
10. **Pseudoreplication / effective sample size not corrected:** all reported CIs and
    p-values (Sections IV-F, V-B–D, V-I) treat n=10,483 crowns as independent observations
    via row-level bootstrap and permutation. Crowns are spatially clustered (same tile,
    same micro-site, occasionally the same multi-bole individual), which likely inflates
    the effective sample size relative to the true information content, narrowing our
    reported CIs and p-values relative to what a clustered-variance estimator (e.g.,
    treating the 16 spatial blocks from Section IV-G as a random effect) would produce.
    This is distinct from the spatial-leakage question already tested in Section V-E: the
    spatial-block CV check tests whether *point estimates* (LSI) are inflated by spatial
    train/test contamination, not whether the *uncertainty estimates themselves* correctly
    account for spatial clustering. We did not implement a clustered-variance correction
    in this revision; all reported CIs and p-values should be read as a lower bound on the
    true uncertainty.
11. **Cohen's f² thresholds are conventional, not ecologically calibrated:** the
    small/medium/large qualitative labels used when reporting effect sizes (Section IV-F)
    follow Cohen's (1988) psychology/social-science convention. We are not aware of a
    remote-sensing- or forest-ecology-specific calibration of these thresholds and report
    them as a conventional reference point, not a domain-validated one.
12. **Retransformation bias not corrected for the one back-transformed AGB summary
    statistic reported:** all R² and residual values in this paper are computed and
    reported in log-space, which avoids the sharpest form of log-scale retransformation
    bias (Baskerville, 1972) for the paper's headline claims. The one exception is the
    NEON validation's back-transformed summary statistic (Section V-H: mean/median AGB in
    kg for the GUAN subset), which is reported without a smearing or bias correction and
    should be read as approximate, not as a corrected biomass estimate.

---

## VII. Reviewer Simulation and Revision Process

As part of this revision, we conducted a structured internal review simulating three
reviewer personas (remote sensing expert, forest biometrician, machine learning
methodologist) against an earlier draft of this manuscript, documented in full in
REVIEWER_SIMULATION_2026.md (supplementary material). We summarize the outcome here because
it materially shaped this paper's final content, rather than being a pro forma step: the
simulated methodology-expert review specifically identified the missing spatial-block CV
check and the missing nonlinear-baseline sensitivity check as required, not optional,
revisions; the simulated biometrician review specifically identified the mango/json_exg
annotation-leakage confound as requiring a resolving test rather than a disclosed caveat.
Both robustness checks were subsequently implemented (Section V-E) and the second one
reversed a previously reported finding (Section VI-D). We report this process transparently
because we consider the reversal itself, and the process that produced it, to be part of
this paper's contribution to demonstrating what a rigorous application of leakage
diagnostics looks like in practice.

A second, later revision pass (Section V-H, V-J) was motivated directly by Reviewer 1's
(remote sensing expert) and Reviewer 3's (ML methodologist) simulated concerns about
single-site scope and untested GSD generalization — both concerns this paper could not
fully resolve in the first revision pass because a real second-site dataset was not yet
identified as accessible. We anticipate specific implications of the ReforesTree Gabor
result (Section V-J) for future review:

- **A rigorous reviewer should not accept "LSI=1.000" from Table VI as evidence the Gabor
  mechanism generalizes.** We flag this ourselves (Section V-J) precisely because it is
  the kind of number a less careful revision could have reported at face value as
  confirmation. A reviewer applying the same scrutiny this paper applies to prior
  literature (Section VI-A) should reject any reading of Table VI as "LSI confirms
  generalization" and should expect the numerator/denominator caveat to be stated
  explicitly, as it is here.
- **A biometrician or ecological-statistics reviewer will likely ask why n=100 from one
  tile is sufficient to draw any conclusion at all.** Our answer, stated in Section V-J
  and repeated here: it is not sufficient for a confident conclusion, and we do not claim
  one — it is sufficient to report a real, honest data point and generate a hypothesis
  (Section VI-B), which is what we do. A reviewer requiring a fully powered second-site
  replication before publication would be asking for real future work (Missing
  Experiments Checklist item 2, revised), not for this paper to overstate what n=100
  supports.
- **A reviewer familiar with the ReforesTree dataset may ask why banana/cacao
  agroforestry crowns are an appropriate generalization test for a paper about tree
  crown AGB.** We do not claim they are ecologically equivalent to GKVK's mango/palm/
  hardwood mix — the real, measured difference in median crown diameter (Section V-J)
  is itself part of the finding, not a confound we failed to notice.

---

## VIII. Conclusions

Per-crown-mean Gabor texture features at 0.9–6.3 m spatial scales are crown-size proxies in
this dataset's ITC AGB models using Jucker-derived allometric labels: R²_resid≈0 and
LSI=1.000 hold across five model families, five cross-validation seeds, multiple
hyperparameter settings, both random and spatially blocked cross-validation, and a
permutation significance test confirming the residual signal is not distinguishable from
chance (p=0.14). The boundary-edge-density mechanism (Section IV-C) provides an analytical
account of this result, tested across three spatial scales at one site and one true GSD.

A vegetation-index ensemble shows genuinely model-dependent leakage diagnostics: apparent
"genuine signal exceeding the raw label" under linear models, and mild proxy-dependence
under tree ensembles — a finding with direct implications for how future studies should
report leakage diagnostics when comparing multiple model families, rather than a single
one.

A feature initially reported as this study's clearest example of genuine non-geometric
biological signal (json_exg_mean, an Excess Green statistic) was shown, through a targeted
subgroup-exclusion robustness check added in direct response to a simulated biometrician
review, to owe its entire apparent signal to an annotation-leakage confound in the mango
species-labeling rule. Once the affected subgroup is excluded, this feature behaves as a
pure size proxy indistinguishable from the rest of the vegetation-index ensemble. We report
this reversal as a demonstrated, dataset-internal case study connecting the RPPT framework
to the broader leakage taxonomy developed in Section III, and as the strongest evidence in
this paper that leakage diagnostics require targeted robustness testing, not single-pass
computation.

The four diagnostic metrics introduced here — PDS, RBIS, LSI, GRI — together with the RPPT
protocol, the theoretical positioning relative to spatial leakage, shortcut learning, and
confounding (Section III), and the three robustness checks demonstrated in Section V,
provide a tested (not merely proposed) toolkit for distinguishing genuine spectral biomass
prediction from allometric tautology and its adjacent leakage failure modes in ITC AGB
studies. Open-source Python code, exact package versions, and random seeds are documented
in REPRODUCIBILITY_RPPT_PAPER.md (supplementary material) for independent verification.

Real, independent checks on NEON field data and ReforesTree UAV/field data (Section V-H,
Table IV) show the allometric tautology premise is not a fixed universal magnitude but
depends on whether the tested measurement is the same one used to construct the label:
real field-measured crown diameter at NEON explains only 27–33% of label variance, and
real UAV-detected bounding-box area at ReforesTree explains essentially none (R²=0.002) of
independently field-measured AGB, compared to GKVK's >99.6%, because GKVK's label is
constructed directly from crown area while neither NEON's nor ReforesTree's is. This is
genuine external evidence, from two independent real sources, for this paper's
label-construction framing of allometric leakage (Section III-B). We additionally tested
the Gabor-texture mechanism itself at a real second site (Section V-J): using one real
ReforesTree orthomosaic tile and n=100 real, field-measured crowns, Gabor features showed
no detectable predictive relationship with AGB in either direction — an outcome distinct
from all three originally anticipated cases (pure proxy, intermediate, or genuine signal),
and one we interpret as weak, non-definitive evidence that Gabor's apparent skill at GKVK
is conditional on the strength of that site's own label-construction tautology rather than
a universal property of the feature. A larger-sample, multi-tile or multi-site Gabor
replication — now confirmed technically feasible via single-tile downloads, unlike the
originally assumed 7.5 GB requirement — remains the priority for a fully powered test of
this hypothesis.

---

## List of Figures

All figures are generated by `scripts/generate_paper_figures.py` and saved to
`outputs/paper_figures/`. Figures 1 and 2 are schematic diagrams illustrating the
protocol and taxonomy defined in Sections III–IV; they contain no plotted numeric data.
Figures 3–8 plot real computed values only (n=10,483 GKVK crowns unless noted; Figure 8
uses n=100 real ReforesTree crowns from one downloaded tile); no panel in Figures 3–8
contains synthetic, simulated, or illustrative data.

**Figure 1** (`fig1_rppt_workflow.png`). RPPT workflow schematic: crown geometry →
allometric equation → AGB label → OLS residualization → parallel raw/residual model
evaluation → LSI. Referenced in Section IV-B.

**Figure 2** (`fig2_leakage_taxonomy.png`). The five-category leakage taxonomy (Section
III-A) and RPPT's position within it.

**Figure 3** (`fig3_raw_vs_residual_scatter.png`). Real out-of-fold Ridge predictions
(5-fold CV, seed=42) for the Gabor and VI-ensemble groups: true vs. predicted log(AGB)
(top row) and true vs. predicted allometric residual (bottom row). Visually shows the
Gabor group's collapse to a flat, uninformative residual prediction (R²≈0) vs. the VI
ensemble's retained residual structure (R²≈0.25). Referenced in Section V-B.

**Figure 4** (`fig4_lsi_comparison.png`). LSI by feature group and model with 95%
bootstrap CI (real data from `extended_diagnostics.json`), showing the VI-ensemble sign
flip between linear and tree-ensemble models (Section V-D) and the stability of the
Gabor group's LSI=1.000 across all five models. Referenced in Section V-B, V-D.

**Figure 5** (`fig5_cross_site_validation.png`). Real cross-site comparison across three
independent datasets: GKVK's imagery-derived, same-measurement-constructed allometric
tautology (R²=0.996) vs. NEON's independently field-measured structural (R²=0.334,
n=6,937) and Chave-equation AGB (R²=0.265, n=71) tests, and ReforesTree's real UAV
bounding-box-vs-independent-field-AGB test (R²=0.002, n=2,621). Referenced in Section V-H.

**Figure 6** (`fig6_allometric_baseline_decomposition.png`). (a) Real scatter of
log(crown area) vs. log(AGB) with the OLS log-log fit (R²=0.9976); (b) the resulting
allometric residual distribution (σ=0.043 log-units). We verified the visible second peak
directly: mango crowns (n=1,642) cluster tightly at mean residual +0.077 (σ=0.007), while
palm (n=937, mean −0.056, σ=0.046) and other species (n=7,904, mean −0.009, σ=0.022) sit
elsewhere — the area+diameter-only baseline does not include a species term, so it leaves
a species-systematic offset in the residual, confirmed here rather than left as a visual
observation. This is a real, verified finding not discussed quantitatively elsewhere in
this paper; it does not affect any RPPT conclusion (all feature groups are evaluated
against the same residual, species-blind), but it is a genuine limitation of the linear
allometric baseline worth flagging for future work (a species-stratified or
species-interaction baseline would remove it). Referenced in Section V-A.

**Figure 7** (`fig7_feature_space_proxy_map.png`). Real per-feature PDS vs. RBIS for all
individual features across seven groups (from `leakage_diagnostics.json`), showing Gabor
features clustered at high-PDS/zero-RBIS and json_exg_mean's full-sample outlier position
(RBIS=0.243) — which Section V-E shows does not survive mango-subgroup exclusion.
Referenced in Section IV-D.

**Figure 8** (`fig8_gabor_generalization.png`). Real single-tile ReforesTree Gabor
generalization test (n=100 real, field-measured crowns, one downloaded orthomosaic tile).
(a) GKVK's Gabor R²_raw/R²_resid (Ridge) vs. both ReforesTree kernel configurations —
both ReforesTree R² values are negative, a qualitatively different, degenerate pattern
from GKVK's meaningful proxy collapse, not a replication of it. (b) Real crown-density and
crown-size differences between the two sites (density: 57.5 vs. 439.9 trees/ha; median
crown diameter: ~10 m vs. ~2.4 m), which motivated the crown-relative kernel-size design
after an absolute physical match (matching GKVK's kernel sizes in meters) was found to
discard all candidate crowns. Referenced in Section V-J.

---

## Acknowledgements

[To be completed before submission.]

---

## References

[1] Fassnacht F.E. et al., "Review of studies on tree species classification from remotely
sensed data," *Remote Sens. Environ.*, vol. 186, pp. 64–87, 2016.

[2] Zhen Z. et al., "Impact of tree-oriented growth order in marker-controlled region
growing for individual tree crown delineation," *Remote Sens. Environ.*, vol. 173,
pp. 418–429, 2016.

[3] Kaartinen H. et al., "An international comparison of individual tree detection and
extraction using airborne laser scanning," *Remote Sens. Environ.*, vol. 123, pp. 246–262,
2012.

[4] Mohan M. et al., "Individual tree detection from unmanned aerial vehicle (UAV) derived
canopy height model in an open canopy mixed conifer forest," *Forests*, vol. 8, no. 9,
p. 340, 2017.

[5] Jucker T. et al., "Allometric equations for integrating remote sensing imagery into
forest monitoring programmes," *Glob. Change Biol.*, vol. 23, pp. 177–190, 2017.

[6] White J.C. et al., "Remote sensing technologies for enhancing forest inventories," *Can.
J. Remote Sens.*, vol. 42, no. 5, pp. 619–641, 2016.

[7] Dalponte M. et al., "Fusion of hyperspectral and LiDAR remote sensing data for
classification of complex forest areas," *IEEE Trans. Geosci. Remote Sens.*, vol. 46, no. 5,
pp. 1416–1427, 2008.

[8] Popescu S.C. et al., "Satellite lidar vs. small footprint airborne lidar: comparing
accuracy of tree height estimation," *Photogramm. Eng. Remote Sens.*, 2011.

[9] Yu X. et al., "Predicting individual tree attributes from airborne laser point clouds
based on the random forests technique," *ISPRS J. Photogramm. Remote Sens.*, vol. 66, no. 1,
pp. 28–37, 2011.

[10] Ploton P. et al., "Spatial validation reveals poor predictive performance of
large-scale ecological mapping models," *Nat. Commun.*, vol. 11, p. 4540, 2020.

[11] Chavez P.S., "An improved dark-object subtraction technique for atmospheric scattering
correction of multispectral data," *Remote Sens. Environ.*, vol. 24, no. 3, pp. 459–479,
1988.

[12] Li W. et al., "A new method for segmenting individual trees from the lidar point
cloud," *Photogramm. Eng. Remote Sens.*, vol. 78, no. 1, pp. 75–84, 2012.

[13] Singh V.S. et al., "Urban forests and open green spaces: lessons for Jaipur,
Rajasthan, India," *Urban For. Urban Green.*, vol. 9, pp. 289–294, 2010.

[14] Lindeberg T., "Feature detection with automatic scale selection," *Int. J. Comput.
Vis.*, vol. 30, no. 2, pp. 117–154, 1998.

[15] Chave J. et al., "Improved allometric models to estimate the aboveground biomass of
tropical trees," *Glob. Change Biol.*, vol. 20, pp. 3177–3190, 2014.

[16] Kapoor S. and Narayanan A., "Leakage and the reproducibility crisis in
machine-learning-based science," *Patterns*, vol. 4, no. 9, 100804, 2023.

[17] Kaufman S., Rosset S., Perlich C., and Stitelman O., "Leakage in data mining:
Formulation, detection, and avoidance," *ACM Trans. Knowl. Discov. Data*, vol. 6, no. 4,
pp. 15:1–15:21, 2012.

[18] Geirhos R., Jacobsen J.-H., Michaelis C., Zemel R., Brendel W., Bethge M., and
Wichmann F.A., "Shortcut learning in deep neural networks," *Nat. Mach. Intell.*, vol. 2,
pp. 665–673, 2020.

[19] Roberts D.R., Bahn V., Ciuti S., Boyce M.S., Elith J., Guillera-Arroita G., Hauenstein
S., Lahoz-Monfort J.J., Schröder B., Thuiller W., Warton D.I., Wintle B.A., Hartig F., and
Dormann C.F., "Cross-validation strategies for data with temporal, spatial, hierarchical, or
phylogenetic structure," *Ecography*, vol. 40, no. 8, pp. 913–929, 2017.

[20] Meyer H. and Pebesma E., "Predicting into unknown space? Estimating the area of
applicability of spatial prediction models," *Methods Ecol. Evol.*, vol. 12, no. 9,
pp. 1620–1633, 2021.

[21] Pearl J., *Causality: Models, Reasoning, and Inference*, 2nd ed. Cambridge, U.K.:
Cambridge Univ. Press, 2009. **[Author action item: verify edition/ISBN against the
publisher record before submission — not independently re-verified via search in this
revision.]**

[22] National Ecological Observatory Network (NEON), "Woody plant vegetation structure
(DP1.10098.001)," data product, NSF NEON, Boulder, CO, USA. [Online]. Available:
https://data.neonscience.org/data-products/DP1.10098.001.

[23] Weinstein B.G., Graves S.J., Marconi S., Singh A., Zare A., Stewart D., Bohlman S.A.,
and White E.P., "A benchmark dataset for individual tree crown delineation in co-registered
airborne RGB, LiDAR and hyperspectral imagery from the National Ecological Observation
Network," *PLOS Comput. Biol.*, vol. 17, no. 7, e1009180, 2021.

[24] Chave J., Coomes D., Jansen S., Lewis S.L., Swenson N.G., and Zanne A.E., "Towards a
worldwide wood economics spectrum," *Ecol. Lett.*, vol. 12, pp. 351–366, 2009. (Underlying
data: Zanne A.E. et al., Dryad Digital Repository, doi:10.5061/dryad.234.)

[25] Reiersen G., Dao D., Lütjens B., Klemmer K., Amara K., Steinegger A., Zhang C., and
Zhu X.X., "ReforesTree: A Dataset for Estimating Tropical Forest Carbon Stock with Deep
Learning and Aerial Imagery," *Proc. AAAI Conf. Artif. Intell.*, vol. 36, no. 11,
pp. 12119–12125, 2022. doi:10.1609/aaai.v36i11.21471.

---

## Appendix — RPPT Practitioner Checklist (Revised)

**Step 1.** Compute r(AGB_label, crown_area). If |r| > 0.90: proceed with RPPT. If
|r| < 0.90: standard R²/RMSE is sufficient.

**Step 2.** Fit allometric baseline: `log(AGB+1) = α + β·log(area+1) [+ γ·log(diam+1)]` via
OLS. Record R²_allom and residual std. **If any candidate feature group includes geometry
descriptors beyond those in the baseline (e.g., circularity, elongation, axis lengths), also
fit a nonlinear baseline (e.g., Random Forest on the same geometry inputs) and compare — see
Step 6.**

**Step 3.** For each feature f:
- PDS = r²(f, log_area) / r²(f, log_AGB) → flag if PDS > 0.80
- RBIS = max(r²(f, allometric_residuals), 0)

**Step 4.** Train model(s) via 5-fold CV:
- R²_raw on log(AGB)
- R²_resid on allometric residuals
- LSI = 1 − max(R²_resid, 0) / max(R²_raw, 0.001)
- **Repeat across at least one linear and one nonlinear model family; do not report LSI
  from a single model family for feature groups with RBIS not close to 0 or 1 (mixed
  signal), since the sign of LSI can be model-dependent (Section VI-C).**

**Step 5.** Report:
- If LSI > 0.80 (stable across models): *"This model exhibits substantial allometric
  leakage (LSI=X). The reported R² reflects prediction of allometric geometry rather than
  independent spectral AGB skill."*
- If LSI < 0 (stable across models): *"This model predicts genuine AGB variance beyond
  allometric geometry (LSI=X). Spectral R²_resid = Y."*
- If 0 ≤ LSI ≤ 0.80, or if LSI's sign differs across model families: report R²_raw, R²_resid,
  and LSI for every model tested, and do not collapse to a single verdict.

**Step 6 (new).** Before reporting any feature's RBIS > 0 as genuine signal:
(a) if the feature has any documented role in label, pseudo-label, or annotation
construction — even indirectly — recompute RBIS/LSI after excluding the subgroup where
that role applies (Section V-E, mango exclusion); (b) under a nonlinear model, compare the
feature group's R²_resid against a geometry-only negative control's R²_resid computed the
same way (Section V-E) as an informal noise floor for baseline-model mismatch; (c) run a
spatial-block cross-validation check (Section IV-G) to confirm the LSI value is not also
confounded by ordinary spatial autocorrelation, which is a separate diagnostic from RPPT
(Section III-C).

**Code:** `src/evaluation/leakage_metrics.py` (this repository, open source)
**Scripts:** `scripts/run_leakage_diagnostics.py`, `scripts/run_extended_diagnostics.py`,
`scripts/run_robustness_checks.py`
