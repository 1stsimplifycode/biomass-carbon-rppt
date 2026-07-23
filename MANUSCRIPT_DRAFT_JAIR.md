<!-- JAIR submission variant, derived from the authoritative MANUSCRIPT_DRAFT.md. Adds a
Related Work subsection (end of Introduction) and a General Formulation subsection
(Materials and Methods) generalizing RPPT beyond crown-level AGB, per JAIR's
methodological-contribution scope expectations. Base content is otherwise unchanged. See
outputs/submission/jair/README.md for the sequential-submission-only guardrail -- this
variant must never be submitted while the iForest submission is active. -->

# A diagnostic framework for allometric leakage in image-derived individual tree biomass models: the Residual Predictive Power Test

**Running title:** Allometric leakage diagnostics in tree-crown biomass models

Anindya Gupta ✉

Gandhi Krishi Vigyana Kendra (GKVK), University of Agricultural Sciences, Bengaluru, India

✉ Corresponding author: gupta.anindya.01@gmail.com

---

## Abstract

Individual tree crown (ITC) biomass studies from sub-metre aerial imagery frequently
report R²>0.80 for spectral or textural features, but such values can reflect recovery of
allometric geometry rather than genuine spectral prediction of above-ground biomass (AGB).
We term this "allometric leakage": when an AGB label is generated from a closed-form
allometric equation applied to a geometric measurement, any image feature correlated with
that geometry inherits predictive power over the label independent of biological content.
Because our AGB labels are themselves allometric, not field-measured, results below
are evidence about geometry-independence, not validated biomass-prediction accuracy. We
study 10,483 tree crowns detected at 0.30 m resolution from RGB imagery of the GKVK
campus, Bengaluru, India, with AGB labels from a species-specific crown-area allometric
equation (R²=0.997). We introduce the Residual Predictive Power Test (RPPT): a feature's predictive power on the
raw AGB label is compared against its power on the residual, yielding a Leakage
Sensitivity Index (LSI) with three companion metrics. Across five model families with
bootstrap intervals and permutation tests, Gabor texture features are predominantly
allometric size proxies, derived analytically from a boundary-edge-density mechanism,
though the exact magnitude (LSI=0.23–0.99) depends on how completely the residual accounts
for species-conditioned label construction. A subgroup-exclusion test initially traced one
vegetation-index feature's apparent biological signal to annotation leakage in a
species-labeling rule; extending this check to all 16 vegetation-index-family features and
to two independent baseline corrections shows the entire ensemble's apparent genuine,
model-family-dependent signal is the same artifact: no vegetation-index feature in this
dataset shows a demonstrated genuine, non-geometric signal. Independent checks on NEON (n=6,937/71) and
ReforesTree (n=2,621) field data show the tautology observed at GKVK is specific to labels
constructed directly from the tested measurement, and a Gabor replication at two
independent ReforesTree sites (n=100, n=82) found no detectable signal in either
direction. Finally, training on allometric residuals and summing with an explicit
geometric baseline recovers full accuracy (R²=0.998–0.999) while keeping the geometric
contribution auditable. All code, data, and package versions are publicly released.

**Keywords:** Individual Tree Crown, Above-Ground Biomass, Data Leakage, Spurious
Correlation, Proxy Detection, Reproducibility, Allometric Equation, Remote Sensing

---

## Introduction

Sub-metre aerial and satellite imagery has enabled individual tree crown (ITC) delineation
and biomass estimation at large spatial scales (Kaartinen et al. 2012, Mohan et al. 2017,
Fassnacht et al. 2016). A common experimental design uses a pantropical allometric equation
— building on the tree-allometry foundations of Chave et al. (2005), most often applied at
crown level via Jucker et al. (2017) — to derive per-tree AGB labels from crown-projected
area, then evaluates spectral or texture features for their AGB prediction skill. Studies
following this design routinely report R²>0.70 for Gabor texture features (White et al.
2016, Dalponte et al. 2008) and R²>0.85 for geometry-inclusive models (Popescu 2011, Yu et
al. 2011).

When an AGB label is derived from AGB = exp(a + b·ln(crown_area)), however, the label is,
by construction, close to a monotone function of crown area. Any imagery feature
correlated with crown size will therefore appear to predict AGB even without carrying
independent spectral information about tree biomass. We call this **allometric leakage**:
the AGB label's geometric content leaks back into apparent feature predictive power. It is
a specific instance of the general data-leakage phenomenon documented across scientific
machine learning (Kapoor and Narayanan 2023, Kaufman et al. 2012), related to but
mechanistically distinct from spatial leakage (Ploton et al. 2020, Roberts et al. 2017,
Meyer and Pebesma 2021), shortcut learning (Geirhos et al. 2020), and confounding (Pearl
2009): spatial leakage concerns whether a test set is independent of a training set;
allometric leakage concerns whether the *label itself* is independent of the geometry a
feature is being credited with predicting, a property of the split-independent
relationship between feature, label, and the geometric quantity both are correlated with
(Fig. 2). A closely related failure, annotation leakage, arises when a feature was itself used,
wholly or partly, to construct a label or pseudo-label, so that a model "predicting" that
label is partially recovering the labeling rule rather than an ecological relationship; we
report a demonstrated instance of this below, and find that it generalizes well beyond the
single feature we first traced it to.

Comparing a feature's predictive power on a raw target against its power on that target's
residual after removing a covariate is not, by itself, a new statistical operation: it is
a special case of semi-partial (part) correlation, and of the broader family of
variance-partitioning methods long used in ecology to separate the unique and shared
contributions of correlated predictors (Borcard et al. 1992), commonality analysis
(Seibold and McPhee 1979), and hierarchical partitioning (Chevan and Sutherland 1991).
RPPT's contribution is not the residualization operation itself but its application to a
specific, previously undiagnosed failure mode in ITC AGB studies — where the covariate
being partialled out (crown geometry) is not merely correlated with the label but is the
deterministic generator of the label — packaged as a multi-model, bootstrap- and
permutation-validated practitioner protocol with a demonstrated, and demonstrably
generalizable, annotation-leakage extension. We make this statistical lineage explicit
here rather than presenting residualization itself as a novel technique.

**A limitation central to this study's design, stated here rather than deferred:** every
AGB value we evaluate is itself generated by the same allometric equation whose
geometric dominance we are diagnosing — crown area explains 99.8% of label variance by
construction, not as an empirical finding, because no field-measured diameter at breast
height (DBH) or destructively sampled biomass exists anywhere in this dataset. This is the precondition that makes a
residualization approach necessary in the first place, but it also means the Residual
Predictive Power Test introduced below diagnoses **geometry-independence**, not
**biological validity** — a feature shown to carry genuine residual signal has been shown
to correlate with what linear regression on crown geometry leaves unexplained, which is a
strictly weaker claim than "correlates with field-measured biomass." We frame every result
in this paper accordingly: as evidence about whether a feature is an allometric proxy, not
as a validated biomass-prediction benchmark. Closing this gap with field-measured ground
truth is the single highest-value extension of this work and is not attempted here.

This paper contributes: (1) a quantitative demonstration, replicated across five regression
model families with bootstrap confidence intervals and permutation tests, that per-crown
Gabor texture features are predominantly allometric size proxies at this site; (2) an
analytical derivation of the boundary-edge-density mechanism producing this result; (3)
four diagnostic metrics — Proxy Dependence Score (PDS), Residual Biological Information
Score (RBIS), Leakage Sensitivity Index (LSI), and Geometry Reliance Index (GRI) — and a
practitioner protocol (RPPT) for detecting allometric leakage in ITC AGB studies generally,
built on a residualization principle that is not itself specific to crown geometry or
biomass (Discussion, "Generality of the diagnostic principle beyond crown-level AGB");
(4) a demonstrated case of annotation leakage, initially traced to a single vegetation-index
feature via a targeted subgroup-exclusion test, which we then show generalizes to the
entire vegetation-index ensemble once the same check is extended feature-by-feature and the
allometric residual is corrected for the species-conditioned component of label
construction — overturning what first appeared, under the original single-feature check
and an incompletely specified baseline, to be a model-family-dependent genuine biological
signal; (5) a demonstration that this reversal is a second-order methodological hazard in
its own right: a leakage-diagnostic check applied to only the literally-implicated feature,
or a residualization baseline that omits a disclosed covariate of label construction, can
both independently produce a false-positive "genuine signal" verdict for an entire feature
group; (6) spatially blocked cross-validation, nonlinear-baseline, species-aware-baseline,
and coefficient-provenance robustness checks, together with a quantified (not only
qualitative) treatment of spatial autocorrelation via Moran's I; and (7) a practical
mitigation — training on allometric residuals plus an explicit geometric baseline — that
recovers full predictive accuracy while remaining leakage-transparent by construction.

### Related work

RPPT sits at the intersection of four literatures that have not previously been connected
through a single, model-agnostic diagnostic. **General data-leakage taxonomies**
(Kaufman et al. 2012, Kapoor and Narayanan 2023) catalogue leakage as a class of failure
modes in ML-based science but stop short of a quantitative test a practitioner can run on a
specific, already-trained pipeline; RPPT operationalizes one member of that class —
leakage through a known label-generating function — as two numbers (R²_raw, R²_resid) and
a bounded index (LSI) computed from models the practitioner has already fit. **Spurious
correlation and shortcut learning** (Geirhos et al. 2020) describe the general phenomenon
of a model exploiting an unintended, dataset-specific shortcut rather than the intended
signal; RPPT differs in scope and mechanism, not in kind: it targets the specific case
where the shortcut is not merely correlated with the label but *provably and
deterministically generates* it (a documented closed-form or algorithmic label-construction
rule), which makes the shortcut identifiable and the correction exact (residualize against
the known generator) rather than requiring counterfactual data augmentation or
architectural intervention. **Spatial and non-independence validation critiques** in
ecological and geospatial ML (Roberts et al. 2017, Ploton et al. 2020, Meyer and Pebesma
2021) show that standard cross-validation overestimates performance when train/test
structure is not independent of label structure; this is a genuinely distinct leakage
channel from allometric leakage (Materials and methods, Fig. 2 taxonomy) — spatial leakage
concerns the train/test split, allometric leakage concerns the label-feature relationship
regardless of split — and the two are only occasionally disentangled in a single study,
which we do directly (Materials and methods, "Robustness checks"; spatially blocked
cross-validation alongside RPPT's residualization). **Causal covariate adjustment** (Pearl
2009) provides the general theoretical apparatus RPPT's residualization is a restricted,
practical instance of: RPPT does not require a specified causal graph or identification
strategy, only a fitted (not necessarily causal) baseline model of the known
label-generating function, trading causal generality for a lower-friction diagnostic a
practitioner can apply without committing to a full causal model. No prior tool we are
aware of packages a residualization test specifically keyed to a *documented*
label-generating function, with a validity-gated bounded index (LSI), companion
feature-level scores (PDS, RBIS) that separate size-mediation from residual information
content, and a model-family-reliance index (GRI) — nor demonstrates, as we do here, that
the diagnostic itself is vulnerable to a second-order failure (an incompletely specified
baseline or an under-scoped leakage check can each independently manufacture a false
"genuine signal" verdict; Results, "A demonstrated, and demonstrably general, case of
annotation leakage").

---

## Materials and Methods

### Study site and imagery

The GKVK campus (Gandhi Krishi Vigyana Kendra), University of Agricultural Sciences,
Bengaluru, India (13.08°N, 77.58°E), covers approximately 950 ha of mixed tropical
horticulture, including mango (*Mangifera indica*), coconut palm (*Cocos nucifera*), and
mixed tropical hardwoods. A contiguous 182 ha subarea with consistent image quality was
selected as the study area. RGB imagery at 0.30 m GSD was acquired from ESRI World Imagery
(Zoom-19 tiles, 2023). Radiometric preprocessing applied Dark-Object Subtraction (Chavez
1988) and Contrast-Limited Adaptive Histogram Equalization; because DOS-1 was designed for
calibrated at-sensor radiance from a documented sensor and this basemap's processing
history is undocumented, we treat this step as a heuristic contrast normalization rather
than a physically validated atmospheric correction. No near-infrared or SWIR bands are
available; the pipeline operates on RGB only.

### Crown detection and feature extraction

Tree-top candidates were identified by scale-space Gaussian blob detection (Lindeberg
1998). Marker-controlled watershed segmentation (Vincent & Soille 1991) with crown quality
filtering (minimum area 4 m², minimum circularity 0.25, cross-tile non-maximum
suppression) yielded 10,483
accepted crown polygons at a detected density of 57.5 trees ha⁻¹, within a
Bengaluru-specific reference range of 19.95–127.06 trees ha⁻¹ spanning a city-wide average
and a comparable, field-validated institutional campus (Ramachandra et al. 2017). This
range is wide enough to bound plausibility without pinning down an exact completeness
percentage; detection is known to be biased toward larger, isolated crowns by construction,
so results should not be read as a complete tree inventory, and the boundary-edge-density
mechanism derived below should not be assumed to generalize unchanged to smaller or
occluded crowns excluded by the detector.

Fifty-one features were extracted per crown: 12 Gabor texture features (Manjunath & Ma 1996;
3 kernel sizes × 4 orientations), 16 vegetation indices (including Excess Green, Woebbecke
et al. 1995), 8 RGB channel statistics, 8 colour-space statistics (HSV, Lab), and 7
shape/geometry metrics. Topographic features were tested and excluded after a standalone
check found R²=−0.069 (no predictive value).

### AGB labels

Per-crown AGB (kg) was estimated as log(AGB) = a + b·log(crown area), following the
log-log functional form of Jucker et al. (2017), using species-specific (a, b)
coefficients for palm, mango, and other crowns (Table 7). We disclose their exact
provenance here rather than implying they are Jucker's own fitted values: Jucker et al.
(2017) does not publish species-specific coefficients for palm, mango, or generically
managed horticultural trees (it is calibrated on natural and semi-natural tropical
forest), so these coefficients were instead back-solved algebraically from two
literature-anchored (crown area, AGB) reference points per species (Table 7), a
domain-transfer adaptation, not a citation of Jucker's own parameter table. One of the
two literature sources originally used to set these anchor points was subsequently found,
in this project's own internal provenance audit, to be a misattributed citation (an
urban-forestry study of Jaipur, Rajasthan, cited as if it concerned Bengaluru) and was
removed from the calibration record; we were not able to independently verify that the
remaining cited source supports the exact anchor values used. We therefore report every
AGB value in this dataset as a plausibility-checked, literature-informed construction
rather than a validated one — sharpening, rather than changing, the paper's central
limitation (Introduction) that these labels are allometric proxies, not field
measurements. Applying coconut palm (a monocot lacking secondary radial growth,
structurally unlike Jucker's calibration population) and managed mango horticulture to a
pantropical-forest-calibrated functional form at all is an additional, separate
domain-transfer assumption shared with much of the broader agroforestry and
urban-forestry literature that applies similar equations outside their calibration
domain. To test whether this paper's central diagnostic conclusions depend on this
species-specific coefficient construction, Results reports a sensitivity check using the
real, single, non-species-specific Jucker et al. (2017) crown-area equation (a=−1.803,
b=0.976) in place of the species-specific coefficients.

### The Residual Predictive Power Test

We fit an ordinary least-squares log-log allometric baseline, log(AGB+1) = α +
β·log(area+1) + γ·log(diameter+1), on the full dataset; the residuals ε define the
**allometric residuals** — the AGB variance not explained by linear crown geometry. For
each feature group, we train two models under identical 5-fold cross-validation (shuffled,
seed=42): one predicting log(AGB) (R²_raw) and one predicting ε (R²_resid), both
out-of-fold. The **Leakage Sensitivity Index** is then

LSI = 1 − max(R²_resid, 0) / max(R²_raw, ε)  (ε=0.001)

Figure 1 summarizes this workflow. LSI≈1 indicates near-complete collapse — apparent predictive power is almost entirely
allometric; LSI≈0 indicates the model performs comparably on raw and residual targets
(genuine signal); LSI<0 indicates the model predicts residuals *better* than raw AGB
(genuine signal partly masked by the label's own allometric tautology). LSI is defined and
interpretable only when R²_raw exceeds the floor ε: when R²_raw falls at or below ε, the
formula's denominator is a fixed constant unrelated to actual model performance, which
would otherwise force LSI toward 1.0 regardless of the true underlying process; in this
regime we report LSI as undefined rather than compute a misleading value.

Three companion feature- and model-level metrics complete the protocol. **Proxy Dependence
Score**, PDS(f) = r²(f, log(area)) / [r²(f, log(AGB)) + δ²] (δ=0.01, the same constant
defining the score's minimum-correlation validity floor, chosen to bound PDS rather than
let it swing on noise as the label correlation approaches zero), flags features whose
correlation with AGB is predominantly mediated through size (PDS>0.8). **Residual
Biological Information Score**, RBIS(f) = max(r²(f, ε), 0), measures whether a feature
carries predictive information beyond the geometric baseline; we use "biological" as
shorthand for "non-geometric" throughout, and demonstrate below (Results) a case where
RBIS>0 does not imply genuine biological content because the apparent signal was
attributable to annotation leakage instead. **Geometry Reliance Index**, GRI(M) = 1 −
R²_spectral-only(M)/R²_full(M), measures the marginal contribution of explicit geometry
features to a given model; low GRI indicates spectral features already efficiently proxy
geometry. All four metrics are implemented in `src/evaluation/leakage_metrics.py`
(open source, this repository).

To test whether conclusions depend on model family, we repeat the protocol using Ridge
(Hoerl & Kennard 1970; α=1.0), Elastic Net (Zou & Hastie 2005; α=0.01, l1_ratio=0.5), Random
Forest (Breiman 2001; 200 trees), XGBoost (Chen & Guestrin 2016; 200 trees, depth 6), and
LightGBM (Ke et al. 2017; 200 trees, depth 6), all as implemented in scikit-learn (Pedregosa
et al. 2011) or their respective reference libraries. For each (model, feature group,
target), we draw 1,000 paired bootstrap resamples (Efron & Tibshirani 1993) of out-of-fold
predictions for 95% confidence intervals, and for four feature groups central to this
paper's claims (Gabor, the full vegetation-index ensemble, the ensemble excluding one
flagged feature, and that feature alone) we run 999-permutation significance tests (Ojala &
Garriga 2010) under Ridge, applying a Benjamini-Hochberg false discovery rate correction
(Benjamini & Hochberg 1995) across the four tests. We report Cohen's f² = R²/(1−R²) for
headline R² values using conventional small/medium/large thresholds (Cohen 1988), noting
these are a psychology/social-science convention without a remote-sensing-specific
calibration.

### General formulation (beyond crown-level AGB)

The definitions above are stated in crown-AGB notation because that is what this paper
evaluates; RPPT itself does not reference crown geometry, biomass, or imagery, and we state
its general form here rather than only informally in the Discussion (Discussion,
"Generality of the diagnostic principle beyond crown-level AGB"). Let Y be a target label,
Z a set of covariates from which Y is constructed by a documented, known function g
(closed-form, algorithmic, or a fitted rule — e.g., an allometric equation, a simulation, a
descriptor calculation, or a pseudo-labeling heuristic), so that Y ≈ g(Z) holds by
construction rather than as an empirical claim. Fit any regression model ĝ to approximate
g from Z (ĝ need not equal g; an imperfect baseline only weakens, and never manufactures,
RPPT's leakage signal — Materials and methods, "Robustness checks", nonlinear-baseline
check) and define the residual r = Y − ĝ(Z). For a candidate feature or feature set X_f
not itself a deterministic function of Z:

R²_raw(X_f)   = out-of-fold CV R² of a model trained to predict Y from X_f
R²_resid(X_f) = out-of-fold CV R² of a model trained to predict r from X_f
LSI(X_f)      = 1 − max(R²_resid(X_f), 0) / max(R²_raw(X_f), δ)          (δ>0, a detection floor)
PDS(X_f)      = r²(X_f, Z) / [r²(X_f, Y) + δ²]
RBIS(X_f)     = max(r²(X_f, r), 0)
GRI(M)        = 1 − R²_spectral-only(M) / R²_full(M)

with the same validity gate, interpretation bands, and model-family caveat given above for
the crown-AGB instantiation. Instantiating (Y, Z, g) as (log-AGB, crown geometry, the
allometric equation) recovers every quantity reported in this paper; instantiating them as,
respectively, a simulation output, its input parameters, and the simulator (scientific
machine learning generally; Kapoor and Narayanan 2023), or a computed molecular descriptor,
its structural inputs, and the descriptor formula (cheminformatics), applies the identical
procedure unchanged. The only per-domain requirements are (a) that g, or an adequate
approximation ĝ, is available to the practitioner, and (b) that candidate features X_f are
not themselves deterministic functions of Z (violating this collapses R²_raw and R²_resid
onto the same quantity and produces an uninformative LSI near the validity floor, not a
silently wrong one — the same failure mode the validity gate above is designed to surface
rather than mask).

### Robustness checks

Four checks test whether RPPT conclusions are artifacts of specific methodological
choices rather than the underlying phenomenon. **Spatially blocked cross-validation**
assigns crowns to 16 spatial blocks (4×4 grid over UTM centroid coordinates) and replaces
random K-fold with group K-fold, testing whether spatial autocorrelation between nearby
crowns — a distinct leakage channel from the allometric one RPPT targets — inflates
random-CV LSI values; we additionally quantify this autocorrelation directly with Moran's
I (k=8 nearest-neighbour contiguity, 999-permutation significance test) on the allometric
residual itself and on each feature group's out-of-fold prediction residuals, rather than
relying only on the spatial-block/random-CV comparison to bound its effect. **Nonlinear
allometric baseline** refits the geometric baseline with a Random Forest instead of OLS,
testing whether conclusions depend on the linear-baseline assumption; a baseline model less
flexible than the diagnostic model being tested can leave recoverable nonlinear geometric
structure in its residual, which the diagnostic model then rediscovers and can misreport as
biological signal. **Subgroup exclusion** recomputes a feature's diagnostics after excluding
any subgroup where that feature had a documented role in label or pseudo-label construction,
testing whether an apparent residual signal survives removal of the population where an
annotation-leakage confound is possible; this check is necessary because RPPT's
residualization removes crown geometry from the target but not an unrelated annotation
rule's other inputs, so a feature could show RBIS>0 while still recovering an annotation
rule rather than an ecological relationship. At GKVK, the mango pseudo-label rule is
`area>35 m² AND json_exg_mean>0.08`; we therefore apply subgroup exclusion not only to
`json_exg_mean` but to every one of the 15 raw vegetation-index features, individually and
as the group these features form, since any feature correlated with `json_exg_mean` can
show the same collapse without itself appearing in the labeling rule. **Baseline
specification** tests whether the allometric residual itself is correctly specified:
because AGB labels use species-specific (a, b) coefficients (Materials and methods, "AGB
labels") but the OLS baseline used throughout only regresses on log(area) and
log(diameter), we refit the baseline three additional ways — adding species as an additive
covariate, fitting (a, b) separately within each species subgroup, and adding a
species×log(area) interaction term — and recompute each feature group's R²_resid and LSI
against each specification, to test whether "genuine" residual signal survives a baseline
that accounts for the species-conditioned component of label construction rather than only
its geometric component.

### External validation

We obtained two independent, real-data checks of whether GKVK's allometric tautology is a
general property of crown-size measurements and AGB labels, or specific to labels
constructed directly from the tested measurement. From the National Ecological Observatory
Network's Woody Vegetation Structure product (NEON, n.d.), redistributed as static package
data by Weinstein et al. (2021), we ran a structural test (crown diameter vs.
diameter²·height, no shared equation input) across 30 sites with complete records
(n=6,937, 150 species) and a Chave et al. (2014) pantropical AGB test at one tropical site
(Guánica Forest, Puerto Rico; n=71, joined to genus-level wood density from Chave et al.
2009). From the ReforesTree archive (Reiersen et al. 2022, Zenodo record 6813783, CC BY
4.0), whose tabular crown annotations and field-measured AGB are separable from its 7.5 GB
of orthomosaic imagery and downloadable independently via partial remote ZIP access, we
tested UAV-detected bounding-box area against field-measured AGB (the original authors' own
values, not re-derived) on the 2,621 of 4,663 trees with a genuine, non-imputed diameter
measurement.

To test the Gabor-texture mechanism itself, not only the allometric-tautology premise, we
downloaded three real ReforesTree orthomosaic tiles (30.4–30.5 MB each) at two independent
farms and computed Gabor features using the identical function used for GKVK
(`src.features.spectral_bank.SpectralBank.compute_gabor_bank`) on real, non-imputed,
field-measured crowns: Site 1 (Carlos Vera Guevara), 100 usable crowns from one tile;
Site 2 (Flora Pluas), 82 usable crowns from two tiles, an independent farm rather than
another tile of Site 1. Ground sampling distance (1.19 cm/px Site 1, 0.97 cm/px Site 2)
was computed from each site's own `.tfw` world file. Because both sites' real crowns
(median diameter 2.4 m and 3.1 m respectively) are far smaller than GKVK's (median 10 m),
we tested both GKVK's literal pixel kernel sizes (3, 8, 21 px) and, independently per
site, crown-relative-matched kernel sizes preserving GKVK's own kernel-to-median-diameter
ratio.

### Mitigation

To move beyond diagnosis, we tested whether training a spectral/texture model to predict
allometric residuals, then summing its prediction with the explicit allometric baseline,
recovers the predictive accuracy of a naive model trained directly on raw log(AGB) using
the same non-geometry features, while keeping the geometric contribution an auditable
regression term rather than an implicit proxy relationship (`scripts/run_residual_mitigation.py`).

### Code and data availability

All code, the derived 51-feature crown dataset, and generated reports and figures are
publicly available at github.com/1stsimplifycode/biomass-carbon-rppt under the MIT
License; a documented command sequence (`REPRODUCE.md`) regenerates every table and figure
from the released feature matrix, verified end-to-end in an independent virtual
environment. ESRI World Imagery is not redistributable under its terms of use; derived
crown polygons, the full feature matrix, and all labels are released, and the source
imagery must be independently re-acquired using the tile coordinates and acquisition
parameters provided, noting that a future re-acquisition of the same coordinates is not
guaranteed to return pixel-identical imagery. NEON and ReforesTree acquisition scripts
re-download their own public source data directly. All cross-validation splits use
`KFold(shuffle=True, random_state=42)` unless a sensitivity analysis explicitly varies the
seed; bootstrap and permutation procedures use `numpy.random.default_rng(seed=42)`; model
seeds are fixed at `random_state=42` throughout except where seed variation is itself the
object of study. Exact package versions are pinned in `requirements-lock.txt`. The four
diagnostic metrics themselves (`src/evaluation/leakage_metrics.py`) require only the minimal
`requirements-manuscript.txt` dependency set (NumPy, SciPy, scikit-learn) and never import
the torch-dependent segmentation/detection/species-classification code that makes up the
rest of this repository's broader, unrelated pipeline; they carry their own unit test suite
(`tests/test_leakage_metrics.py`, 20 tests, verified passing in a fresh virtual environment
built only from `requirements-manuscript.txt`) — a practitioner applying the principle in
Discussion ("Generality of the diagnostic principle beyond crown-level AGB") to another
domain can import this module without the forestry-specific imagery pipeline.

---

## Results

### Allometric baseline

Crown area alone explains R²=0.996 of log-AGB variance; adding crown diameter improves
this to R²=0.997 (Table 1, Fig. 6a). The resulting allometric residuals show a
species-systematic offset between mango, palm, and other crowns not captured by the
area/diameter-only baseline (Fig. 6b).

### Gabor texture is predominantly, but incompletely, an allometric proxy

Twelve per-crown Gabor texture features fall from R²_raw=0.220 (Ridge) to 0.855 (Random
Forest) on raw AGB, to R²_resid=0.037–0.054 on allometric residuals against the original
area+diameter baseline, yielding LSI=0.830 (Ridge, 95% CI [0.78, 0.87]) to 0.937 (RF, 95%
CI [0.92, 0.95]) across all five model families tested (Table 2, Table 3). LSI is stable
across five cross-validation seeds (LSI range 0.828–0.835, Ridge) and four hyperparameter
settings per model family. A 999-permutation test shows the residual R² is nonetheless
distinguishable from chance (observed R²_resid=0.037 vs. null mean=−0.002, p=0.001 at the
999-permutation resolution floor, surviving Benjamini-Hochberg correction). Per-crown mean
Gabor response correlates negatively with crown radius (r(Gabor_21px, log-area) = −0.498,
p<0.001; largest kernel 21 px = 6.3 m against a 5 m median crown radius). Out-of-fold
predictions show the Gabor group collapsing to a near-flat residual prediction, unlike the
vegetation-index ensemble (Fig. 3).

This conclusion is not baseline-invariant, however. The area+diameter-only baseline omits
species, even though AGB labels are constructed with species-specific coefficients
(Materials and methods, "AGB labels"); refitting the residual against three baselines that
account for species (additive species dummies, a baseline fit separately per species, and a
species×log(area) interaction) reduces Gabor's LSI substantially under every model family
(Table 8): under Ridge, LSI falls from 0.830 (area+diameter) to 0.583 (additive species) to
0.263 (per-species-fit, the specification that most directly matches how labels were
constructed) to 0.226 (interaction); under Random Forest, XGBoost, and LightGBM, LSI falls
from 0.94–0.99 to 0.63–0.67 under the per-species-fit baseline. Elastic Net is the
exception, remaining at LSI≈1.00 under every baseline. Gabor therefore remains
proxy-dominant under every specification and every model tested, but the margin ranges from
near-total (LSI>0.9, area+diameter baseline) to merely majority (LSI≈0.23–0.66, per-species
baselines) depending on how completely the residual accounts for the disclosed,
species-conditioned component of label construction — a substantially wider range than the
original area+diameter-only baseline alone would suggest. A second sensitivity check,
replacing the species-specific AGB labels entirely with the real, single, non-species-split
Jucker et al. (2017) crown-area equation (Table 11), weakens the conclusion further: under
this label, Gabor's Ridge LSI becomes negative (−0.162 full sample, −0.285 non-mango
subgroup — R²_resid exceeds R²_raw), while Random Forest still shows a positive but reduced
LSI (0.423 full sample, 0.433 non-mango). We discuss the likely mechanism, and why we do
not believe it overturns the underlying boundary-edge-density account, in the Discussion.

Per-feature Proxy Dependence Score and Residual Biological Information Score
place Gabor features at high proxy-dependence and near-zero residual information (Fig. 7).

### The Geometry Reliance Index depends on model family

Under linear models, explicit geometry features contribute roughly 43–47% of the full
model's fit beyond spectral features alone (GRI=0.42–0.47); under tree ensembles this falls
to 9–11% (GRI=0.09–0.11, Table 3). Spectral features alone already recover R²≈0.89–0.91
under tree ensembles, nearly matching the full model. Feature importance and SHAP values
for the full Random Forest model show two explicit geometry features (`geom_area`,
`geom_diam`) jointly account for over 99.8% of impurity-based importance and over 98% of
mean absolute SHAP, with every spectral feature contributing one to two orders of magnitude
less.

### The vegetation-index ensemble's apparent "genuine signal" does not survive an extended annotation-leakage check

Under the original single-feature check and the area+diameter-only baseline, the
vegetation-index ensemble's LSI is negative under Ridge (−0.39) and Elastic Net (−0.93) —
residual R² exceeds raw R² — while XGBoost (+0.24) and LightGBM (+0.23) show the opposite
sign, and Random Forest (+0.18) sits in between (Table 2). We extended the
subgroup-exclusion check from `json_exg_mean` alone to every one of the 15 raw
vegetation-index features individually, and to the ensemble as a whole (Materials and
methods, "Robustness checks"), because the mango-labeling rule (`area>35 m² AND
json_exg_mean>0.08`) can contaminate any feature correlated with `json_exg_mean`, not only
that feature itself. `vi_ExG_mean`, a member of the "genuine-signal" ensemble, correlates
with `json_exg_mean` at r=0.95 despite being computed by an independent code path, and
individually shows the same signature: full-sample RBIS=0.277, collapsing to RBIS=0.0036 on
the non-mango subgroup. Extending this check to all 16 vegetation-index-family features
(Table 9) shows every one collapses similarly: maximum RBIS after adding species to the
baseline is 0.0185 (`vi_BI_mean`); maximum RBIS on the non-mango subgroup is 0.0096
(`vi_ExGR_mean`) — both far below the 0.27–0.28 RBIS several of these features show on the
full sample against the original baseline.

At the group level the reversal is total and consistent across every model family (Table
10, Fig. 9). The 15-feature ensemble's LSI, negative-to-mixed on the full sample (Ridge −0.393 [95%
CI −0.53, −0.26]; Elastic Net −0.926 [−1.14, −0.75]; Random Forest +0.181 [0.13, 0.22];
XGBoost +0.237 [0.19, 0.28]; LightGBM +0.230 [0.19, 0.27]), becomes 0.95–1.00 ("pure proxy")
on the non-mango subgroup under every model family without exception (Ridge 0.951 [0.92,
0.99]; Elastic Net, Random Forest, XGBoost, and LightGBM all indistinguishable from 1.00). A
999-permutation test confirms the full-sample ensemble's R²_resid is not attributable to
chance (observed 0.290 vs. null mean −0.002, p=0.001) — but on the non-mango subgroup, the
same test's observed R²_resid is only 0.0098 (also p=0.001 against its own, much tighter,
null distribution): a real but numerically negligible residual signal, not the substantial
"genuine signal" the full-sample number appeared to represent. Independently of subgroup
exclusion, refitting the allometric baseline to include species at all — as an additive
covariate, fit separately per species, or with a species×log(area) interaction — collapses
the full-sample ensemble's LSI to 0.96–1.00 under every model family without excluding any
crowns (Table 8), confirming the same conclusion by a second, independent route. A third,
independent route — replacing the AGB label itself with the real, non-species-specific
Jucker et al. (2017) equation — gives the same answer again (Table 11): LSI=0.973 (Ridge)
and 1.000 (Random Forest) on the full sample, with no need to exclude any subgroup at all,
because the species-conditioned mechanism that produced the original "genuine" reading is
absent from this label by construction.

### A demonstrated, and demonstrably general, case of annotation leakage

`json_exg_mean`, an Excess Green vegetation-index statistic, initially appeared to carry
strong signal independent of crown geometry (RBIS=0.27, full sample), an outlier position
among vegetation-index features before subgroup exclusion (Fig. 7). This statistic was
also used, in part, to construct the pseudo-label rule assigning the mango species class.
Excluding the 1,905 mango-labeled crowns and recomputing diagnostics on the remaining 8,578
crowns collapses this signal to RBIS≈0.001 and R²_raw, R²_resid both near zero. Unlike our
initial reading (Materials and methods), this is not an isolated case: the preceding
subsection shows the same collapse for every other vegetation-index feature and for the
ensemble as a whole, so the "broader ensemble carries genuine signal once this feature is
excluded" conclusion we originally drew from this single-feature check does not hold
(Tables 8–11).

### Robustness checks

Spatially blocked cross-validation (16 blocks) gives LSI values close to their random-CV
counterparts for all three feature groups tested: Gabor 0.88 (spatial) vs. 0.83 (random);
vegetation-index ensemble −0.47 vs. −0.43; the flagged feature −5.18 vs. −5.00. A nonlinear
(Random Forest) allometric baseline leaves the Gabor conclusion essentially unchanged
(LSI=0.83 OLS vs. 0.82 RF baseline) and the vegetation-index ensemble's direction unchanged
(LSI=−0.43 OLS vs. −0.31 RF baseline), though roughly a third smaller under the more
flexible baseline. The geometry-only feature group, which by construction carries zero
biological information, shows R²_resid=0.08 under Ridge but 0.33 under Random Forest. The
flagged feature's own Random Forest R²_resid (0.20) falls below this 0.33 value.

### External validation across independent datasets

Table 4 reports the allometric-tautology premise tested against two independent real
datasets. Real field-measured NEON crown diameters explain R²=0.334 of an independently
constructed AGB label (diameter²·height) across 30 sites, and R²=0.265 of a Chave et al.
(2014) AGB label at one tropical site (Guánica Forest). Real UAV-detected ReforesTree
bounding-box areas explain R²=0.0024 of independently field-measured AGB (Table 4, Fig. 5).
Direct measurement on one ReforesTree tile found bounding-box overlap between neighbouring
crowns to be rare (0.91% of all possible crown-pairs).

### The Gabor mechanism does not generalize to sites with weak allometric tautology

At two independent ReforesTree farms, Gabor texture features showed no detectable
predictive relationship with AGB in either direction — both R²_raw and R²_resid were
negative at both sites under both kernel configurations tested (Table 5, Fig. 8), placing
every cell below LSI's validity floor. Bootstrap confidence intervals distinguish two
sub-patterns within this result: Site 1's crown-relative kernels and Site 2's same-pixel
kernels have 95% CIs entirely below zero (reliably worse than a mean predictor), while
Site 1's same-pixel kernels and Site 2's crown-relative kernels have CIs that cross zero
(uninformative rather than reliably negative) — in neither sub-pattern is there an interval
consistent with the strong positive R² found at GKVK. At both sites the underlying
allometric tautology is itself weak or absent (same-measurement R²=0.0098 at Site 1,
R²=0.0000 at Site 2), against median crown diameters (2.4–3.1 m) far smaller than GKVK's
(10 m, Fig. 8b).

### A practical mitigation

Table 6 reports the mitigation test. For Ridge, the naive direct-prediction model achieves
R²=0.572 (RMSE 321.5 kg); the mitigation (baseline plus residual model) achieves R²=0.998
(RMSE 23.4 kg). For Random Forest, the naive model achieves R²=0.893 (RMSE 193.0 kg); the
mitigation achieves R²=0.999 (RMSE 6.4 kg). The residual model's own component reaches
R²=0.313 (Ridge) and R²=0.641 (Random Forest) on the non-geometry features, closely
matching the corresponding "spectral-only" R²_resid values reported in Table 2.

---

## Discussion

The allometric baseline (R²=0.996–0.997, Table 1) confirms that, under this study's
construction, the AGB label is for practical purposes a near-deterministic monotone
function of crown-projected area — the precondition that motivates residualization as a
diagnostic strategy and the basis for every result that follows.

### Gabor texture is predominantly, but incompletely, an allometric proxy

The collapse from a substantial raw R² (0.22–0.86) to a small residual R² (0.04–0.05)
against the original area+diameter baseline, consistent across five model families, five
cross-validation seeds, and multiple hyperparameter settings, places Gabor texture in this
paper's "mostly-to-pure proxy" band. The permutation result (Results) shows this is not a
literal zero: Gabor carries a real, statistically significant residual signal alongside its
dominant size-proxy component. We attribute the dominant component to a boundary-edge-
density mechanism. For a crown of equivalent radius r, the fraction of pixels within one
filter-kernel width of the boundary scales as perimeter/area ∝ 2/r. Because Gabor responses
are larger at edge transitions than crown interiors, per-crown mean Gabor response should
decrease monotonically with radius, provided the kernel is smaller than the median crown
radius (a condition satisfied here). The observed negative correlation between Gabor
response and crown radius (r=−0.498, p<0.001; Results) is consistent with this prediction
and provides an analytical account of the collapse, rather than a purely empirical one, and
this correlation does not depend on which AGB label is used, because it is a relationship
between an image feature and crown geometry alone.

The *magnitude* of Gabor's proxy-dominance, however, is sensitive to how completely the
residual is specified — more sensitive than we originally reported. Under baselines that
account for species (Table 8), the "residual" left for Gabor to explain grows
substantially, and its LSI falls from near-total (0.83–0.99, area+diameter baseline) to
majority-but-incomplete (0.23–0.66 under Ridge, Random Forest, XGBoost, and LightGBM with a
per-species-fitted baseline). We read this as evidence that the original area+diameter
baseline, while adequate to establish that Gabor is predominantly geometric, understated
the size of Gabor's non-geometric residual component by leaving species-conditioned
allometric structure unmodeled in the residual — the same general concern (Materials and
methods, "Robustness checks"; Discussion, "Robustness checks support the main conclusions")
that motivated our nonlinear-baseline check in the original protocol, now shown to matter
for a second, disclosed reason (species) as well as an undisclosed nonlinear one. The
real-Jucker-equation check (Table 11) goes further still: under Ridge, Gabor's LSI turns
negative (residual R² exceeds raw R²) once the label no longer has any species-specific
construction at all. We do not read this as evidence that the boundary-edge-density
mechanism is wrong — the radius correlation underlying it is label-independent — but as
evidence that *this dataset's specific LSI point estimate for Gabor* is more a function of
label and baseline choices than the original single-baseline analysis conveyed. A plausible
mechanism is that a baseline fit closer to the true label-generating process (real-Jucker
R²=0.9997, area+diameter-only R²=0.997) leaves a residual with a larger *relative* share of
leftover nonlinear geometric structure even if its *absolute* magnitude is small, which
would inflate R²_resid for any feature, like Gabor, still correlated with geometry
nonlinearly — the same phenomenon our geometry-only negative control already demonstrates
for the nonlinear-baseline check (Discussion, below), now appearing again under a different
baseline change. We report this honestly as an incompletely resolved sensitivity rather than
adjudicate it further, and recommend future work test whether Gabor's residual signal is
better described as a stable small quantity or as an artifact of residual-variance shrinkage
under increasingly complete baselines.

### The Geometry Reliance Index reflects how tree ensembles use geometry, not less reliance on it

The fall in Geometry Reliance Index from linear models (GRI=0.42–0.47) to tree ensembles
(GRI=0.09–0.11) does not mean tree ensembles rely less on geometric information overall.
Because spectral features alone already recover R²≈0.89–0.91 under tree ensembles — nearly
matching the full model — tree ensembles evidently reconstruct crown geometry nonlinearly
from spectral features alone far more efficiently than linear models can, without needing
explicit geometry columns. This is consistent with, not contrary to, the Gabor-proxy
finding above: it is a different route to the same underlying reliance on geometry. The
feature-importance and SHAP results corroborate this directly — when explicit geometry
features are available, tree ensembles still prefer them as the most efficient predictors,
even though they can reconstruct similar information from spectral features alone when
geometry is withheld.

### An apparent model-family-dependent "genuine signal" was itself an annotation-leakage and baseline-specification artifact

Our original analysis reported the vegetation-index ensemble's LSI sign as genuinely
model-family-dependent — negative under linear models, positive under tree ensembles — and
presented this as a methodological caution about single-model-family leakage diagnostics.
Extending the subgroup-exclusion check to the full ensemble, and testing species-aware
baselines and the real Jucker (2017) label (previous subsection; Tables 8–11), shows this
was not a stable model-dependent property of genuine biological content: under every one of
three independent corrections (excluding mango crowns, adding species to the baseline, or
removing species from the label entirely), the ensemble's LSI converges to 0.95–1.00 under
*every* model family, including the tree ensembles whose positive full-sample LSI we
originally read as partial evidence of genuine signal. The model-dependence we reported was
real — the full-sample numbers in Table 2 are reproducible and not in error — but its
correct interpretation is that tree ensembles were more efficient than linear models at
exploiting the *same* annotation-leakage-contaminated signal, not that they detected
additional genuine biology linear models missed. This is a second-order methodological
hazard beyond the one we originally described: a leakage check applied only to the one
feature literally named in a labeling rule, or a residualization baseline that omits a
disclosed covariate of label construction, can each independently produce a false-positive
"genuine signal" verdict for an entire feature group, and can do so consistently across
model families, which we originally took as corroborating evidence rather than a
shared blind spot. We were unable to identify any subset of the 16 vegetation-index-family
features that retains non-trivial residual signal after either correction (Table 9); we
therefore do not report a demonstrated case of genuine, non-geometric vegetation-index
signal at this site, and our fourth and fifth contributions (Introduction) are framed
around this reversal rather than around the original, unretracted single-feature and
model-dependence readings.

### A demonstrated, and demonstrably general, case of annotation leakage

The collapse of `json_exg_mean`'s apparent signal from RBIS=0.27 to RBIS≈0.001 upon
excluding the mango subgroup indicates that this signal is not partly confounded by the
mango-labeling rule; it is entirely explained by it. Outside the affected subgroup, this
feature is statistically indistinguishable from an allometric size proxy. We regard this as
a demonstrated, not merely disclosed-and-untested, instance of annotation leakage, and as a
concrete argument for including subgroup robustness checks whenever a feature has any
documented role in label or pseudo-label construction, rather than relying on a single
global diagnostic across the full sample — a lesson this paper itself first under-applied
and only later extended to the full feature group (previous subsection). Because every
other vegetation-index feature shows the same collapse, `json_exg_mean` should now be read
as the clearest, but not the only, instance of this failure mode at this site, rather than
as an isolated exception to an otherwise-genuine ensemble signal.

### Robustness checks support the main conclusions

The similarity between spatially blocked and random-CV LSI values for all three feature
groups tested indicates these conclusions are not artifacts of spatial autocorrelation
between nearby crowns, a distinct leakage channel from the allometric one under study. The
nonlinear allometric baseline leaves the Gabor conclusion essentially unchanged and the
vegetation-index ensemble's direction unchanged, though magnitudes are roughly a third
smaller under the more flexible baseline — direct evidence that a residualization baseline
less flexible than the diagnostic model can overstate "genuine" signal for features
correlated with unmodeled nonlinear geometric structure. The geometry-only feature group,
which by construction carries zero biological information, illustrates this concern
directly: its R²_resid rises from 0.08 under Ridge to 0.33 under Random Forest, a result
that cannot be biological and must instead reflect Random Forest recovering nonlinear
relationships between geometry descriptors not used in the OLS baseline (e.g., circularity,
elongation). This value serves as an informal noise floor for nonlinear-model residual
leakage: the flagged feature's own Random Forest R²_resid (0.20) falls below this floor, a
second, independent line of evidence — alongside the mango-subgroup exclusion result —
against treating its apparent signal as confirmed genuine content. This nonlinear-baseline
sensitivity and the species-baseline sensitivity reported above (Gabor texture is
predominantly, but incompletely, an allometric proxy) are two instances of the same
underlying concern — an incompletely specified residualization baseline can misattribute
unmodeled structure to "genuine" signal — arising from two independent sources (unmodeled
nonlinearity in crown geometry; an unmodeled, disclosed covariate of label construction).

### External validation across independent datasets

Both real field-measured NEON crown diameters and real UAV-detected ReforesTree
bounding-box areas explain far less of their respective AGB labels than crown area explains
GKVK's label — not because field or UAV measurements are inherently noisier in the
abstract, but because neither label is constructed directly from the tested measurement,
unlike GKVK's. This gradient supports rather than undermines the paper's theoretical
framing: allometric tautology is not a fixed magnitude but a property of whether the
evaluated geometric measurement is the one used to construct the label. We attribute the
sharper collapse at ReforesTree relative to NEON to measurement quality and canopy
structure — NEON's diameters are individually calipered on comparatively open plots, while
ReforesTree's bounding boxes come from automated detection in dense, small-crowned
agroforestry canopy (median crown diameter ~2.4–3.1 m vs. GKVK's ~10 m) — rather than to
frequent bounding-box overlap, which direct measurement found to be rare.

### The Gabor mechanism does not generalize to sites with weak allometric tautology

No detectable Gabor signal in either direction, at two independent ReforesTree farms, is a
distinct, fourth outcome from the three originally anticipated (pure proxy, intermediate,
or genuine signal). Two independent farms returning the same qualitative answer is
meaningfully stronger evidence than one. We interpret this as evidence against a universal,
architecture-independent Gabor-proxy mechanism and for the hypothesis that Gabor's apparent
skill at GKVK is conditional on the strength of the label's own geometric construction:
where the label is only weakly geometric to begin with, there is no strong geometric signal
for texture to proxy, and Gabor shows no signal at all rather than revealing independent
biological information. We state this as a hypothesis generated by two consistent,
low-powered tests (n=100, n=82), not as a finding established with the confidence of the
GKVK result itself — total imagery-based cross-site n (182) remains an order of magnitude
below GKVK's 10,483, and four of ReforesTree's six sites remain untested at the imagery
level, a direction for future replication now technically demonstrated as feasible via
single-tile downloads rather than requiring the full 7.5 GB archive.

### A practical mitigation

The mitigation does more than preserve accuracy: for both model families tested, it
*exceeds* the naive direct-prediction approach's accuracy by a wide margin (RMSE reduced
13–30-fold), because the explicit baseline supplies geometric signal the naive
spectral-only model has no access to at all, while the residual model's own component
remains fully auditable as the non-geometric contribution — its close match to the
"spectral-only" R²_resid values in Table 2 is an internal consistency check. A practitioner
need not choose between accuracy and leakage-transparency: we recommend this decomposition
— explicit baseline plus a residual-trained model, summed — as a practical corrective
alongside the diagnostic.

### Generality of the diagnostic principle beyond crown-level AGB

The residualization principle underlying RPPT — test a feature's predictive power against a
target from which a documented, deterministic or near-deterministic label-generating
covariate has been removed, rather than against the raw target alone — is not specific to
crown geometry, Gabor texture, or above-ground biomass. It applies wherever a training label
is constructed, in whole or in part, by a known closed-form or algorithmic function of a
subset of measurable covariates: other allometric equations in ecology (height-diameter,
basal-area-to-volume), simulation- or physics-derived labels in scientific machine learning
generally (Kapoor and Narayanan 2023), descriptor-computed properties in cheminformatics, or
any pseudo-labeling rule that also appears, directly or as a correlate, among the candidate
predictive features — the annotation-leakage failure mode demonstrated here for
`json_exg_mean` and the vegetation-index ensemble is one instance of that broader pattern,
not a phenomenon specific to vegetation indices. We state this as a claim about the
diagnostic's scope of applicability, not as an additional empirical finding: every
quantitative result in this paper is demonstrated only for crown-level AGB estimation from
RGB imagery, at one primary site with two smaller independent checks, and RPPT was not
tested here on a non-forestry dataset or a non-tabular model architecture. A practitioner
outside remote sensing who suspects a target shares this structure needs only (a) the
label-generating function or rule, (b) a baseline model fit to reproduce it, and (c) the
four metrics defined in Materials and methods — all released as open-source code (Materials
and methods, "Code and data availability") with no dependency on the forestry-specific
feature-extraction pipeline used to produce this paper's own results.

We state this generalization formally, not only descriptively, in Materials and methods
("General formulation (beyond crown-level AGB)"), precisely so that a practitioner outside
remote sensing can instantiate (Y, Z, g) for their own domain without re-deriving the
protocol from this paper's crown-AGB-specific notation.

### Limitations

Large-sample validation of the full protocol remains single-site (GKVK); external evidence
from NEON and ReforesTree validates the narrower allometric-tautology premise at
population scale and the Gabor-texture mechanism itself at reduced scale (182 crowns
across two sites), not a fully powered second-site replication of the complete protocol.
As stated in the Introduction, no field-measured AGB exists anywhere in this dataset, and
every reported result diagnoses geometry-independence rather than biological validity. The
Jucker equation is applied outside its calibration domain for coconut palm and managed
horticulture without independent validation. Detected crown density falls within a
plausible reference range but that range itself spans a factor of ~6× between a city
average and a comparable campus, so detection completeness is bounded, not pinned down.
Proxy Dependence Score is a linear measure; nonlinear crown-area mediation is only
indirectly probed via the multi-model benchmark and nonlinear-baseline check. Permutation
significance tests use Ridge only, for computational tractability at this sample size. We
find no demonstrated case of genuine, non-geometric vegetation-index signal at this site
once the annotation-leakage channel is properly controlled for; this is a null result
specific to this site's 16 vegetation-index-family features and should not be read as a
general claim that vegetation indices cannot carry genuine biological signal elsewhere.
Gabor's own LSI point estimate, while proxy-dominant under every baseline and label
specification tested, is itself sensitive to that specification (LSI=0.23–0.99; Results,
Discussion), and we were not able to fully adjudicate why the real-Jucker-label sensitivity
check reverses its sign under Ridge specifically; this is reported as an open question, not
resolved here.
Reported confidence intervals and p-values treat crowns as independent observations under
row-level resampling; crowns are spatially clustered, and we now quantify this directly
rather than only noting it qualitatively: Moran's I (k=8 nearest-neighbour contiguity,
999-permutation test) is 0.233 for the allometric residual itself (p=0.001 against a null
mean of −0.0003, null SD 0.0046) and 0.147 for the Gabor group's out-of-fold prediction
residual (p=0.001 against a null mean of 0.0002), both indicating non-trivial spatial
clustering, while the vegetation-index ensemble's residual is far less clustered on the
full sample (I=0.068, p=0.001 against a null mean of −0.0002) and statistically
indistinguishable from spatial noise on the non-mango subgroup (I=0.003, permutation
p=0.299) — a fourth, independent line of evidence that no genuine, spatially structured
biological signal survives subgroup exclusion. Reported intervals should therefore be read
as a lower bound on true uncertainty for the allometric baseline and Gabor results
specifically, more so than for the vegetation-index results. The allometric baseline residual
is also not normally distributed (Anderson-Darling A²=622.74 against a 5% critical value of
0.752; Shapiro-Wilk statistic=0.871, reported alongside though its p-value is flagged by scipy
as potentially inaccurate above n=5,000; skewness=0.36, excess kurtosis=0.02): the residual has
only 3,735 unique values among 10,483 crowns, consistent with a discretized, species-clustered
structure rather than continuous i.i.d. noise, and is a fifth line of evidence — alongside the
spatial-clustering results above — that OLS confidence intervals on this baseline should be
read as approximate. Cohen's f²
thresholds follow a psychology/social-science convention without remote-sensing-specific
calibration. The nonlinear-baseline robustness check was run for three of seven feature
groups; results for the remaining groups are interpreted qualitatively via the
geometry-only negative control rather than directly re-verified. The species-specific
allometric coefficients used to construct every AGB label in this dataset are not Jucker
et al. (2017)'s own fitted values but a domain-transfer adaptation whose supporting
literature anchors are only partly verifiable (Materials and methods, "AGB labels";
Table 7); Results reports a sensitivity check using the real Jucker (2017) equation
instead.

---

## Conclusions

Per-crown Gabor texture features at 0.9–6.3 m spatial scales are predominantly crown-size
proxies in individual tree crown AGB models built on species-specific allometric labels,
stable in direction across five model families, five cross-validation seeds, and multiple
hyperparameter settings, with a statistically significant residual signal distinguishing
this from a literal zero. A boundary-edge-density mechanism, itself independent of AGB
label choice, provides an analytical account of this collapse; the exact magnitude of the
collapse (LSI=0.23–0.99), however, depends on how completely the residualization baseline
accounts for species-conditioned label construction, and we report this sensitivity
explicitly rather than a single headline number. A single vegetation-index feature
initially thought to carry the clearest genuine biological signal in this study was shown,
through a targeted subgroup-exclusion test, to owe its entire apparent signal to a
demonstrated case of annotation leakage in a species-labeling rule. Extending this same
check to the full 15-feature vegetation-index ensemble — which we originally reported as
carrying substantial genuine, model-family-dependent signal — shows that conclusion does
not survive either subgroup exclusion or a species-aware baseline, under any of five model
families: what we first read as evidence of genuine biology was tree ensembles exploiting
the same annotation-leakage channel more efficiently than linear models, not additional
signal linear models missed. We do not report a demonstrated case of genuine,
non-geometric vegetation-index signal at this site. Independent checks on real NEON and
ReforesTree data show the allometric tautology observed at GKVK is not a universal
magnitude but specific to labels constructed directly from the tested geometric
measurement, and a real Gabor-texture replication at two independent ReforesTree sites
found no detectable signal in either direction. Finally, training on allometric residuals
plus an explicit geometric baseline recovers full predictive accuracy while remaining
fully auditable, offering a practical corrective alongside the diagnostic metrics and
protocol this paper introduces. Every result should be read as evidence about
geometry-independence rather than biological validity, given that no field-measured
ground truth exists in this dataset; closing that gap remains the highest-value direction
for future work.

---

## List of abbreviations

AGB, above-ground biomass; CI, confidence interval; DBH, diameter at breast height; DOS,
dark-object subtraction; FDR, false discovery rate; GKVK, Gandhi Krishi Vigyana Kendra;
GRI, Geometry Reliance Index; GSD, ground sampling distance; ITC, individual tree crown;
LSI, Leakage Sensitivity Index; NEON, National Ecological Observatory Network; OLS,
ordinary least squares; PDS, Proxy Dependence Score; RBIS, Residual Biological Information
Score; RF, Random Forest; RMSE, root-mean-square error; RPPT, Residual Predictive Power
Test; SHAP, SHapley Additive exPlanations; SWIR, short-wave infrared; UAV, uncrewed aerial
vehicle.

---

## Acknowledgements

No external funding was received for this work. All code, data, and exact computational
environment are publicly available at github.com/1stsimplifycode/biomass-carbon-rppt under
the MIT License (see Materials and Methods, Code and data availability).

---

## References

Benjamini Y, Hochberg Y (1995). Controlling the false discovery rate: a practical and
powerful approach to multiple testing. Journal of the Royal Statistical Society Series B
57: 289-300. https://doi.org/10.1111/j.2517-6161.1995.tb02031.x

Borcard D, Legendre P, Drapeau P (1992). Partialling out the spatial component of
ecological variation. Ecology 73: 1045-1055. https://doi.org/10.2307/1940179

Breiman L (2001). Random forests. Machine Learning 45: 5-32.
https://doi.org/10.1023/A:1010933404324

Chave J, Andalo C, Brown S, Cairns MA, Chambers JQ, Eamus D, Fölster H, Fromard F, Higuchi
N, Kira T, Lescure JP, Nelson BW, Ogawa H, Puig H, Riéra B, Yamakura T (2005). Tree
allometry and improved estimation of carbon stocks and balance in tropical forests.
Oecologia 145: 87-99. https://doi.org/10.1007/s00442-005-0100-x

Chave J, Coomes D, Jansen S, Lewis SL, Swenson NG, Zanne AE (2009). Towards a worldwide
wood economics spectrum. Ecology Letters 12: 351-366. https://doi.org/10.1111/j.1461-0248.2009.01285.x

Chave J, Réjou-Méchain M, Búrquez A, Chidumayo E, Colgan MS, Delitti WBC, Duque A, Eid T,
Fearnside PM, Goodman RC, Henry M, Martínez-Yrízar A, Mugasha WA, Muller-Landau HC,
Mencuccini M, Nelson BW, Ngomanda A, Nogueira EM, Ortiz-Malavassi E, Pélissier R, Ploton P,
Ryan CM, Saldarriaga JG, Vieilledent G (2014). Improved allometric models to estimate the
aboveground biomass of tropical trees. Global Change Biology 20: 3177-3190.
https://doi.org/10.1111/gcb.12629

Chavez PS (1988). An improved dark-object subtraction technique for atmospheric scattering
correction of multispectral data. Remote Sensing of Environment 24: 459-479.
https://doi.org/10.1016/0034-4257(88)90019-3

Chen T, Guestrin C (2016). XGBoost: a scalable tree boosting system. Proceedings of the
22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining, San
Francisco, CA, USA, pp. 785-794. https://doi.org/10.1145/2939672.2939785

Chevan A, Sutherland M (1991). Hierarchical partitioning. The American Statistician 45:
90-96. https://doi.org/10.1080/00031305.1991.10475776

Cohen J (1988). Statistical power analysis for the behavioral sciences (2nd edn). Lawrence
Erlbaum Associates, Hillsdale, NJ, USA, pp. 567.

Dalponte M, Bruzzone L, Gianelle D (2008). Fusion of hyperspectral and LiDAR remote sensing
data for classification of complex forest areas. IEEE Transactions on Geoscience and Remote
Sensing 46: 1416-1427. https://doi.org/10.1109/TGRS.2008.916480

Efron B, Tibshirani RJ (1993). An introduction to the bootstrap. Chapman & Hall, New York,
NY, USA, pp. 436.

Fassnacht FE, Latifi H, Stereńczak K, Modzelewska A, Lefsky M, Waser LT, Straub C, Ghosh A
(2016). Review of studies on tree species classification from remotely sensed data. Remote
Sensing of Environment 186: 64-87. https://doi.org/10.1016/j.rse.2016.08.013

Geirhos R, Jacobsen JH, Michaelis C, Zemel R, Brendel W, Bethge M, Wichmann FA (2020).
Shortcut learning in deep neural networks. Nature Machine Intelligence 2: 665-673.
https://doi.org/10.1038/s42256-020-00257-z

Hoerl AE, Kennard RW (1970). Ridge regression: biased estimation for nonorthogonal
problems. Technometrics 12: 55-67.

Jucker T, Caspersen J, Chave J, Antin C, Barbier N, Bongers F, Dalponte M, van Ewijk KY,
Forrester DI, Haeni M, Higgins SI, Holdaway RJ, Iida Y, Lorimer C, Marshall PL, Momo S,
Moncrieff GR, Ploton P, Poorter L, Rahman KA, Schlund M, Sonké B, Sterck FJ, Trugman AT,
Usoltsev VA, Vanderwel MC, Waldner P, Wedeux BMM, Wirth C, Wöll H, Woods M, Xiang W,
Zimmermann NE, Coomes DA (2017). Allometric equations for integrating remote sensing
imagery into forest monitoring programmes. Global Change Biology 23: 177-190.
https://doi.org/10.1111/gcb.13388

Kaartinen H, Hyyppä J, Yu X, Vastaranta M, Hyyppä H, Kukko A, Holopainen M, Heipke C,
Hirschmugl M, Morsdorf F, Næsset E, Pitkänen J, Popescu S, Solberg S, Wolf BM, Wu JC
(2012). An international comparison of individual tree detection and extraction using
airborne laser scanning. Remote Sensing 4: 950-974. https://doi.org/10.3390/rs4040950

Kapoor S, Narayanan A (2023). Leakage and the reproducibility crisis in machine-learning-based
science. Patterns 4: 100804. https://doi.org/10.1016/j.patter.2023.100804

Kaufman S, Rosset S, Perlich C, Stitelman O (2012). Leakage in data mining: formulation,
detection, and avoidance. ACM Transactions on Knowledge Discovery from Data 6: 1-21.
https://doi.org/10.1145/2382577.2382579

Ke G, Meng Q, Finley T, Wang T, Chen W, Ma W, Ye Q, Liu TY (2017). LightGBM: a highly
efficient gradient boosting decision tree. Advances in Neural Information Processing
Systems 30: 3146-3154.

Lindeberg T (1998). Feature detection with automatic scale selection. International Journal
of Computer Vision 30: 79-116. https://doi.org/10.1023/A:1008045108935

Manjunath BS, Ma WY (1996). Texture features for browsing and retrieval of image data.
IEEE Transactions on Pattern Analysis and Machine Intelligence 18: 837-842.
https://doi.org/10.1109/34.531803

Meyer H, Pebesma E (2021). Predicting into unknown space? Estimating the area of
applicability of spatial prediction models. Methods in Ecology and Evolution 12: 1620-1633.
https://doi.org/10.1111/2041-210X.13650

Mohan M, Silva CA, Klauberg C, Jat P, Catts G, Cardil A, Hudak AT, Dia M (2017). Individual
tree detection from unmanned aerial vehicle (UAV) derived canopy height model in an open
canopy mixed conifer forest. Forests 8: 340. https://doi.org/10.3390/f8090340

National Ecological Observatory Network [NEON] (n.d.). Woody plant vegetation structure
(DP1.10098.001). NSF NEON, Boulder, CO, USA. [online] URL: https://data.neonscience.org/data-products/DP1.10098.001

Ojala M, Garriga GC (2010). Permutation tests for studying classifier performance. Journal
of Machine Learning Research 11: 1833-1863. https://www.jmlr.org/papers/v11/ojala10a.html

Pearl J (2009). Causality: models, reasoning and inference (2nd edn). Cambridge University
Press, Cambridge, UK, pp. 484.

Pedregosa F, Varoquaux G, Gramfort A, Michel V, Thirion B, Grisel O, Blondel M,
Prettenhofer P, Weiss R, Dubourg V, Vanderplas J, Passos A, Cournapeau D, Brucher M, Perrot
M, Duchesnay E (2011). Scikit-learn: machine learning in Python. Journal of Machine
Learning Research 12: 2825-2830. https://arxiv.org/abs/1201.0490

Ploton P, Mortier F, Réjou-Méchain M, Barbier N, Picard N, Rossi V, Dormann C, Cornu G,
Viennois G, Bayol N, Lyapustin A, Gourlet-Fleury S, Pélissier R (2020). Spatial validation
reveals poor predictive performance of large-scale ecological mapping models. Nature
Communications 11: 4540. https://doi.org/10.1038/s41467-020-18321-y

Popescu SC (2011). Satellite lidar vs. small footprint airborne lidar: comparing accuracy
of tree height estimation. Photogrammetric Engineering and Remote Sensing 77: 549-560.

Ramachandra TV, Aithal BH, Kulkarni G, Vinay S (2017). Green spaces in Bengaluru:
quantification through geospatial techniques. Indian Forester 143: 307-320.

Reiersen G, Dao D, Lütjens B, Klemmer K, Amara K, Steinegger A, Zhang C, Zhu XX (2022).
ReforesTree: a dataset for estimating tropical forest carbon stock with deep learning and
aerial imagery. Proceedings of the AAAI Conference on Artificial Intelligence 36:
12119-12125. https://doi.org/10.1609/aaai.v36i11.21471

Roberts DR, Bahn V, Ciuti S, Boyce MS, Elith J, Guillera-Arroita G, Hauenstein S,
Lahoz-Monfort JJ, Schröder B, Thuiller W, Warton DI, Wintle BA, Hartig F, Dormann CF
(2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or
phylogenetic structure. Ecography 40: 913-929. https://doi.org/10.1111/ecog.02881

Seibold DR, McPhee RD (1979). Commonality analysis: a method for decomposing explained
variance in multiple regression analyses. Human Communication Research 5: 355-365.
https://doi.org/10.1111/j.1468-2958.1979.tb00649.x

Vincent L, Soille P (1991). Watersheds in digital spaces: an efficient algorithm based on
immersion simulations. IEEE Transactions on Pattern Analysis and Machine Intelligence 13:
583-598. https://doi.org/10.1109/34.87344

Weinstein BG, Graves SJ, Marconi S, Singh A, Zare A, Stewart D, Bohlman SA, White EP
(2021). A benchmark dataset for individual tree crown delineation in co-registered
airborne RGB, LiDAR and hyperspectral imagery from the National Ecological Observation
Network. PLOS Computational Biology 17: e1009180. https://doi.org/10.1371/journal.pcbi.1009180

White JC, Coops NC, Wulder MA, Vastaranta M, Hilker T, Tompalski P (2016). Remote sensing
technologies for enhancing forest inventories: a review. Canadian Journal of Remote Sensing
42: 619-641. https://doi.org/10.1080/07038992.2016.1207484

Woebbecke DM, Meyer GE, Von Bargen K, Mortensen DA (1995). Color indices for weed
identification under various soil, residue, and lighting conditions. Transactions of the
ASAE 38: 259-269.

Yu X, Hyyppä J, Vastaranta M, Holopainen M, Viitala R (2011). Predicting individual tree
attributes from airborne laser point clouds based on the random forests technique. ISPRS
Journal of Photogrammetry and Remote Sensing 66: 28-37.
https://doi.org/10.1016/j.isprsjprs.2010.08.003

Zou H, Hastie T (2005). Regularization and variable selection via the elastic net. Journal
of the Royal Statistical Society Series B 67: 301-320.
https://doi.org/10.1111/j.1467-9868.2005.00503.x

---

## Tables and captions

**Table 1** — Allometric baseline.

| Model | Target | Cross-validated R² | RMSE |
|---|---|---|---|
| Crown area (OLS) | log(AGB) | 0.996 | 0.025 log-units |
| Crown area + diameter (OLS) | log(AGB) | 0.997 | 0.019 log-units |
| Naive mean predictor | AGB (kg) | 0.000 | 402.2 kg |

**Table 2** — RPPT results across representative linear and nonlinear models, with 95%
bootstrap confidence intervals (5-fold cross-validation, n=10,483). Cells marked
"undefined" indicate R²_raw at or below the ε=0.001 floor (Methods), where LSI's
denominator becomes a fixed constant unrelated to model performance. The two
vegetation-index rows are full-sample values only; Results ("The vegetation-index
ensemble's apparent 'genuine signal' does not survive an extended annotation-leakage
check") and Tables 8–10 show these full-sample LSI values do not survive subgroup
exclusion, species-aware baselines, or a non-species-specific label definition, and should
not be read as evidence of genuine biological signal.

| Feature group | *n* features | R²_raw (Ridge) | R²_resid (Ridge) | LSI (Ridge) [95% CI] | R²_raw (RF) | R²_resid (RF) | LSI (RF) [95% CI] |
|---|---|---|---|---|---|---|---|
| Gabor texture | 12 | 0.220 | 0.037 | 0.830 [0.78, 0.87] | 0.855 | 0.054 | 0.937 [0.92, 0.95] |
| Vegetation-index ensemble | 16 | 0.208 | 0.298 | −0.431 [−0.57, −0.30] | 0.535 | 0.547 | −0.023 [−0.07, 0.03] |
| Vegetation index, flagged feature excluded | 15 | 0.208 | 0.290 | −0.393 [−0.53, −0.27] | 0.535 | 0.438 | +0.181 [0.13, 0.22] |
| Flagged feature alone (`json_exg_mean`) | 1 | 0.045 | 0.272 | −4.99 [−6.17, −4.13] | −0.372 | 0.322 | undefined |
| Geometry (negative control) | 8 | 0.983 | 0.083 | 0.916 | 0.998 | 0.349 | 0.651 |
| Spectral only (no geometry) | 43 | 0.572 | 0.313 | 0.453 | 0.893 | 0.641 | 0.283 |
| Full model | 51 | 0.988 | 0.331 | 0.665 | 1.000 | 0.971 | 0.029 |

**Table 3** — Geometry Reliance Index by model, with 95% bootstrap confidence intervals.

| Model | R²_full | R²_spectral-only | GRI [95% CI] |
|---|---|---|---|
| Ridge | 0.988 | 0.572 | 0.421 [0.41, 0.44] |
| Elastic Net | 0.980 | 0.524 | 0.465 [0.45, 0.48] |
| Random Forest | 1.000 | 0.893 | 0.107 [0.10, 0.11] |
| XGBoost | 1.000 | 0.908 | 0.092 [0.09, 0.10] |
| LightGBM | 1.000 | 0.910 | 0.090 [0.09, 0.09] |

**Table 4** — Allometric tautology across three independent real datasets.

| Dataset | *n* | Crown-size measure | Label construction | R² (measure vs. label) |
|---|---|---|---|---|
| GKVK (this study) | 10,483 | Imagery-segmented crown area | Jucker (2017) equation on the same crown area | 0.996 (area) / 0.997 (area+diameter) |
| NEON, 30 sites | 6,937 | Field-measured crown diameter | Diameter²·height, independent | 0.334 |
| NEON, Guánica (tropical) | 71 | Field-measured crown diameter | Chave et al. (2014) equation, independent inputs | 0.265 |
| ReforesTree, all sites | 2,621 | UAV-detected bounding-box area | Field-measured AGB, independent | 0.0024 |

**Table 5** — External Gabor-proxy replication at two independent ReforesTree sites, with
95% bootstrap confidence intervals (1,000 resamples).

| Quantity | GKVK (Ridge) | Site 1, same-px kernels | Site 1, crown-relative kernels | Site 2, same-px kernels | Site 2, crown-relative kernels |
|---|---|---|---|---|---|
| *n* | 10,483 | 100 | 100 | 82 | 82 |
| Allometric baseline R² | 0.997 | 0.0098 | 0.0098 | 0.0000 | 0.0000 |
| Gabor R²_raw [95% CI] | 0.220 | −0.110 [−0.33, 0.07] | −0.329 [−0.56, −0.17] | −0.334 [−0.73, −0.15] | −0.067 [−0.54, 0.15] |
| Gabor R²_resid [95% CI] | 0.037 | −0.139 [−0.37, 0.03] | −0.339 [−0.60, −0.18] | −0.335 [−0.73, −0.15] | −0.066 [−0.54, 0.15] |
| LSI | 0.830 | undefined | undefined | undefined | undefined |

**Table 6** — Residual-plus-baseline mitigation versus naive direct prediction (43
non-geometry features, 5-fold cross-validation, n=10,483).

| Model | Approach | R² (log AGB) | RMSE (kg) |
|---|---|---|---|
| Ridge | Naive: predict raw log(AGB) directly | 0.572 | 321.5 |
| Ridge | Mitigation: baseline + residual model | 0.998 | 23.4 |
| Random Forest | Naive: predict raw log(AGB) directly | 0.893 | 193.0 |
| Random Forest | Mitigation: baseline + residual model | 0.999 | 6.4 |

**Table 7** — Species-specific allometric coefficients used for every AGB label in this
study (log(AGB) = a + b·log(crown area)), and their disclosed provenance. These are not
Jucker et al. (2017)'s own fitted values (Materials and methods, "AGB labels").

| Species | a | b | Anchor points used to back-solve (a, b) | Literature basis |
|---|---|---|---|---|
| Palm | 2.79 | 0.74 | 15 m² → 120 kg; 30 m² → 200 kg | Internally attributed to a source recorded as "Pandey and Chaudhry, 2008, Indian Forester" — not independently verified; not a formal citation (see text) |
| Mango | 2.83 | 0.81 | 50 m² → 400 kg; 100 m² → 700 kg | Internally attributed to a source recorded as "Pandey and Chaudhry, 2008, Indian Forester" — not independently verified; not a formal citation (see text) |
| Other | 2.78 | 0.80 | 30 m² → 250 kg; 80 m² → 550 kg | Internally attributed to a source recorded as "Pandey and Chaudhry, 2008, Indian Forester" — not independently verified; not a formal citation (see text) |
| (for comparison) real Jucker et al. (2017), single equation, no species split | −1.803 | 0.976 | Jucker et al. (2017)'s own fitted pantropical crown-area equation | Directly from the cited source |

**Table 8** — Baseline-specification sensitivity for Gabor and the 15-feature
vegetation-index ensemble: R²_resid and LSI against four allometric-residual baselines
(Materials and methods, "Robustness checks"), full sample, n=10,483. R²_raw (not shown) is
unchanged across baselines within a model/feature-group pair because it does not depend on
the residual definition.

| Feature group | Model | Baseline | R²_resid | LSI |
|---|---|---|---|---|
| Gabor | Ridge | area+diameter | 0.037 | 0.830 |
| Gabor | Ridge | + species (additive) | 0.092 | 0.583 |
| Gabor | Ridge | per-species-fit | 0.162 | 0.263 |
| Gabor | Ridge | + species×log(area) | 0.170 | 0.226 |
| Gabor | Elastic Net | area+diameter | 0.013 | 0.942 |
| Gabor | Elastic Net | + species (additive) | −0.000 | 1.000 |
| Gabor | Elastic Net | per-species-fit | −0.000 | 1.000 |
| Gabor | Elastic Net | + species×log(area) | −0.000 | 1.000 |
| Gabor | Random Forest | area+diameter | 0.054 | 0.937 |
| Gabor | Random Forest | + species (additive) | 0.155 | 0.819 |
| Gabor | Random Forest | per-species-fit | 0.315 | 0.632 |
| Gabor | Random Forest | + species×log(area) | 0.306 | 0.642 |
| Gabor | XGBoost | area+diameter | 0.009 | 0.989 |
| Gabor | XGBoost | + species (additive) | 0.119 | 0.861 |
| Gabor | XGBoost | per-species-fit | 0.296 | 0.653 |
| Gabor | XGBoost | + species×log(area) | 0.286 | 0.666 |
| Gabor | LightGBM | area+diameter | 0.011 | 0.988 |
| Gabor | LightGBM | + species (additive) | 0.126 | 0.853 |
| Gabor | LightGBM | per-species-fit | 0.301 | 0.649 |
| Gabor | LightGBM | + species×log(area) | 0.293 | 0.658 |
| Vegetation-index ensemble (15) | Ridge | area+diameter | 0.290 | −0.393 |
| Vegetation-index ensemble (15) | Ridge | + species (additive) | 0.003 | 0.984 |
| Vegetation-index ensemble (15) | Ridge | per-species-fit | 0.008 | 0.962 |
| Vegetation-index ensemble (15) | Ridge | + species×log(area) | 0.005 | 0.974 |
| Vegetation-index ensemble (15) | Elastic Net | area+diameter | 0.264 | −0.926 |
| Vegetation-index ensemble (15) | Elastic Net | + species (additive) | −0.000 | 1.000 |
| Vegetation-index ensemble (15) | Elastic Net | per-species-fit | −0.000 | 1.000 |
| Vegetation-index ensemble (15) | Elastic Net | + species×log(area) | −0.000 | 1.000 |
| Vegetation-index ensemble (15) | Random Forest | area+diameter | 0.438 | 0.181 |
| Vegetation-index ensemble (15) | Random Forest | + species (additive) | −0.062 | 1.000 |
| Vegetation-index ensemble (15) | Random Forest | per-species-fit | −0.035 | 1.000 |
| Vegetation-index ensemble (15) | Random Forest | + species×log(area) | −0.047 | 1.000 |
| Vegetation-index ensemble (15) | XGBoost | area+diameter | 0.427 | 0.237 |
| Vegetation-index ensemble (15) | XGBoost | + species (additive) | −0.108 | 1.000 |
| Vegetation-index ensemble (15) | XGBoost | per-species-fit | −0.105 | 1.000 |
| Vegetation-index ensemble (15) | XGBoost | + species×log(area) | −0.110 | 1.000 |
| Vegetation-index ensemble (15) | LightGBM | area+diameter | 0.438 | 0.230 |
| Vegetation-index ensemble (15) | LightGBM | + species (additive) | −0.090 | 1.000 |
| Vegetation-index ensemble (15) | LightGBM | per-species-fit | −0.077 | 1.000 |
| Vegetation-index ensemble (15) | LightGBM | + species×log(area) | −0.095 | 1.000 |

**Table 9** — Per-feature Residual Biological Information Score (RBIS) for all 16
vegetation-index-family features under three conditions: the original area+diameter
baseline (full sample), the area+diameter+species baseline (full sample), and the original
area+diameter baseline recomputed on the non-mango subgroup (n=8,578). All values computed
directly from feature-residual correlations (Materials and methods); no cross-validated
model is involved at the per-feature level.

| Feature | RBIS (area+diameter) | RBIS (+species) | RBIS (non-mango subgroup) |
|---|---|---|---|
| `vi_BI_mean` | 0.019 | 0.002 | 0.008 |
| `vi_CIVE_mean` | 0.274 | 0.000 | 0.005 |
| `vi_ExGR_mean` | 0.176 | 0.001 | 0.010 |
| `vi_ExG_mean` | 0.277 | 0.000 | 0.004 |
| `vi_GLI_mean` | 0.130 | 0.000 | 0.005 |
| `vi_MGRVI_mean` | 0.095 | 0.000 | 0.005 |
| `vi_NGRDI_mean` | 0.092 | 0.000 | 0.004 |
| `vi_NRDI_mean` | 0.004 | 0.000 | 0.001 |
| `vi_RGBVI_mean` | 0.131 | 0.000 | 0.005 |
| `vi_SAVI_p_mean` | 0.145 | 0.000 | 0.006 |
| `vi_SI_mean` | 0.098 | 0.000 | 0.004 |
| `vi_TGI_mean` | 0.254 | 0.000 | 0.002 |
| `vi_VARI_mean` | 0.000 | 0.000 | 0.000 |
| `vi_VDVI_mean` | 0.130 | 0.000 | 0.005 |
| `vi_VEG_mean` | 0.029 | 0.000 | 0.001 |
| `json_exg_mean` | 0.272 | 0.000 | 0.001 |

**Table 10** — The 15-feature vegetation-index ensemble, full sample versus non-mango
subgroup (n=8,578), across five model families, with 95% bootstrap confidence intervals
(1,000 resamples) and a 999-permutation test of R²_resid.

| Model | Sample | R²_raw [95% CI] | R²_resid [95% CI] | LSI [95% CI] |
|---|---|---|---|---|
| Ridge | Full | 0.208 [0.19, 0.22] | 0.290 [0.27, 0.31] | −0.393 [−0.53, −0.26] |
| Ridge | Non-mango | 0.201 [0.18, 0.22] | 0.010 [0.00, 0.02] | 0.951 [0.92, 0.99] |
| Elastic Net | Full | 0.137 [0.12, 0.15] | 0.264 [0.25, 0.28] | −0.926 [−1.14, −0.75] |
| Elastic Net | Non-mango | 0.109 [0.10, 0.12] | −0.000 [0.00, 0.00] | 1.000 [1.00, 1.00] |
| Random Forest | Full | 0.535 [0.52, 0.55] | 0.438 [0.42, 0.46] | 0.181 [0.13, 0.22] |
| Random Forest | Non-mango | 0.564 [0.55, 0.58] | −0.040 [−0.06, −0.02] | 1.000 [1.00, 1.00] |
| XGBoost | Full | 0.559 [0.54, 0.57] | 0.427 [0.40, 0.45] | 0.237 [0.19, 0.28] |
| XGBoost | Non-mango | 0.593 [0.58, 0.61] | −0.078 [−0.10, −0.05] | 1.000 [1.00, 1.00] |
| LightGBM | Full | 0.569 [0.55, 0.58] | 0.438 [0.42, 0.46] | 0.230 [0.19, 0.27] |
| LightGBM | Non-mango | 0.597 [0.58, 0.61] | −0.055 [−0.08, −0.03] | 1.000 [1.00, 1.00] |

Permutation test (999 permutations, Ridge, R²_resid): full sample observed=0.290, null
mean=−0.002, p=0.001; non-mango subgroup observed=0.010, null mean=−0.002, p=0.001. Both
are statistically distinguishable from chance; only the full-sample value is large enough
to represent a materially "genuine" signal.

**Table 11** — Coefficient-provenance and label-definition sensitivity check: Gabor and
the 15-feature vegetation-index ensemble under the original species-specific AGB label
versus the real, single, non-species-specific Jucker et al. (2017) crown-area equation
(a=−1.803, b=0.976; Table 7), full sample and non-mango subgroup, Ridge and Random Forest.

| Label | Feature group | Model | Sample | R²_raw | R²_resid | LSI |
|---|---|---|---|---|---|---|
| Original (species-specific) | Gabor | Ridge | Full | 0.220 | 0.037 | 0.830 |
| Original (species-specific) | Gabor | Ridge | Non-mango | 0.213 | 0.003 | 0.987 |
| Original (species-specific) | Gabor | Random Forest | Full | 0.855 | 0.055 | 0.936 |
| Original (species-specific) | Gabor | Random Forest | Non-mango | 0.876 | 0.036 | 0.959 |
| Original (species-specific) | Vegetation-index ensemble (15) | Ridge | Full | 0.208 | 0.290 | −0.393 |
| Original (species-specific) | Vegetation-index ensemble (15) | Ridge | Non-mango | 0.201 | 0.010 | 0.951 |
| Original (species-specific) | Vegetation-index ensemble (15) | Random Forest | Full | 0.535 | 0.438 | 0.181 |
| Original (species-specific) | Vegetation-index ensemble (15) | Random Forest | Non-mango | 0.564 | −0.040 | 1.000 |
| Real Jucker (2017), no species split | Gabor | Ridge | Full | 0.218 | 0.253 | −0.162 |
| Real Jucker (2017), no species split | Gabor | Ridge | Non-mango | 0.209 | 0.268 | −0.285 |
| Real Jucker (2017), no species split | Gabor | Random Forest | Full | 0.861 | 0.497 | 0.423 |
| Real Jucker (2017), no species split | Gabor | Random Forest | Non-mango | 0.878 | 0.498 | 0.433 |
| Real Jucker (2017), no species split | Vegetation-index ensemble (15) | Ridge | Full | 0.196 | 0.005 | 0.973 |
| Real Jucker (2017), no species split | Vegetation-index ensemble (15) | Ridge | Non-mango | 0.198 | 0.013 | 0.936 |
| Real Jucker (2017), no species split | Vegetation-index ensemble (15) | Random Forest | Full | 0.530 | −0.009 | 1.000 |
| Real Jucker (2017), no species split | Vegetation-index ensemble (15) | Random Forest | Non-mango | 0.561 | −0.011 | 1.000 |

---

## Figure legends

**Figure 1** — RPPT workflow schematic: crown geometry → allometric equation → AGB label →
residualization → parallel raw/residual model evaluation → Leakage Sensitivity Index.

**Figure 2** — Taxonomy of leakage channels in remote-sensing-based ecological modelling
(spatial, target, allometric, annotation, shortcut learning) and RPPT's position within it.

**Figure 3** — Out-of-fold Ridge predictions for the Gabor and vegetation-index-ensemble
groups: true vs. predicted log(AGB) (top) and true vs. predicted allometric residual
(bottom), visually showing the Gabor group's collapse to a near-flat residual prediction
against the vegetation-index ensemble's retained residual structure.

**Figure 4** — Leakage Sensitivity Index by feature group and model with 95% bootstrap
confidence intervals, full sample, showing the vegetation-index ensemble's apparent sign
flip for XGBoost and LightGBM but not Random Forest or the linear models, and the Gabor
group's stability across all five models. Figure 9 shows this full-sample pattern does not
survive on the non-mango subgroup.

**Figure 5** — Cross-site comparison of allometric tautology across GKVK, NEON structural
and Chave-equation tests, and the ReforesTree bounding-box test (Table 4).

**Figure 6** — (a) Crown area vs. AGB with the OLS log-log fit; (b) the resulting
allometric residual distribution, showing a species-systematic offset (mango, palm, other)
not captured by the area/diameter-only baseline.

**Figure 7** — Per-feature Proxy Dependence Score vs. Residual Biological Information Score
across all feature groups, full sample, showing Gabor features clustered at high
proxy-dependence/near-zero residual information, and all 16 vegetation-index-family
features, including but not limited to the originally flagged feature, at an elevated,
outlier residual-information position before subgroup exclusion or a species-aware
baseline (Table 9).

**Figure 8** — Gabor-proxy generalization test at two independent ReforesTree sites: (a)
R²_raw and R²_resid at GKVK vs. all four ReforesTree site × kernel-configuration
combinations, all negative; (b) crown-size differences between GKVK and both ReforesTree
sites motivating independently recalibrated, crown-relative kernel sizes per site.

**Figure 9** — The vegetation-index ensemble's LSI by model family under three independent
corrections for the mango-labeling annotation-leakage channel: (a) full sample (as Fig. 4);
(b) non-mango subgroup, same area+diameter baseline; (c) full sample, species-aware
(per-species-fitted) baseline instead of area+diameter only; (d) full sample, AGB relabeled
with the real, non-species-specific Jucker et al. (2017) equation. All three corrections
((b), (c), (d)) converge on LSI≈0.95–1.00 for every model family, in contrast to the
mixed-sign pattern in (a).

---

## Appendix 1 — RPPT practitioner checklist

(1) Compute r(AGB label, crown area); if |r|>0.90, proceed with RPPT, otherwise standard
R²/RMSE reporting is sufficient. (2) Fit the allometric baseline and record its residuals;
if candidate features include geometry descriptors beyond the baseline, also fit a
nonlinear baseline and compare (Step 6). (3) For each feature, compute PDS and RBIS. (4)
Train raw- and residual-target models under identical cross-validation across at least one
linear and one nonlinear model family; do not report LSI from a single model family for
feature groups with mixed-sign RBIS. (5) Report: LSI>0.80 stable across models as
substantial allometric leakage; LSI<0 stable across models as genuine signal beyond
geometry; otherwise report R²_raw, R²_resid, and LSI per model without collapsing to a
single verdict. (6) Before reporting any feature's RBIS>0 as genuine signal, recompute it
after excluding any subgroup where that feature, *or any feature correlated with it* (check
pairwise correlation, not only documented labeling-rule membership), had a documented role
in label or pseudo-label construction; compare its nonlinear-model residual against a
geometry-only negative control; and confirm the result under spatially blocked
cross-validation. Apply this check to every feature in a group before concluding the group
carries genuine signal — a check applied only to the one feature literally named in a
labeling rule can miss the same contamination in correlated features and misattribute an
entire group's apparent signal to biology, as this study's own revised vegetation-index
finding illustrates (Discussion). (6b)
Separately, verify the allometric baseline itself is not missing a disclosed covariate of
label construction (e.g., species-specific coefficients): refit it with that covariate
included and confirm RBIS/LSI conclusions are stable; a baseline that omits such a
covariate can inflate apparent residual signal for any feature correlated with it, the same
failure mode as Step 6 but arising from the baseline rather than the labeling rule. (7) For
any feature group flagged in Step 5, do not discard it — retrain it to predict allometric
residuals and sum its prediction with the explicit baseline (Table 6).

Code: `src/evaluation/leakage_metrics.py`. Scripts: `run_leakage_diagnostics.py`,
`run_extended_diagnostics.py`, `run_robustness_checks.py`, `run_residual_mitigation.py`,
`run_annotation_leakage_full_sweep.py`, `run_baseline_specification_check.py`,
`run_real_jucker_sensitivity.py`, `run_morans_i_check.py`, `run_normality_check.py` (all in
this repository's `scripts/` directory).
