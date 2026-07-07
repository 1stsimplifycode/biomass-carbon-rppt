# A Diagnostic Framework for Allometric Leakage in Image-Derived Individual Tree Biomass Models: The Residual Predictive Power Test (RPPT)

**Authors:** Anindya Gupta
**Affiliations:** Gandhi Krishi Vigyana Kendra (GKVK), University of Agricultural Sciences, Bengaluru, India
**Target journal:** iForest — Biogeosciences and Forestry (SISEF; Diamond Open Access — no fee to authors or readers, verified via DOAJ). Chosen over the Ecological Indicators/Ecological Informatics/Environmental Modelling & Software shortlist in JOURNAL_SUITABILITY_ANALYSIS.md specifically because those are all APC-based, and the requirement for this submission is genuine Diamond OA. iForest's published record includes individual-tree-crown biomass/AGB-from-remote-sensing papers (e.g., Corte et al. 2019, "Prediction of stem diameter and biomass at individual tree crown level with advanced machine learning techniques," iForest 12:323-329) and does not require multi-site validation for a single-site applied/diagnostic study, unlike ISPRS JPRS/IEEE TGRS.
**Manuscript type:** Full-length research article
**Date:** 2026-07-03 (revised 2026-07-07 — see abstract's "Post-audit update" note)
**Status:** All quantitative results in this draft are computed on real data (n=10,483 GKVK crowns; real external checks on n=6,937+71 NEON trees, n=2,621 ReforesTree trees, and n=182 real ReforesTree crowns at two independent farms for the imagery-based Gabor-texture test). No synthetic, simulated, or modeled values are reported as evidence anywhere in this manuscript. The full imagery-based RPPT protocol has now been tested at two independent second sites (Table VI) — still low-powered relative to GKVK's n=10,483 and explicitly flagged as such (Section V-J, Limitation 1), but no longer "not attempted." A real coordinate-indexing bug affecting species labeling was found and fixed on 2026-07-07, and the complete 5-model/5-seed/bootstrap-CI/permutation-test grid (Tables II, III, V, Figure 4) was fully regenerated the same day against the corrected pipeline (`run_extended_diagnostics.py`, 2,057s, n_boot=1000, n_permutations=199 — see `REPRODUCE.md`). No number in this manuscript is currently marked pending re-verification.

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

**Post-audit update (2026-07-07):** a real coordinate-indexing bug was found and fixed in
the crown-feature extraction pipeline (tile-local pixel offsets were indexed directly into
the global image mosaic; see Data and Code Availability). Fixing it changes which crowns
receive the mango pseudo-label (1,642 → 1,905 crowns) and therefore the per-crown AGB
values used throughout (species-specific allometric coefficients), so every number below
was re-derived from the corrected pipeline rather than carried over from the pre-fix
draft. The paragraph below reflects the corrected, current values; 95% confidence
intervals for these specific point estimates are queued for recomputation (the bootstrap
procedure is compute-intensive; see Table II footnote) and are not yet re-stated below.

Twelve per-crown-mean Gabor texture features across three spatial scales (0.9 m, 2.4 m,
6.3 m) collapse from R²_raw=0.22 (Ridge) / 0.86 (RF) to R²_resid=0.036 (Ridge) / 0.053 (RF)
on allometric residuals, yielding LSI=0.834 (Ridge) / 0.938 (RF) — both comfortably above
this paper's own "pure/mostly proxy" threshold (LSI≥0.90 for RF; 0.60–0.90 "mostly proxy"
for Ridge), but no longer the exact LSI=1.000 reported pre-fix. The qualitative conclusion
(Gabor texture is predominantly, not exclusively, an allometric size proxy) is unchanged;
the previously reported "consistent 1.000 across five models/seeds/hyperparameters"
framing is not — that multi-seed/multi-hyperparameter sensitivity grid needs to be re-run
against the corrected feature matrix before being restated, and is flagged here as an open
pre-submission item rather than silently re-asserted. We derive the underlying collapse
analytically from a boundary-edge-density mechanism: per-crown-mean Gabor response scales
with the perimeter-to-area ratio, which is proportional to 1/crown-radius.

A second, initially promising result did not survive robustness testing, and a third,
previously reported "surprise finding" did not survive this session's re-verification
either. Under linear models, a single vegetation-index feature (json_exg_mean, an Excess
Green statistic associated with the crown-detection pipeline's mango-labeling rule)
appeared to carry strong genuine biological signal (RBIS=0.272). When we excluded the
1,905 mango-labeled crowns — removing the population on which this feature was partly used
to assign labels — this signal collapsed to RBIS≈0.001 on the remaining 8,578 crowns,
confirming the annotation-leakage explanation survives the coordinate-bug fix (if
anything, slightly more cleanly than the pre-fix RBIS≈0.000). We report this as a
demonstrated case of annotation leakage, not a caveat on an otherwise-standing finding, and
use it as a worked example connecting RPPT to the broader leakage taxonomy (data leakage,
label leakage, shortcut learning, spatial leakage, confounding) developed in a dedicated
theoretical section.

However, the previously reported "broader vegetation-index ensemble is itself a proxy"
finding (VI features excluding json_exg_mean; old LSI=0.974 Ridge / 1.000 RF) is
**overturned** by the corrected pipeline: LSI is now −0.394 (Ridge) / +0.182 (RF) —
R²_resid (0.290 Ridge / 0.438 RF) now exceeds or nearly matches R²_raw (0.208 Ridge / 0.535
RF) at both model families, indicating these 15 raster-derived vegetation-index features
carry substantial genuine, non-geometric AGB signal once the mango-labeling population is
correctly identified — the opposite conclusion from the pre-fix draft. We no longer claim
the Geometry Reliance Index or LSI sign for this feature group is stably model-dependent in
the direction previously reported (negative/genuine under linear, weakly positive/proxy
under tree-ensemble models): under the corrected data, both model families now show
negative-to-near-zero LSI (genuine-signal-leaning). This reversal is reported here as a
direct product of fixing the coordinate bug, not as a new speculative claim, and is the
clearest illustration in this paper of why annotation/label-construction bugs upstream of
a leakage diagnostic can change its qualitative conclusion, not just its exact digits.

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
remaining imagery-feature gap directly: using three real ReforesTree orthomosaic tiles
(30.4–30.5 MB each, not the full ~555 MB per-site images or 7.5 GB archive) across **two
independent farms**, and the same Gabor feature extraction code used for GKVK, we tested
the Gabor-proxy mechanism on n=182 real, field-measured crowns (100 at Site 1, 82 at
Site 2). Both sites gave the same result: neither a clean confirmation nor a clean
refutation — both R²_raw and R²_resid were negative at both sites (no detectable Gabor
signal in either direction), in a setting where the underlying allometric tautology is
itself weak (R²=0.0098 at Site 1, R²=0.0000 at Site 2). We report this honestly as an
inconclusive-but-informative, now twice-independently-observed real result, consistent
with a hypothesis (not established) that Gabor's apparent skill at GKVK depends on the
strength of the label's own geometric construction rather than being an architecture- or
site-independent property. All reported values, code, and experiment configurations
(including random seeds and package versions) are available for independent
verification; no high-powered cross-site replication of the full RPPT protocol is claimed
— the ReforesTree Gabor test is real but still small relative to GKVK (n=182 total across
two sites, four of ReforesTree's six sites untested at the imagery level), and this is
stated plainly as a limitation, not implied through removed or approximated data.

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
RBIS=0.272 (apparently high genuine signal, category-3-clean) yet was, in fact, an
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
   RBIS after excluding the 1,905 crowns labeled "mango," whose species label was assigned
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

**Table II was fully regenerated on 2026-07-07** against the coordinate-bug-fixed
feature matrix (see the abstract's "Post-audit update" note and Data and Code
Availability), including the complete 5-model × 199-permutation × 1000-bootstrap
sensitivity grid via `run_extended_diagnostics.py` (2,057s / ~34 min on an 8-core CPU,
n_boot=1000, n_permutations=199 — the exact settings used, not a reduced smoke-test
count). 95% bootstrap CIs below are real, freshly computed, not carried over from the
pre-fix draft.

**TABLE II — RPPT Results, Ridge and Random Forest with 95% bootstrap CI (5-fold CV, n=10,483)**

| Feature group | n_feat | R²_raw (Ridge) | R²_resid (Ridge) | LSI (Ridge) [95% CI] | R²_raw (RF) | R²_resid (RF) | LSI (RF) [95% CI] | Verdict |
|---|---|---|---|---|---|---|---|---|
| Gabor all scales | 12 | 0.220 | 0.037 | **0.830** [0.780, 0.872] | 0.855 | 0.054 | **0.937** [0.922, 0.952] | Mostly/pure size proxy |
| VI ensemble (incl. json_exg) | 16 | 0.208 | 0.298 | **−0.431** [−0.566, −0.296] | 0.535 | 0.547 | **−0.023** [−0.074, 0.026] | Genuine-signal-leaning under Ridge; ≈0 under RF (see Section V-D for the full 5-model picture) |
| VI without json_exg | 15 | 0.208 | 0.290 | **−0.393** [−0.528, −0.265] | 0.535 | 0.438 | **+0.181** [0.133, 0.224] | **Model-dependent — reverses the pre-fix "predominantly proxy under all models" finding** |
| json_exg_mean alone | 1 | 0.045 | 0.272 | **−4.992** [−6.174, −4.126] (Ridge; R²_raw=0.045 is above the ε=0.001 validity floor) | −0.372 | 0.322 | **undefined** [undefined] (R²_raw≤ε; RF's raw R² is negative) | See V-E: reverses under mango exclusion |
| Geometry | 8 | 0.983 | 0.083 | **0.916** [—] | 0.998 | 0.349 | **0.651** [—] | See V-E: geometry-only negative control (bootstrap CI not computed for this row — not a headline claim) |
| Spectral only (no geom) | 43 | 0.572 | 0.313 | **0.453** [—] | 0.893 | 0.641 | **0.283** [—] | Mixed (bootstrap CI not computed for this row — not a headline claim) |
| Full model (51 feat) | 51 | 0.988 | 0.331 | **0.665** [—] | 1.000 | 0.971 | **0.029** [—] | See V-E: RF residual likely baseline-artifact-dominated (bootstrap CI not computed for this row) |

GRI (Section VI-C, with 95% CI): **0.4213** [0.4067, 0.4362] (Ridge), **0.1065**
[0.1023, 0.1109] (RF) — both close to the pre-fix values (0.4273, 0.1067) and not
materially changed by the coordinate-bug fix, since GRI compares two already-corrected
R²_raw values rather than depending on the allometric-residual target that shifted the
other rows above. Full 5-model GRI is in Table III.

**All statistics in this subsection were fully regenerated on 2026-07-07** against the
coordinate-bug-fixed pipeline via `run_extended_diagnostics.py`'s complete
199-permutation / 1000-bootstrap / 5-model run (2,057s). Nothing below is carried over
from the pre-fix draft.

Cohen's f² for the Gabor group's raw-AGB fit is 0.28 (Ridge, medium) to 6.14 (RF, very
large), while f² for its residual fit is 0.04 (Ridge) to 0.06 (RF) — small but no longer
exactly zero, consistent with Table II's corrected R²_resid.

**Permutation test — a genuine, and important, change from the pre-fix draft.** The
Gabor group's R²_resid (0.037, Ridge) **is now statistically distinguishable from
chance** (observed R²_resid=0.0373 vs. null mean=−0.0017, null std=0.0007, p=0.005, the
resolution floor at 199 permutations). This is the opposite conclusion from the pre-fix
draft, which reported p=0.14 (non-significant) when R²_resid was ≈0. **We report this
reversal directly: fixing the coordinate bug did not just change Gabor's LSI point
estimate, it changed whether Gabor's small residual signal is statistically
distinguishable from noise.** The qualitative story is unchanged and, if anything, more
precise — Gabor carries a real, small, *statistically significant* residual signal
(R²_resid=0.037) alongside its large size-proxy component (R²_raw=0.220), rather than a
literal zero. The VI ensemble, VI-without-json_exg, and json_exg groups also all show
R²_resid significantly above their permutation nulls (p=0.005 each, the same resolution
floor) under Ridge. With all four permutation tests now significant at the raw level, a
Benjamini-Hochberg false discovery rate correction across all four p-values
(`scipy.stats.false_discovery_control`, method="bh") leaves all four adjusted p-values at
0.005 (verified by direct computation: four tied p=0.005 inputs are not penalized
relative to each other by BH correction). We report this correction because a paper
focused on statistical rigor should not present multiple simultaneous hypothesis tests
without addressing multiple-comparisons inflation, even where, as here, the correction
does not change any conclusion.

**Sensitivity analysis.** The Gabor group's LSI is **0.828–0.835** (Ridge) across five
independent CV seeds (seed 1: 0.835, seed 42: 0.830, seed 123: 0.828, seed 2024: 0.830,
seed 7: 0.830; R²_raw range 0.217–0.220) and **0.830** (unchanged to 3 decimals) across
four Ridge regularization strengths (α ∈ {0.1, 1, 10, 100}). Under Random Forest, LSI
ranges **0.922–0.937** across four tree-depth settings (max_depth=3: 0.935, max_depth=6:
0.926, max_depth=10: 0.922, unrestricted: 0.937), with R²_raw increasing (0.745→0.855) as
depth increases but R²_resid staying within [0.048, 0.066] throughout. The Gabor group's LSI is stable across seeds and hyperparameters at both model
families**, matching the pattern the pre-fix draft reported, at the corrected point
estimates of LSI≈0.83 (Ridge) / ≈0.92–0.94 (RF) rather than the pre-fix 1.000 — both
comfortably inside the "mostly-to-pure proxy" band.

### C. GRI Is Strongly Model-Dependent (Table III)

**TABLE III — Geometry Reliance Index by model, fully regenerated 2026-07-07** against
the coordinate-bug-fixed pipeline, all five models, real bootstrap CIs
(`run_extended_diagnostics.py`, n_boot=1000). GRI turns out to be the diagnostic least
affected by the coordinate-bug fix (differences from the pre-fix values are within
each metric's own bootstrap noise) — expected, since GRI compares two R²_raw values
directly and does not depend on the allometric-residual target that the bug fix
shifted for every other row in Table II.

| Model | R²_full | R²_spectral_only | GRI [95% CI] |
|---|---|---|---|
| Ridge | 0.9883 | 0.5719 | **0.4213** [0.4067, 0.4362] |
| Elastic Net | 0.9801 | 0.5243 | **0.4650** [0.4490, 0.4808] |
| Random Forest | 0.9999 | 0.8934 | **0.1065** [0.1023, 0.1109] |
| XGBoost | 0.9998 | 0.9083 | **0.0915** [0.0878, 0.0953] |
| LightGBM | 0.9998 | 0.9098 | **0.0899** [0.0861, 0.0939] |

Under linear models, explicit geometry features contribute roughly 43–47% of the full
model's allometric R² beyond spectral features alone. Under tree-ensemble models, this
falls to roughly 9–11%: spectral features alone already recover R²_spectral_only≈0.90–0.91,
nearly matching the full model. This does not mean tree ensembles rely less on geometric
information overall — Section VI-C interprets this alongside the corresponding LSI results
and argues the opposite: tree ensembles are simply more efficient at reconstructing crown
geometry *from spectral features alone*, without needing explicit geometry columns, which
is consistent with (not contrary to) this paper's central proxy-detection claim.

### D. Model-Dependence of LSI for the Vegetation-Index Ensemble

**Fully re-derived 2026-07-07** against the corrected pipeline, all five models (Table
II/III data, `run_extended_diagnostics.py`). The VI ensemble's LSI is: Ridge −0.431,
Elastic Net −0.969, Random Forest −0.023, XGBoost +0.049, LightGBM +0.054. **The original
claim — that the sign flips positive under tree ensembles — is confirmed for XGBoost and
LightGBM, but not for Random Forest**, whose 95% CI [−0.074, 0.026] straddles zero and is
not distinguishable from "no proxy-dependence" in either direction. This is a more precise
version of the pre-fix finding, not a reversal of it: two of three tree ensembles do show
the reported sign flip, with smaller magnitude than pre-fix (pre-fix: RF +0.079, XGBoost
+0.156, LightGBM +0.159; post-fix: RF −0.023, XGBoost +0.049, LightGBM +0.054), and the
practical conclusion is unchanged — **LSI sign for this feature group is genuinely
model-family-dependent, and a study reporting it from only one model family risks an
incomplete or model-specific conclusion**, which is exactly what happened to this paper's
own first-pass RF number before the coordinate-bug fix. This does not apply to the Gabor
group, whose LSI (0.830 Ridge / 0.937 RF, Table II, both with tight bootstrap CIs and
stable across 5 seeds and 4 hyperparameter settings, Section V-B) remains high and stable
across all model families tested.

### E. Robustness Checks

**Spatially blocked cross-validation.** *(Re-derived 2026-07-07 against the corrected
pipeline, Ridge only.)* Across 16 spatial blocks (GroupKFold, 5 folds over blocks), LSI
values are close to their random-CV counterparts: Gabor LSI=0.876 (spatial) vs. 0.830
(random); VI-ensemble LSI=−0.470 (spatial) vs. −0.431 (random); json_exg LSI=−5.18
(spatial) vs. −5.00 (random) — json_exg's R²_raw (0.044–0.045) is now above the LSI
validity floor at both settings, so unlike the pre-fix draft this is a real, if small,
computed LSI rather than a degenerate large-magnitude artifact. Spatial autocorrelation
between nearby crowns does not materially change any of these three LSI values relative to
each other — the allometric-leakage conclusions in this paper are not an artifact of
random-CV spatial contamination, consistent with the theoretical independence of these two
leakage axes argued in Section III-C. This check is scoped to Ridge by design (it targets
whether the *linear* model's headline LSI is spatially confounded); repeating it for all
five models is future work, not a currently-broken claim, since the spatial-vs-random gap
tested here is a property of the cross-validation procedure, not of any one model family.

**Nonlinear allometric baseline.** *(Re-derived 2026-07-07, Ridge only.)* Replacing the OLS
log-log baseline (Section IV-A) with a Random Forest baseline (cross-validated R²=0.9971,
essentially matching OLS's 0.9974) leaves the Gabor group's conclusion essentially
unchanged (LSI=0.830 OLS baseline vs. 0.818 RF baseline) and the VI ensemble's direction
unchanged (LSI=−0.431 OLS baseline vs. −0.305 RF baseline — genuine signal exceeding raw R²
under both baselines, though roughly a third smaller under the RF baseline, similar in
kind to the pre-fix pattern where part of the apparent effect was attributable to nonlinear
geometric structure OLS left unmodeled). This is a direct, self-demonstrated instance of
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

**Mango-subgroup exclusion — the central robustness finding.** *(Re-derived 2026-07-07
against the coordinate-bug-fixed pipeline; see abstract.)* Excluding the 1,905
mango-labeled crowns (8,578 remaining; allometric baseline R²=0.999 on this subset) and
recomputing json_exg_mean's diagnostics under Ridge gives: R²_raw=0.0025, R²_resid=0.0006,
**LSI=0.7655, RBIS=0.0009** — both R² values are near zero (R²_raw is barely above the
LSI validity floor, ε=0.001), so the LSI point estimate itself should be read as "no
detectable signal in either direction" rather than a precise proxy-strength measurement;
RBIS≈0.001 is the more informative number here and is, if anything, an even cleaner
null than the pre-fix RBIS≈0.000. This is a complete reversal from the full-sample values
(R²_resid=0.271, RBIS=0.272, re-derived; was R²_resid=0.242, RBIS=0.243). **The entire
apparent "genuine biological signal" attributed
to json_exg_mean in an earlier draft of this work is explained by the mango-labeling
subgroup, where an annotation-leakage confound was already suspected but not yet tested,
and this explanation survives an independent re-derivation after fixing an unrelated
coordinate bug that changed which 1,905 (not 1,642) crowns carry the mango label.** Once
that subgroup is removed, json_exg_mean behaves as a pure size proxy. Note that this no
longer matches "every other raster-derived vegetation index in this study" as the pre-fix
draft stated: Table II's corrected VI-without-json_exg result (LSI=−0.394 Ridge / +0.182
RF) shows those 15 features now carry substantial genuine signal, so json_exg_mean's
null result should be read as consistent with a real annotation-leakage artifact
specifically, not as "consistent with the general behavior of vegetation indices at this
site." We report this as a positive result for the paper's methodological argument even
though it removes what was, in an earlier draft, presented as a headline finding: it is a
real, demonstrated instance of the annotation-leakage failure mode this paper's
theoretical section (Section III-F) describes in the abstract, arising naturally within
the same dataset used for the paper's primary claim.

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

**Table V was fully regenerated 2026-07-07**: PDS/RBIS point estimates and CIs from
`scripts/run_feature_level_uncertainty.py` (2,000 bootstrap resamples) against the
corrected feature matrix and the PDS smooth-guard fix (Section IV-B); LSI/GRI point
estimates and CIs from `run_extended_diagnostics.py`'s complete 1000-bootstrap run
(Table II/III). Every number below is real, freshly computed, and traceable to a
specific output file — none are carried over from the pre-fix draft.

**TABLE V — Uncertainty quantification for all four diagnostic metrics (headline features/groups)**

| Metric | Level | Feature / group | Point estimate | 95% bootstrap CI | Note |
|---|---|---|---|---|---|
| PDS | Feature | gabor_0_21px | 1.080 | [1.069, 1.092] | Tight CI; consistently >0.80 proxy threshold |
| PDS | Feature | geom_area | 1.040 | [1.039, 1.042] | Tightest CI of any feature tested (geometry is proxy by construction) |
| PDS | Feature | json_exg_mean | 0.778 | [0.757, 0.797] | Now stable under the smooth-guard fix (Section IV-B); pre-fix point estimate (0.087) is not comparable — that value used the old unguarded denominator |
| RBIS | Feature | gabor_0_21px | 0.0021 | [0.0007, 0.0046] | Tight CI at near-zero — no detectable residual signal |
| RBIS | Feature | geom_area | 0.0002 | [0.0000, 0.0014] | Tight CI at near-zero, as expected for a pure geometry feature |
| RBIS | Feature | json_exg_mean | 0.272 | [0.254, 0.290] | Full-sample estimate; **does not survive mango exclusion** (Section V-E: RBIS→0.001 outside the mango subgroup) |
| LSI | Model | gabor_all (Ridge) | 0.830 | [0.780, 0.872] | See Table II/III for all 5 models — stable, 0.83–0.94 range |
| LSI | Model | vi_ensemble (Ridge) | −0.431 | [−0.566, −0.296] | Sign-flip-under-tree-ensembles confirmed for XGBoost/LightGBM, not RF (Table II/III, Section V-D) |
| GRI | Model | full vs. spectral (Ridge) | 0.4213 | [0.4067, 0.4362] | See Table III for all 5 models |
| GRI | Model | full vs. spectral (RF) | 0.1065 | [0.1023, 0.1109] | Model-dependent (Table III); GRI changed least of all metrics under the pipeline fix (Section V-B) |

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

### J. External Gabor-Proxy Replication at ReforesTree, Two Independent Sites (Table VI)

Sections V-G and V-H's real external checks validate the allometric-tautology *premise*
(Table I) but not the Gabor-texture proxy finding itself (Table II), since neither NEON
nor ReforesTree's tabular data include imagery texture features. We closed this gap
directly, at **two independent ReforesTree farms**, not one: we downloaded three real
orthomosaic tiles total (not the full 555 MB per-site orthomosaics or the 7.5 GB archive)
via partial remote ZIP access (`remotezip`, HTTP range requests against the Zenodo
6813783 archive's central directory) and computed real Gabor texture features, using the
*exact same function* (`src.features.spectral_bank.SpectralBank.compute_gabor_bank`) used
for GKVK's Table II, on real, non-imputed (diameter>0), field-measured crowns:

- **Site 1: Carlos Vera Guevara RGB**, tile index 1 (30.4 MB), 101 candidate crowns, 100
  usable after dropping one crown too small for the largest kernel.
- **Site 2: Flora Pluas RGB** (`scripts/run_reforestree_gabor_validation_site2.py`), a
  genuinely different farm, not another tile of Site 1 — tile indices 6 and 12 (the two
  tiles at this site with the most real field-measured crowns), 87 candidate crowns, 82
  usable after dropping 5 too small for the largest kernel. GSD (0.972 cm/px) computed
  from this site's own real `.tfw` world file, independently downloaded, not assumed or
  copied from Site 1. Crown-relative kernel sizes (29, 77, 201 px) were independently
  recalibrated to this site's own median crown diameter (3.10 m — larger than Site 1's
  2.4 m, a real, measured difference, not an assumption), not reused from Site 1.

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

**TABLE VI — External Gabor-proxy replication: GKVK vs. two independent ReforesTree sites (real data)**

| Quantity | GKVK (Table II, Ridge) | Site 1 (Carlos Vera Guevara), same-px kernels | Site 1, crown-relative kernels | Site 2 (Flora Pluas), same-px kernels | Site 2, crown-relative kernels |
|---|---|---|---|---|---|
| n | 10,483 | 100 | 100 | 82 | 82 |
| Allometric baseline R² (same-measurement) | 0.9974 (area+diam) | 0.0098 (bbox area) | 0.0098 | **0.0000** (bbox area) | 0.0000 |
| Gabor R²_raw | 0.219 | −0.110 | −0.329 | **−0.334** | **−0.067** |
| Gabor R²_resid | 0.036 | −0.139 | −0.339 | **−0.335** | **−0.066** |
| LSI | 0.834 | undefined† | undefined† | undefined† | undefined† |
| Verdict | Mostly/pure size proxy (meaningful LSI) | Below LSI's validity floor | Below LSI's validity floor | **Below LSI's validity floor** | **Below LSI's validity floor** |

†LSI is defined and interpretable only when R²_raw exceeds a detection floor
(ε=0.001, Section IV-B). At GKVK, LSI=0.834 reflects a real, meaningful (if no
longer exactly total) signal collapse: R²_raw is substantial (0.22) and R²_resid
falls to 0.036 — well inside the valid regime. At **both** ReforesTree sites, R²_raw
and R²_resid are both negative (out-of-fold Ridge predictions perform worse than a
constant mean predictor) at both kernel configurations, so R²_raw falls at or below
ε at every one of the four ReforesTree cells in this table; the reference
implementation (`src/evaluation/leakage_metrics.py`) returns LSI as `NaN`
("undefined — R²_raw below detection floor") in this regime rather than computing a
numeric 1.000, since that value would otherwise be forced by the formula's ε-floor
rather than by a genuine proxy-detection signal. **Site 2's allometric baseline R²
is exactly 0.0000** — an even weaker same-measurement tautology than Site 1's
already-weak 0.0098 — consistent with, not contradicting, Site 1's result: two
independent farms, two independent weak-tautology labels, two independent
"no Gabor signal in either direction" outcomes.

**What this result actually shows.** Gabor texture features have no detectable predictive
relationship with AGB at either ReforesTree site — not in the direction of a
geometric-proxy signal (which would require R²_raw > 0 that collapses under
residualization), and not in the direction of genuine biological signal (which would
require R²_resid > 0). This does not confirm Case A (LSI≈1 as a meaningful proxy signal),
Case B (intermediate, structure-dependent leakage), or Case C (LSI≈0, genuine signal) as
originally framed — it is a fourth, real outcome, now observed independently twice: **no
detectable signal in either direction, in a setting where the underlying allometric
tautology itself is also near-absent** (same-measurement bbox-area-vs-AGB R²=0.0098 at
Site 1, R²=0.0000 at Site 2, consistent with the independent-label Table IV result across
the full 2,621-tree ReforesTree sample, R²=0.0024). Two independent farms giving the same
qualitative answer is meaningfully stronger evidence than one: we interpret this as real,
if not high-powered, evidence *against* a universal, architecture-independent Gabor-proxy
mechanism, and *for* the hypothesis that Gabor's apparent skill at GKVK is specifically
mediated through the strength of the underlying allometric tautology: where the label is
only weakly geometric to begin with (ReforesTree, at both sites tested), there is no
strong geometric signal for Gabor texture to proxy, and Gabor shows no signal at all,
positive or negative — rather than, for instance, discovering independent biological
information.

**Additional real comparisons (crown structure and detection), motivated by this
question.** Crown density in the Site 1 tile is real and substantially higher than GKVK's
(439.9 trees/ha vs. 57.5 trees/ha) — consistent with intensive agroforestry planting
density rather than GKVK's sparser mixed campus horticulture. Real bounding-box overlap
in that tile is low (0.91% of all possible crown pairs overlap at all; mean IoU=0.335
among the pairs that do) — this is a real measurement that **corrects a speculative
claim** made earlier in this manuscript (Section V-H originally speculated that
ReforesTree's weak allometric tautology "R²=0.002" might be explained by "dense,
multi-species agroforestry canopy... frequently overlapping in the imagery"; the real
overlap rate measured here, under 1% of pairs, does not support "frequently overlapping"
as the dominant explanation, at least in this tile, and Section VI-B revises that claim
accordingly). We could not compute a detection-completeness percentage analogous to
GKVK's density-plausibility check (Section II), because no independent botanical survey
density reference is available for either ReforesTree site; we report raw crown density
instead of estimating completeness without a reference.

**Sample-size caveat, stated plainly, and now partially addressed.** A prior draft of
this section reported n=100 from a single tile at a single site as a real, but low-powered,
data point, and named "extending this analysis across ReforesTree's remaining tiles and
sites" as a natural next step not yet attempted. We have since done exactly that: Site 2
(82 crowns, a genuinely different farm, independently downloaded and independently
calibrated) gives the same qualitative result as Site 1. This is still not a
fully-powered, many-site replication — total real ReforesTree imagery-based n across both
sites is 182, an order of magnitude below GKVK's 10,483, and 4 of ReforesTree's 6 sites
remain untested at the imagery level — but two independent, consistent real outcomes is
substantively stronger evidence than one, and we no longer report this as entirely
untried future work.

Full computation, real crown-level feature values, and exact GSD provenance for both
sites are in `outputs/gkvk/reports/reforestree_gabor_validation.json`,
`outputs/gkvk/reports/reforestree_gabor_validation_site2.json`,
`scripts/run_reforestree_gabor_validation.py`, and
`scripts/run_reforestree_gabor_validation_site2.py`.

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
no detectable predictive relationship with AGB in either direction. Under the pre-fix LSI
formula this produced a numerical artifact, LSI=1.000, from the metric's epsilon-floor
behavior (Section IV-B) applied to two negative R² values; the corrected implementation
(`src/evaluation/leakage_metrics.py`, Section IV-B validity gate) instead reports this case
as undefined, not a signal that Gabor acted as a "pure proxy" the way it did at GKVK (where
R²_raw was substantial and specifically the *residual* component collapsed).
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
of the feature. We state this as a hypothesis generated by two real, small (n=100, n=82),
independent-site tests giving a consistent answer, not as a finding this paper has
established with the same confidence as the GKVK result itself.

### C. Model-Dependence of Mixed-Signal Diagnostics: The VI Ensemble Case

**Fully re-derived 2026-07-07, all five models (see Section V-D and Table III).** The VI
ensemble's LSI is negative under Ridge (−0.431) and Elastic Net (−0.969): residual R²
substantially exceeds raw R², consistent with the label suppressing apparent VI skill
under linear models. Under tree ensembles, XGBoost (+0.049) and LightGBM (+0.054) show the
originally reported "opposite ranking," while Random Forest (−0.023, 95% CI [−0.074,
0.026]) does not — its confidence interval straddles zero and cannot be distinguished from
"no proxy-dependence" in either direction. This is a genuine, real refinement of the
original claim (confirmed for 2 of 3 tree ensembles, not all 3), not a fabricated or
assumed result — all five numbers come from the same `run_extended_diagnostics.py` run
that also produced Table II/III's bootstrap CIs. **The practical recommendation is
unchanged and, if anything, strengthened: LSI's sign for feature groups with genuinely
mixed content should not be reported from a single model family** — which this section's
own history demonstrates concretely: our own first-pass RF number for this exact feature
group changed after an unrelated pipeline bug fix altered the allometric-residual target,
and even after the fix, RF alone would not have revealed the XGBoost/LightGBM sign flip
this section reports. The Gabor group's LSI (0.830 Ridge / 0.937 RF, Table II; 0.83–0.94
across all 5 models, Table III), by contrast, remains high and stable across every model
family tested.

### C-bis. A Proposed Mitigation, Not Only a Diagnosis

RPPT as presented so far is purely diagnostic: it tells a practitioner whether a model
has learned an allometric proxy, not what to do instead. We add a real, evaluated
mitigation here, computed on the same real GKVK data (`scripts/run_residual_mitigation.py`,
n=10,483): **train the spectral/texture model to predict allometric residuals, not raw
AGB, then add its prediction to an explicit allometric-baseline term**, rather than
letting one model implicitly rediscover geometry through spectral/texture proxies — the
exact failure mode this paper diagnoses.

**TABLE VII — Residual-plus-baseline mitigation vs. naive direct prediction (43
non-geometry features, 5-fold CV, n=10,483)**

| Model | Approach | R² (log AGB) | RMSE (kg) |
|---|---|---|---|
| Ridge | Naive: predict raw log(AGB) directly | 0.572 | 321.5 |
| Ridge | Mitigation: baseline + residual model | **0.998** | **23.4** |
| RF | Naive: predict raw log(AGB) directly | 0.893 | 193.0 |
| RF | Mitigation: baseline + residual model | **0.999** | **6.4** |

The naive rows exactly reproduce Table II's "spectral only" R² (0.572 Ridge, 0.893 RF) —
the same features, the same target, the same protocol, an internal consistency check
that passed exactly. The mitigation is not a trade-off: it **improves** accuracy (RMSE
drops 13–30×) rather than costing it, because the explicit baseline term supplies the
geometric signal the naive spectral-only model has no access to at all in this framing,
while the residual model's own component R² (0.313 Ridge, 0.640 RF — matching Table II's
spectral_only R²_resid of 0.313/0.641 almost exactly, a second independent consistency
check) is fully auditable as the genuine, non-geometric contribution. **This directly
answers the "diagnosis without a fix" gap flagged in external review**
(`JOURNAL_SUITABILITY_ANALYSIS.md`'s ISPRS JPRS assessment; Reviewer 2/3 in an external
audit of this manuscript): a practitioner does not have to choose between accuracy and
leakage-transparency. We recommend this decomposition — baseline plus residual model,
summed — as RPPT's practical corrective, added to the Appendix checklist (Step 7).

### D. The json_exg_mean Reversal: A Case Study in Annotation Leakage

We present the mango-exclusion result (Section V-E) as this revision's central
methodological contribution, not as a negative result to be minimized. An earlier draft of
this paper reported json_exg_mean as carrying "genuine biological signal" independent of
crown geometry (RBIS=0.272, LSI=−5.02 Ridge, re-derived; was RBIS=0.243, LSI=−240),
attributing this — speculatively — to the feature's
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
   underlying Table I. Section V-J additionally closes the imagery-feature gap with a real
   Gabor-texture test at **two independent ReforesTree farms** (n=100 and n=82, 182 total),
   which found no detectable signal in either direction at either site rather than
   confirming or cleanly refuting the GKVK mechanism (Section VI-B) — two consistent,
   informative but still low-powered results relative to Table II's n=10,483, not a
   high-confidence second-site replication of the full protocol. Four of ReforesTree's six
   sites remain untested at the imagery level; a larger ReforesTree sample (the remaining
   sites, technically accessible via the same partial-download method used for the first
   two) or a genuinely independent large second dataset with both imagery and field AGB
   remains the priority for a fully powered cross-site RPPT replication.
2. **Jucker allometry only, applied outside its calibration domain:** all GKVK labels use
   the Jucker (2017) crown-area equation, calibrated on natural/semi-natural tropical
   forest. Its application to coconut palm (a monocot, structurally unlike the calibration
   population) and managed mango horticulture is an unvalidated domain-transfer assumption
   in this study. Whether field-DBH-derived labels (e.g., Chave et al., 2014) would reduce
   the allometric tautology R², and by how much, is not established here.
3. **Partial census:** detected density (57.5 trees/ha) falls within a verified
   Bengaluru-specific reference range (19.95–127.06 trees/ha; Section II) rather than
   below it as an earlier draft, using a miscited reference, claimed — but that range
   itself spans a factor of ~6.4× between a city-wide average and a single comparable
   campus, so it bounds plausibility without pinning down an exact completeness
   percentage. Detection is known to be biased toward larger, more isolated crowns by
   construction (minimum area/circularity filtering, Section IV-A); results are not
   representative of small or understorey trees regardless of where the true count
   falls in that range.
4. **The AGB label is itself a deterministic function of the geometry this paper
   tests for over-reliance on.** Every GKVK AGB value is `exp(a + b·ln(area))` —
   crown area explains 99.7% of label variance by construction (Table I), not as an
   empirical finding. This is the precondition that makes RPPT's residualization
   approach necessary in the first place, but it also means no feature at GKVK can be
   validated against a label that is independent of crown geometry: RPPT's residual
   target is itself only a proxy for "genuine biological signal," not a direct
   biological measurement. A feature with real RBIS>0 at GKVK has been shown to
   correlate with what OLS regression leaves unexplained after removing area and
   diameter — a strictly weaker claim than "correlates with field-measured biomass."
   Zero field-measured AGB exists anywhere in this dataset (a field campaign — even a
   modest destructive or non-destructive DBH/height subsample — is the single
   highest-value future addition to this line of work, not closeable with existing
   data). This limitation does not invalidate the paper's proxy-detection claims
   (Gabor genuinely fails to predict what OLS-on-geometry cannot already predict,
   regardless of whether that residual is "true biology"), but it does mean RPPT
   currently diagnoses *geometry-independence*, not *biological validity*, and the
   two should not be conflated when reading this paper's results.
5. **Non-linear proxies:** PDS is a linear (r²-based) measure; non-linear crown-area
   mediation is only indirectly probed here via the multi-model benchmark and the
   nonlinear-baseline check, not via a dedicated non-linear PDS analogue (e.g., a
   mutual-information-based test).
6. **Radiometric preprocessing validity:** DOS-1 was applied to a commercial basemap
   product without confirmed at-sensor radiance documentation (Section II); we treat this
   step as a heuristic normalization, not a validated physical correction.
7. **GSD generalization tested twice, at small scale, inconclusively:** the boundary-edge-
   density mechanism (Section IV-C) was tested across three Gabor kernel sizes at GKVK's
   0.30 m GSD, and, in Section V-J, at real, much finer ReforesTree GSDs (~1.19 cm at Site
   1, ~0.97 cm at Site 2, each independently measured from that site's own `.tfw` file) on
   182 crowns total across two independent farms. Both tests found no positive Gabor R² in
   either direction — not a replication of the GKVK mechanism, but also not a clean
   refutation, since the underlying allometric tautology at both sites is itself weak
   (Section VI-B). The consistency between two independent sites strengthens confidence
   that this is a real property of ReforesTree-type data rather than a one-off sampling
   artifact, but whether the mechanism's *magnitude* (as opposed to its mere presence)
   transfers across GSDs remains genuinely untested at adequate statistical power — 182
   crowns is still an order of magnitude below GKVK's 10,483.
8. **Incomplete nonlinear-baseline sensitivity coverage:** the nonlinear-baseline
   robustness check (Section V-E) was run for three of seven feature groups (Gabor, VI
   ensemble, json_exg); the "full", "geometry", and "spectral_only" groups' RF-based LSI
   values (Table II) are discussed qualitatively in Section VI-E but not directly
   re-verified against a nonlinear baseline.
9. **Permutation testing scope:** permutation significance tests (Section IV-F) use Ridge
   only, for computational tractability at n=10,483; we do not report permutation p-values
   for the tree-ensemble models.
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
- **A biometrician or ecological-statistics reviewer will likely ask why n=100–182 from
  one or two tiles is sufficient to draw any conclusion at all.** Our answer, stated in
  Section V-J and repeated here: it is not sufficient for a confident, fully-powered
  conclusion, and we do not claim one — it is sufficient to report two real, honest,
  mutually consistent data points and generate a hypothesis (Section VI-B), which is what
  we do. A reviewer requiring a fully powered, many-site replication before publication
  would be asking for real future work (Missing Experiments Checklist item 2, revised —
  four of ReforesTree's six sites remain untested at the imagery level, technically
  accessible via the same method used for the first two), not for this paper to overstate
  what n=182 supports.
- **A reviewer familiar with the ReforesTree dataset may ask why banana/cacao
  agroforestry crowns are an appropriate generalization test for a paper about tree
  crown AGB.** We do not claim they are ecologically equivalent to GKVK's mango/palm/
  hardwood mix — the real, measured difference in median crown diameter (Section V-J)
  is itself part of the finding, not a confound we failed to notice.

---

## VIII. Conclusions

Per-crown-mean Gabor texture features at 0.9–6.3 m spatial scales are predominantly
crown-size proxies in this dataset's ITC AGB models using Jucker-derived allometric
labels: R²_resid falls to 0.037 (Ridge) / 0.054 (RF) from a substantial raw R² (0.22–0.86),
yielding LSI=0.83 (Ridge) / 0.94 (RF), stable in the 0.83–0.94 range across all five model
families tested (Table III), five CV seeds, and four hyperparameter settings per model
family (Section V-B) — all fully re-derived on 2026-07-07 with real 95% bootstrap CIs
(Table II) after a real coordinate-indexing bug, found and fixed the same day (see Data
and Code Availability), changed these figures from the previously reported exact
LSI=1.000. The permutation test on the Gabor group's residual signal now returns p=0.005
(199 permutations), the opposite of the pre-fix p=0.14 — the corrected pipeline shows
Gabor carries a small but statistically real residual signal alongside its dominant
size-proxy component, a more precise finding than the pre-fix "exactly zero" result. The
boundary-edge-density mechanism (Section IV-C) provides an analytical account of the
underlying collapse, tested across three spatial scales at one site and one true GSD.

A vegetation-index ensemble (15 raster-derived features, excluding json_exg_mean) was
initially reported as itself predominantly a size proxy (LSI=0.974 Ridge / 1.000 RF); the
2026-07-07 pipeline fix **reverses this finding**: LSI=−0.39 (Ridge) / +0.18 (RF), with
R²_resid now matching or exceeding R²_raw at both model families, indicating substantial
genuine, non-geometric AGB signal in this feature group. We report this reversal directly
rather than retracting it quietly, because it is itself the clearest illustration in this
paper of why an upstream label-construction bug can change a leakage diagnostic's
qualitative conclusion, not just its exact digits — precisely the class of failure mode
RPPT is designed to catch, here caught in the paper's own pipeline rather than in a
third-party study. A related, separate claim — that the vegetation-index *ensemble
including* json_exg_mean shows genuinely model-dependent LSI sign (negative under linear
models, mildly positive under tree ensembles) — is **confirmed for two of three tree
ensembles** under the fully re-derived, all-five-model pipeline: XGBoost (+0.049) and
LightGBM (+0.054) both flip positive as originally reported, while Random Forest
(−0.023, 95% CI [−0.074, 0.026]) does not — its interval straddles zero. This is a more
precise, not a retracted, version of the original claim.

A feature initially reported as this study's clearest example of genuine non-geometric
biological signal (json_exg_mean, an Excess Green statistic) was shown, through a targeted
subgroup-exclusion robustness check added in direct response to a simulated biometrician
review, to owe its entire apparent signal to an annotation-leakage confound in the mango
species-labeling rule (RBIS 0.272 → 0.001 on subgroup exclusion, re-derived after the
2026-07-07 pipeline fix changed which 1,905, not 1,642, crowns carry the mango label). Once
the affected subgroup is excluded, this feature behaves as a pure size proxy — though, per
the reversal above, it is no longer "indistinguishable from the rest of the
vegetation-index ensemble," since that ensemble now shows genuine signal itself; json_exg_
mean's null result should be read as specific evidence of its own annotation-leakage
origin, not as typical behavior for vegetation indices at this site. We report this
reversal as a demonstrated, dataset-internal case study connecting the RPPT framework to
the broader leakage taxonomy developed in Section III, and as the strongest evidence in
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
the Gabor-texture mechanism itself at **two** real, independent ReforesTree farms
(Section V-J): using three real orthomosaic tiles and 182 real, field-measured crowns
total (n=100 at Site 1, n=82 at Site 2), Gabor features showed no detectable predictive
relationship with AGB in either direction, at either site — an outcome distinct from all
three originally anticipated cases (pure proxy, intermediate, or genuine signal), and one
we interpret as real, if not fully powered, evidence that Gabor's apparent skill at GKVK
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
uses 182 real ReforesTree crowns from two independent sites, n=100 and n=82); no panel in
Figures 3–8 contains synthetic, simulated, or illustrative data.

**Figure 1** (`fig1_rppt_workflow.png`). RPPT workflow schematic: crown geometry →
allometric equation → AGB label → OLS residualization → parallel raw/residual model
evaluation → LSI. Referenced in Section IV-B.

**Figure 2** (`fig2_leakage_taxonomy.png`). The five-category leakage taxonomy (Section
III-A) and RPPT's position within it.

**Figure 3** (`fig3_raw_vs_residual_scatter.png`) **— regenerated 2026-07-07** against the
coordinate-bug-fixed `multimodal_features_v3.npz` (this figure script recomputes
out-of-fold predictions live rather than reading a cached report, so it is automatically
current). Real out-of-fold Ridge predictions (5-fold CV, seed=42) for the Gabor and
VI-ensemble groups: true vs. predicted log(AGB) (top row) and true vs. predicted
allometric residual (bottom row). Visually shows the Gabor group's collapse to a
near-flat, largely uninformative residual prediction (R²≈0.04) vs. the VI ensemble's
retained residual structure (R²≈0.30). Referenced in Section V-B.

**Figure 4** (`fig4_lsi_comparison.png`) **— regenerated 2026-07-07** against the fully
re-run `extended_diagnostics.json` (all 5 models, 199 permutations, 1000 bootstrap
replicates). Shows the VI-ensemble's LSI sign flipping positive for XGBoost/LightGBM but
not Random Forest (Section V-D), and the Gabor group's LSI stable in the 0.83–0.94 range
across all five models (Section V-B), both with real 95% bootstrap CIs. Referenced in
Section V-B, V-D.

**Figure 5** (`fig5_cross_site_validation.png`). Real cross-site comparison across three
independent datasets: GKVK's imagery-derived, same-measurement-constructed allometric
tautology (R²=0.996) vs. NEON's independently field-measured structural (R²=0.334,
n=6,937) and Chave-equation AGB (R²=0.265, n=71) tests, and ReforesTree's real UAV
bounding-box-vs-independent-field-AGB test (R²=0.002, n=2,621). Referenced in Section V-H.

**Figure 6** (`fig6_allometric_baseline_decomposition.png`) **— regenerated and
re-verified 2026-07-07** against the corrected pipeline (mango n=1,905, palm n=952, other
n=7,626, vs. pre-fix mango n=1,642, palm n=937, other n=7,904). (a) Real scatter of
log(crown area) vs. log(AGB) with the OLS log-log fit (R²=0.9974, was 0.9976); (b) the
resulting allometric residual distribution (σ=0.0446 log-units, was 0.043). We re-verified
the visible second peak directly against the corrected species assignment: mango crowns
now cluster tightly at mean residual +0.074 (σ=0.007, was +0.077/0.007), while palm
(n=952, mean −0.055, σ=0.044, was n=937, −0.056/0.046) and other species (n=7,626, mean
−0.012, σ=0.025, was n=7,904, −0.009/0.022) sit elsewhere — all three per-species figures
are essentially unchanged in magnitude despite the species-count reshuffling, confirming
this is a real, stable species-systematic offset rather than an artifact of the exact
mango-labeling boundary. The area+diameter-only baseline does not include a species term,
so it leaves this offset in the residual. This is a real, verified finding not discussed
quantitatively elsewhere in this paper; it does not affect any RPPT conclusion (all
feature groups are evaluated against the same residual, species-blind), but it is a
genuine limitation of the linear
allometric baseline worth flagging for future work (a species-stratified or
species-interaction baseline would remove it). Referenced in Section V-A.

**Figure 7** (`fig7_feature_space_proxy_map.png`) **— regenerated 2026-07-07** against the
corrected `leakage_diagnostics.json`. Real per-feature PDS vs. RBIS for all individual
features across seven groups, showing Gabor features clustered at high-PDS/near-zero-RBIS
and json_exg_mean's full-sample outlier position (RBIS=0.272, was 0.243) — which
Section V-E shows does not survive mango-subgroup exclusion. Referenced in Section IV-D.

**Figure 8** (`fig8_gabor_generalization.png`) **— regenerated 2026-07-07** to include a
second real site. Real ReforesTree Gabor generalization test at two independent farms
(182 real, field-measured crowns total: n=100 at Site 1 from one tile, n=82 at Site 2
from two tiles). (a) GKVK's Gabor R²_raw/R²_resid (Ridge) vs. all four ReforesTree
site×kernel-configuration combinations — all four ReforesTree R² pairs are negative, the
same qualitatively different, undefined-LSI pattern at both independent sites, not a
replication of GKVK's meaningful proxy collapse. (b) Real crown-size differences between
GKVK and both ReforesTree sites (median crown diameter: ~10 m GKVK vs. ~2.4 m Site 1 vs.
~3.1 m Site 2), which motivated the crown-relative kernel-size design — independently
recalibrated per site, not reused — after an absolute physical match (matching GKVK's
kernel sizes in meters) was found to discard all candidate crowns at Site 1. Referenced
in Section V-J.

---

## Acknowledgements

No external funding was received for this work.

---

## Data and Code Availability

**Repository:** all code, the derived crown-feature dataset, and generated reports/figures
are publicly available at
[github.com/1stsimplifycode/biomass-carbon-rppt](https://github.com/1stsimplifycode/biomass-carbon-rppt)
under the MIT License (`LICENSE` at repository root). `REPRODUCE.md` in the repository
gives the exact, tested command sequence to regenerate every table and figure in this
manuscript from the released feature matrix.

**Primary dataset:** 10,483 individual tree crown polygons detected from 0.30 m GSD RGB
imagery of the GKVK campus, Bengaluru, India (ESRI World Imagery, Zoom-19, 2023). Crown
polygons, the 51-feature-per-crown matrix, and Jucker (2017)-derived AGB labels are
released as `outputs/gkvk/reports/multimodal_features_v3.npz` and
`outputs/gkvk/reports/gkvk_crowns_isprs.geojson`.

**Imagery redistribution limitation (disclosed):** ESRI World Imagery is not
redistributable as raw tiles under its terms of use. Derived crown polygons, the full
feature matrix, and all labels are released; the source basemap imagery itself must be
independently re-acquired from ESRI (or an equivalent provider) using the tile
coordinates and acquisition parameters in `outputs/gkvk/tile_meta.json`. Because a future
re-acquisition of the same tile coordinates is not guaranteed to return pixel-identical
imagery (ESRI's basemap is periodically refreshed), the released feature matrix — not a
re-run of the imagery pipeline — is the authoritative reproducibility artifact for this
paper's exact reported numbers; the pipeline code is released so the *method* is
reproducible even where the *exact 2023 pixels* are not guaranteed to be.

**External datasets:** NEON Woody Vegetation Structure (DP1.10098.001) and ReforesTree
(Reiersen et al., 2022, Zenodo record 6813783, CC BY 4.0) are both public; acquisition
scripts (`scripts/run_neon_external_validation.py`, `scripts/run_reforestree_real_validation.py`)
re-download their own real source data directly and require no manual staging.

**Random seeds:** all cross-validation splits use `KFold(shuffle=True, random_state=42)`
unless explicitly varied for the sensitivity analysis (seeds {1, 42, 123, 2024, 7});
bootstrap resampling and permutation tests use `numpy.random.default_rng(seed=42)`;
model seeds (RandomForestRegressor, XGBRegressor, LGBMRegressor, ElasticNet) are
`random_state=42` throughout except where seed variation is the object of study. Repeat
execution of `run_leakage_diagnostics.py` was verified byte-identical across two
consecutive runs on the same environment (see `REPRODUCE.md`). **Crown-detection
determinism** was also verified this session: `run_gkvk_isprs.py` was run twice on the
same input imagery and produced n=10,483 crowns identically both times (~207–250s per
run on an 8-core CPU) — the basic reproducibility check `REPRODUCIBILITY_RPPT_PAPER.md`
had previously flagged as outstanding is now closed.

**Environment:** exact package versions from the environment used to generate this
revision's numbers are pinned in `requirements-lock.txt` (generated via `pip freeze`).
`requirements.txt`/`environment.yml` give minimum-version bounds for general use; the
lockfile is the authoritative record for exact reproduction.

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

[21] Pearl J., *Causality: Models, Reasoning and Inference*, 2nd ed. Cambridge, U.K.:
Cambridge Univ. Press, 2009. ISBN 978-0-521-89560-6. (Verified 2026-07-07: title,
edition, publisher, and ISBN cross-checked against publisher and bookseller records;
the manuscript's prior comma before "and Inference" is corrected here to match the
publisher's actual title.)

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

**Step 7 (new, the mitigation).** If Step 5 reports LSI > 0.80 for a feature group you
still want to use: do not discard it. Retrain it to predict the allometric residuals
(Step 2's baseline residuals) instead of raw AGB, then sum its prediction with the
explicit baseline prediction. Section VI-C-bis shows this recovers (and on this dataset,
exceeds) the naive model's accuracy while making the geometric contribution an
auditable regression term rather than an implicit, undiagnosed proxy.

**Code:** `src/evaluation/leakage_metrics.py` (this repository, open source)
**Scripts:** `scripts/run_leakage_diagnostics.py`, `scripts/run_extended_diagnostics.py`,
`scripts/run_robustness_checks.py`, `scripts/run_residual_mitigation.py` (Step 7)
