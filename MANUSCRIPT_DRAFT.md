# A diagnostic framework for allometric leakage in image-derived individual tree biomass models: the Residual Predictive Power Test

Anindya Gupta

Gandhi Krishi Vigyana Kendra (GKVK), University of Agricultural Sciences, Bengaluru, India

---

## Abstract

Individual tree crown (ITC) biomass studies from sub-metre aerial imagery frequently
report R²>0.80 for spectral or textural features, but such values can reflect recovery of
allometric geometry rather than genuine spectral prediction of above-ground biomass (AGB).
We term this "allometric leakage": when an AGB label is generated from a closed-form
allometric equation applied to a geometric measurement, any image feature correlated with
that geometry inherits predictive power over the label independent of biological content.
Because our own AGB labels are themselves allometric, not field-measured, results below
are evidence about geometry-independence, not validated biomass-prediction accuracy. We
study 10,483 tree crowns detected at 0.30 m resolution from RGB imagery of the GKVK
campus, Bengaluru, India, with AGB labels from the Jucker et al. (2017) crown-area
equation (R²=0.997). We introduce the Residual Predictive Power Test (RPPT): a feature's
predictive power on the raw AGB label is compared against its power on the allometric
residual, yielding a Leakage Sensitivity Index (LSI) with three companion metrics. Across
five model families with bootstrap confidence intervals and permutation tests, Gabor
texture features collapse from R²=0.22–0.86 (raw) to 0.04–0.05 (residual), LSI=0.83–0.94,
confirming they are predominantly allometric size proxies, derived analytically from a
boundary-edge-density mechanism. A subgroup-exclusion test shows one vegetation-index
feature's apparent biological signal is entirely attributable to annotation leakage in a
species-labeling rule, collapsing once the affected subgroup is excluded — a demonstrated,
not hypothesized, case. The broader vegetation-index ensemble, by contrast, carries
substantial genuine signal whose sign is model-family-dependent. Independent checks on
NEON (n=6,937/71) and ReforesTree (n=2,621) field data show the tautology observed at
GKVK is specific to labels constructed directly from the tested measurement, and a Gabor
replication at two independent ReforesTree sites (n=100, n=82) found no detectable signal
in either direction, consistent with Gabor's apparent skill depending on label geometric
strength. Finally, training on allometric residuals and summing with an explicit
geometric baseline recovers full accuracy (R²=0.998–0.999) while keeping the geometric
contribution auditable. All code, data, and package versions are publicly released.

**Keywords:** Individual Tree Crown, Above-Ground Biomass, Allometric Equation, Data
Leakage, Gabor Texture, Proxy Detection, Remote Sensing Methodology

---

## Introduction

Sub-metre aerial and satellite imagery has enabled individual tree crown (ITC) delineation
and biomass estimation at large spatial scales (Kaartinen et al. 2012, Mohan et al. 2017,
Fassnacht et al. 2016). A common experimental design uses a pantropical
allometric equation, most often Jucker et al. (2017), to derive per-tree AGB labels from
crown-projected area, then evaluates spectral or texture features for their AGB prediction
skill. Studies following this design routinely report R²>0.70 for Gabor texture features
(White et al. 2016, Dalponte et al. 2008) and R²>0.85 for geometry-inclusive models
(Popescu 2011, Yu et al. 2011).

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
relationship between feature, label, and the geometric quantity both are correlated with.
A closely related failure, annotation leakage, arises when a feature was itself used,
wholly or partly, to construct a label or pseudo-label, so that a model "predicting" that
label is partially recovering the labeling rule rather than an ecological relationship; we
report a demonstrated instance of this below.

**A limitation central to this study's design, stated here rather than deferred:** every
AGB value we evaluate is itself generated by the same allometric equation whose
geometric dominance we are diagnosing — crown area explains 99.8% of label variance by
construction, not as an empirical finding, because no field-measured DBH or destructively
sampled biomass exists anywhere in this dataset. This is the precondition that makes a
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
practitioner protocol (RPPT) for detecting allometric leakage in ITC AGB studies generally;
(4) a demonstrated case of annotation leakage found through a targeted subgroup-exclusion
test, together with spatially blocked cross-validation and nonlinear-baseline robustness
checks; (5) evidence that leakage-diagnostic conclusions for mixed-signal feature groups
can depend on model family, a methodological caution for studies reporting leakage
diagnostics from a single model class; and (6) a practical mitigation — training on
allometric residuals plus an explicit geometric baseline — that recovers full predictive
accuracy while remaining leakage-transparent by construction.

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
1998). Marker-controlled watershed segmentation with crown quality filtering (minimum area
4 m², minimum circularity 0.25, cross-tile non-maximum suppression) yielded 10,483
accepted crown polygons at a detected density of 57.5 trees ha⁻¹, within a
Bengaluru-specific reference range of 19.95–127.06 trees ha⁻¹ spanning a city-wide average
and a comparable, field-validated institutional campus (Ramachandra et al. 2017). This
range is wide enough to bound plausibility without pinning down an exact completeness
percentage; detection is known to be biased toward larger, isolated crowns by construction,
so results should not be read as a complete tree inventory, and the boundary-edge-density
mechanism derived below should not be assumed to generalize unchanged to smaller or
occluded crowns excluded by the detector.

Fifty-one features were extracted per crown: 12 Gabor texture features (3 kernel sizes ×
4 orientations), 16 vegetation indices, 8 RGB channel statistics, 8 colour-space
statistics (HSV, Lab), and 7 shape/geometry metrics. Topographic features were tested and
excluded after a standalone check found R²=−0.069 (no predictive value).

### AGB labels

Per-crown AGB (kg) was estimated using the Jucker et al. (2017) pantropical allometric
equation, log(AGB) = a + b·log(crown area), with species-specific coefficients for palm,
mango, and other crowns. As stated in the Introduction, these are allometric proxy values,
not field-validated measurements; we additionally note that the Jucker equation was
calibrated on natural and semi-natural tropical forest, and its application to coconut
palm (a monocot lacking secondary radial growth, structurally unlike the calibration
population) and managed mango horticulture is an unvalidated domain-transfer assumption
shared with much of the broader agroforestry and urban-forestry literature that applies
similar equations outside their calibration domain.

### The Residual Predictive Power Test

We fit an ordinary least-squares log-log allometric baseline, log(AGB+1) = α +
β·log(area+1) + γ·log(diameter+1), on the full dataset; the residuals ε define the
**allometric residuals** — the AGB variance not explained by linear crown geometry. For
each feature group, we train two models under identical 5-fold cross-validation (shuffled,
seed=42): one predicting log(AGB) (R²_raw) and one predicting ε (R²_resid), both
out-of-fold. The **Leakage Sensitivity Index** is then

LSI = 1 − max(R²_resid, 0) / max(R²_raw, ε)  (ε=0.001)

LSI≈1 indicates near-complete collapse — apparent predictive power is almost entirely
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
(α=1.0), Elastic Net (α=0.01, l1_ratio=0.5), Random Forest (200 trees), XGBoost (200
trees, depth 6), and LightGBM (200 trees, depth 6). For each (model, feature group,
target), we draw 1,000 paired bootstrap resamples of out-of-fold predictions for 95%
confidence intervals, and for four feature groups central to this paper's claims (Gabor,
the full vegetation-index ensemble, the ensemble excluding one flagged feature, and that
feature alone) we run 199-permutation significance tests under Ridge, applying a
Benjamini-Hochberg false discovery rate correction across the four tests. We report
Cohen's f² = R²/(1−R²) for headline R² values using conventional small/medium/large
thresholds (Cohen 1988), noting these are a psychology/social-science convention without a
remote-sensing-specific calibration.

### Robustness checks

Three checks test whether RPPT conclusions are artifacts of specific methodological
choices rather than the underlying phenomenon. **Spatially blocked cross-validation**
assigns crowns to 16 spatial blocks (4×4 grid over UTM centroid coordinates) and replaces
random K-fold with group K-fold, testing whether spatial autocorrelation between nearby
crowns — a distinct leakage channel from the allometric one RPPT targets — inflates
random-CV LSI values. **Nonlinear allometric baseline** refits the geometric baseline with
a Random Forest instead of OLS, testing whether conclusions depend on the linear-baseline
assumption; a baseline model less flexible than the diagnostic model being tested can leave
recoverable nonlinear geometric structure in its residual, which the diagnostic model then
rediscovers and can misreport as biological signal. **Subgroup exclusion** recomputes a
feature's diagnostics after excluding any subgroup where that feature had a documented role
in label or pseudo-label construction, testing whether an apparent residual signal survives
removal of the population where an annotation-leakage confound is possible; this check is
necessary because RPPT's residualization removes crown geometry from the target but not an
unrelated annotation rule's other inputs, so a feature could show RBIS>0 while still
recovering an annotation rule rather than an ecological relationship. At GKVK, this applies
to `json_exg_mean`, an Excess Green vegetation-index statistic partly used in the rule that
assigns the mango species pseudo-label.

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
object of study. Exact package versions are pinned in `requirements-lock.txt`.

---

## Results and Discussion

### Allometric baseline

Crown area alone explains R²=0.996 of log-AGB variance; adding crown diameter improves
this to R²=0.997 (Table 1). The AGB label is, for practical purposes, a near-deterministic
monotone function of crown-projected area under this construction — the precondition that
motivates residualization as a diagnostic strategy.

**Table 1** — Allometric baseline.

| Model | Target | Cross-validated R² | RMSE |
|---|---|---|---|
| Crown area (OLS) | log(AGB) | 0.996 | 0.025 log-units |
| Crown area + diameter (OLS) | log(AGB) | 0.997 | 0.019 log-units |
| Naive mean predictor | AGB (kg) | 0.000 | 402.2 kg |

### Gabor texture is predominantly an allometric proxy

Twelve per-crown Gabor texture features collapse from R²_raw=0.22 (Ridge) to 0.86 (Random
Forest) on raw AGB, to R²_resid=0.04–0.05 on allometric residuals, yielding LSI=0.83
(Ridge, 95% CI [0.78, 0.87]) to 0.94 (RF, 95% CI [0.92, 0.95]) — both within this paper's
"mostly-to-pure proxy" band across all five model families tested (Table 2, Table 3), and
stable across five cross-validation seeds (LSI range 0.828–0.835, Ridge) and four
hyperparameter settings per model family. A permutation test confirms the small residual
signal is nonetheless statistically distinguishable from chance (observed R²_resid=0.037
vs. null mean=−0.002, p=0.005 at the 199-permutation resolution floor, surviving
Benjamini-Hochberg correction): Gabor carries a real, small, statistically significant
residual signal alongside its dominant size-proxy component, not a literal zero. We derive
the underlying mechanism analytically. For a crown of equivalent radius r, the fraction of
pixels within one filter-kernel width of the boundary scales as perimeter/area ∝ 2/r.
Because Gabor responses are larger at edge transitions than crown interiors, per-crown mean
Gabor response decreases monotonically with radius — confirmed empirically
(r(Gabor_21px, log-area) = −0.498, p<0.001) — predicting exactly the negative
size-correlation observed, provided the kernel is smaller than the median crown radius
(satisfied here: largest kernel 21 px = 6.3 m against a 5 m median radius).

**Table 2** — RPPT results across representative linear and nonlinear models, with 95%
bootstrap confidence intervals (5-fold cross-validation, n=10,483).

| Feature group | *n* features | R²_raw (Ridge) | R²_resid (Ridge) | LSI (Ridge) [95% CI] | R²_raw (RF) | R²_resid (RF) | LSI (RF) [95% CI] |
|---|---|---|---|---|---|---|---|
| Gabor texture | 12 | 0.220 | 0.037 | 0.830 [0.78, 0.87] | 0.855 | 0.054 | 0.937 [0.92, 0.95] |
| Vegetation-index ensemble | 16 | 0.208 | 0.298 | −0.431 [−0.57, −0.30] | 0.535 | 0.547 | −0.023 [−0.07, 0.03] |
| Vegetation index, flagged feature excluded | 15 | 0.208 | 0.290 | −0.393 [−0.53, −0.27] | 0.535 | 0.438 | +0.181 [0.13, 0.22] |
| Flagged feature alone (`json_exg_mean`) | 1 | 0.045 | 0.272 | −4.99 [−6.17, −4.13] | −0.372 | 0.322 | undefined¹ |
| Geometry (negative control) | 8 | 0.983 | 0.083 | 0.916 | 0.998 | 0.349 | 0.651 |
| Spectral only (no geometry) | 43 | 0.572 | 0.313 | 0.453 | 0.893 | 0.641 | 0.283 |
| Full model | 51 | 0.988 | 0.331 | 0.665 | 1.000 | 0.971 | 0.029 |

¹ Undefined: R²_raw ≤ ε (Methods); the formula's denominator would otherwise be a fixed
floor unrelated to model performance.

### The Geometry Reliance Index is strongly model-dependent

Under linear models, explicit geometry features contribute roughly 43–47% of the full
model's fit beyond spectral features alone (GRI=0.42–0.47); under tree ensembles this falls
to 9–11% (GRI=0.09–0.11, Table 3). This does not mean tree ensembles rely less on
geometric information overall — spectral features alone already recover R²≈0.89–0.91 under
tree ensembles, nearly matching the full model, indicating tree ensembles reconstruct crown
geometry nonlinearly *from spectral features alone* far more efficiently than linear models
can, without needing explicit geometry columns. This is consistent with, not contrary to,
the Gabor-proxy finding above. Feature importance and SHAP values for the full Random
Forest model corroborate this directly: two explicit geometry features (`geom_area`,
`geom_diam`) jointly account for over 99.8% of impurity-based importance and over 98% of
mean absolute SHAP, with every spectral feature contributing one to two orders of magnitude
less — when geometry features are available, tree ensembles still prefer them as the most
efficient predictors even though they can reconstruct similar information from spectral
features alone when geometry is withheld.

**Table 3** — Geometry Reliance Index by model, with 95% bootstrap confidence intervals.

| Model | R²_full | R²_spectral-only | GRI [95% CI] |
|---|---|---|---|
| Ridge | 0.988 | 0.572 | 0.421 [0.41, 0.44] |
| Elastic Net | 0.980 | 0.524 | 0.465 [0.45, 0.48] |
| Random Forest | 1.000 | 0.893 | 0.107 [0.10, 0.11] |
| XGBoost | 1.000 | 0.908 | 0.092 [0.09, 0.10] |
| LightGBM | 1.000 | 0.910 | 0.090 [0.09, 0.09] |

### Model-dependence of mixed-signal diagnostics

The vegetation-index ensemble's LSI is negative under Ridge (−0.43) and Elastic Net
(−0.97) — residual R² substantially exceeds raw R², indicating the raw label suppresses
apparent skill under linear models — while XGBoost (+0.05) and LightGBM (+0.05) show the
opposite sign, and Random Forest (−0.02, 95% CI [−0.07, 0.03]) is not distinguishable from
zero in either direction. LSI sign for this feature group is therefore genuinely
model-family-dependent: two of three tree ensembles show a sign flip relative to linear
models, one does not, and a study reporting this diagnostic from a single model family
risks an incomplete or misleading conclusion. The Gabor group's LSI, by contrast, is high
and stable across every model family tested (Table 2, Table 3), illustrating that
model-dependence itself is a property of specific feature groups with genuinely mixed
content, not a general property of the diagnostic.

### A demonstrated case of annotation leakage

`json_exg_mean`, an Excess Green vegetation-index statistic, initially appeared to carry
strong genuine biological signal independent of crown geometry (RBIS=0.27, full sample).
This statistic was also used, in part, to construct the pseudo-label rule assigning the
mango species class. Excluding the 1,905 mango-labeled crowns and recomputing diagnostics
on the remaining 8,578 crowns collapses this signal to RBIS≈0.001 and R²_raw, R²_resid both
near zero — LSI in this regime is not meaningfully interpretable as a proxy-strength
measurement, but RBIS≈0.001 is unambiguous. The apparent biological signal is not partly
confounded by the mango-labeling rule; it is entirely explained by it. Outside the affected
subgroup, this feature is statistically indistinguishable from an allometric size proxy. We
regard this as a demonstrated, not merely disclosed-and-untested, instance of annotation
leakage, and as a concrete argument for including subgroup robustness checks whenever a
feature has any documented role in label or pseudo-label construction, not only a global
diagnostic across the full sample. Because the broader 15-feature vegetation-index ensemble
(with this feature excluded) carries substantial genuine signal (LSI=−0.39, Table 2), this
feature's null result should be read as specific to its annotation-leakage origin, not as
representative of vegetation-index behaviour generally at this site.

### Robustness checks

Spatially blocked cross-validation (16 blocks) gives LSI values close to their random-CV
counterparts for all three feature groups tested — Gabor 0.88 (spatial) vs. 0.83 (random);
vegetation-index ensemble −0.47 vs. −0.43; the flagged feature −5.18 vs. −5.00 — indicating
these conclusions are not artifacts of spatial autocorrelation between nearby crowns, a
distinct leakage channel from the allometric one under study. A nonlinear (Random Forest)
allometric baseline leaves the Gabor conclusion essentially unchanged (LSI=0.83 OLS vs.
0.82 RF baseline) and the vegetation-index ensemble's direction unchanged (LSI=−0.43 OLS
vs. −0.31 RF baseline), though roughly a third smaller under the more flexible baseline —
direct evidence that a residualization baseline less flexible than the diagnostic model can
overstate "genuine" signal for features correlated with unmodeled nonlinear geometric
structure. The geometry-only feature group, which by construction carries zero biological
information, illustrates this concern directly: under Ridge its R²_resid is small (0.08,
consistent with near-complete linear removal), but under Random Forest it rises to 0.33 — a
result that cannot be biological and must instead reflect Random Forest recovering
nonlinear relationships between geometry descriptors not used in the OLS baseline (e.g.,
circularity, elongation) and the small residual that baseline left behind. This value
serves as an informal noise floor for nonlinear-model residual leakage: the flagged
feature's own Random Forest R²_resid (0.20) falls below this floor, a second, independent
line of evidence — alongside the mango-subgroup exclusion result — against treating its
apparent signal as confirmed genuine content.

### External validation across independent datasets

Table 4 reports the allometric-tautology premise tested against two independent real
datasets. Both real field-measured NEON crown diameters (R²=0.33 across 30 sites) and real
UAV-detected ReforesTree bounding-box areas (R²=0.002 against independently field-measured
AGB) explain far less of their respective AGB labels than crown area explains GKVK's label
— not because field or UAV measurements are inherently noisier in the abstract, but because
neither label is constructed directly from the tested measurement, unlike GKVK's. This
gradient supports rather than undermines the paper's theoretical framing: allometric
tautology is not a fixed magnitude but a property of whether the evaluated geometric
measurement is the one used to construct the label. We attribute the sharper collapse at
ReforesTree relative to NEON to measurement quality and canopy structure — NEON's
diameters are individually calipered on comparatively open plots, while ReforesTree's
bounding boxes come from automated detection in dense, small-crowned agroforestry canopy
(median crown diameter ~2.4–3.1 m vs. GKVK's ~10 m) — rather than to frequent bounding-box
overlap, which a direct measurement on one tile found to be rare (0.91% of all possible
crown-pairs).

**Table 4** — Allometric tautology across three independent real datasets.

| Dataset | *n* | Crown-size measure | Label construction | R² (measure vs. label) |
|---|---|---|---|---|
| GKVK (this study) | 10,483 | Imagery-segmented crown area | Jucker (2017) equation on the same crown area | 0.996 (area) / 0.997 (area+diameter) |
| NEON, 30 sites | 6,937 | Field-measured crown diameter | Diameter²·height, independent | 0.334 |
| NEON, Guánica (tropical) | 71 | Field-measured crown diameter | Chave et al. (2014) equation, independent inputs | 0.265 |
| ReforesTree, all sites | 2,621 | UAV-detected bounding-box area | Field-measured AGB, independent | 0.0024 |

### The Gabor mechanism does not generalize to sites with weak allometric tautology

At two independent ReforesTree farms, Gabor texture features showed no detectable
predictive relationship with AGB in either direction — both R²_raw and R²_resid were
negative at both sites under both kernel configurations tested (Table 5), placing every
cell below LSI's validity floor. This is a distinct, fourth outcome from the three
originally anticipated (pure proxy, intermediate, or genuine signal): no detectable signal
at all, in a setting where the underlying allometric tautology is itself weak or absent
(same-measurement R²=0.0098 at Site 1, R²=0.0000 at Site 2). Two independent farms
returning the same qualitative answer is meaningfully stronger evidence than one. We
interpret this as evidence against a universal, architecture-independent Gabor-proxy
mechanism and for the hypothesis that Gabor's apparent skill at GKVK is conditional on the
strength of the label's own geometric construction: where the label is only weakly
geometric to begin with, there is no strong geometric signal for texture to proxy, and
Gabor shows no signal at all rather than revealing independent biological information. We
state this as a hypothesis generated by two consistent, low-powered tests (n=100, n=82),
not as a finding established with the confidence of the GKVK result itself — total
imagery-based cross-site n (182) remains an order of magnitude below GKVK's 10,483, and
four of ReforesTree's six sites remain untested at the imagery level, a direction for
future replication now technically demonstrated as feasible via single-tile downloads
rather than requiring the full 7.5 GB archive.

**Table 5** — External Gabor-proxy replication at two independent ReforesTree sites.

| Quantity | GKVK (Ridge) | Site 1, same-px kernels | Site 1, crown-relative kernels | Site 2, same-px kernels | Site 2, crown-relative kernels |
|---|---|---|---|---|---|
| *n* | 10,483 | 100 | 100 | 82 | 82 |
| Allometric baseline R² | 0.997 | 0.0098 | 0.0098 | 0.0000 | 0.0000 |
| Gabor R²_raw | 0.220 | −0.110 | −0.329 | −0.334 | −0.067 |
| Gabor R²_resid | 0.037 | −0.139 | −0.339 | −0.335 | −0.066 |
| LSI | 0.830 | undefined | undefined | undefined | undefined |

### A practical mitigation

Table 6 tests whether training a spectral/texture model on allometric residuals, then
summing its prediction with the explicit allometric baseline, both avoids the Gabor-type
failure mode and preserves predictive accuracy. It does more than preserve accuracy: for
both model families tested, the mitigation *exceeds* the naive direct-prediction
approach's accuracy by a wide margin (RMSE reduced 13–30-fold), because the explicit
baseline supplies geometric signal the naive spectral-only model has no access to at all,
while the residual model's own component (R²=0.31 Ridge, 0.64 RF) is fully auditable as
the non-geometric contribution — matching the "spectral-only" R²_resid values in Table 2
almost exactly, an internal consistency check. A practitioner need not choose between
accuracy and leakage-transparency: we recommend this decomposition — explicit baseline
plus a residual-trained model, summed — as a practical corrective alongside the diagnostic.

**Table 6** — Residual-plus-baseline mitigation versus naive direct prediction (43
non-geometry features, 5-fold cross-validation, n=10,483).

| Model | Approach | R² (log AGB) | RMSE (kg) |
|---|---|---|---|
| Ridge | Naive: predict raw log(AGB) directly | 0.572 | 321.5 |
| Ridge | Mitigation: baseline + residual model | 0.998 | 23.4 |
| Random Forest | Naive: predict raw log(AGB) directly | 0.893 | 193.0 |
| Random Forest | Mitigation: baseline + residual model | 0.999 | 6.4 |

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
significance tests use Ridge only, for computational tractability at this sample size.
Reported confidence intervals and p-values treat crowns as independent observations under
row-level resampling; crowns are spatially clustered, which likely narrows reported
intervals relative to a clustered-variance estimator, and should be read as a lower bound
on true uncertainty. Cohen's f² thresholds follow a psychology/social-science convention
without remote-sensing-specific calibration. The nonlinear-baseline robustness check was
run for three of seven feature groups; results for the remaining groups are interpreted
qualitatively via the geometry-only negative control rather than directly re-verified.

---

## Conclusions

Per-crown Gabor texture features at 0.9–6.3 m spatial scales are predominantly crown-size
proxies in individual tree crown AGB models built on Jucker-derived allometric labels:
residual R² falls to 0.04–0.05 from a substantial raw R² of 0.22–0.86, yielding LSI of
0.83–0.94, stable across five model families, five cross-validation seeds, and multiple
hyperparameter settings, with a small but statistically significant residual signal
distinguishing this from a literal zero. A boundary-edge-density mechanism provides an
analytical account of this collapse. A 15-feature vegetation-index ensemble, by contrast,
carries substantial genuine, non-geometric signal, with a sign that is itself genuinely
model-family-dependent — confirmed for two of three tree-ensemble models tested, not all
three, illustrating why single-model-family leakage diagnostics risk incomplete
conclusions. A single vegetation-index feature initially thought to carry the clearest
genuine biological signal in this study was shown, through a targeted subgroup-exclusion
test, to owe its entire apparent signal to a demonstrated case of annotation leakage in a
species-labeling rule. Independent checks on real NEON and ReforesTree data show the
allometric tautology observed at GKVK is not a universal magnitude but specific to labels
constructed directly from the tested geometric measurement, and a real Gabor-texture
replication at two independent ReforesTree sites found no detectable signal in either
direction, consistent with the hypothesis that Gabor's apparent skill is conditional on the
underlying label's own geometric strength rather than a universal property of the feature.
Finally, training on allometric residuals plus an explicit geometric baseline recovers full
predictive accuracy while remaining fully auditable, offering a practical corrective
alongside the four diagnostic metrics and the broader protocol this paper introduces. Every
result should be read, throughout, as evidence about geometry-independence rather than
biological validity, given that no field-measured ground truth exists in this dataset;
closing that gap remains the highest-value direction for future work.

---

## Acknowledgements

No external funding was received for this work. All code, data, and exact computational
environment are publicly available at github.com/1stsimplifycode/biomass-carbon-rppt under
the MIT License (see Materials and Methods, Code and data availability).

---

## References

Chave J, Coomes D, Jansen S, Lewis SL, Swenson NG, Zanne AE (2009). Towards a worldwide
wood economics spectrum. Ecology Letters 12: 351-366. - doi: 10.1111/j.1461-0248.2009.01285.x

Chave J, Réjou-Méchain M, Búrquez A, Chidumayo E, Colgan MS, Delitti WBC, Duque A, Eid T,
Fearnside PM, Goodman RC, Henry M, Martínez-Yrízar A, Mugasha WA, Muller-Landau HC,
Mencuccini M, Nelson BW, Ngomanda A, Nogueira EM, Ortiz-Malavassi E, Pélissier R, Ploton P,
Ryan CM, Saldarriaga JG, Vieilledent G (2014). Improved allometric models to estimate the
aboveground biomass of tropical trees. Global Change Biology 20: 3177-3190. - doi:
10.1111/gcb.12629

Chavez PS (1988). An improved dark-object subtraction technique for atmospheric scattering
correction of multispectral data. Remote Sensing of Environment 24: 459-479. - doi:
10.1016/0034-4257(88)90019-3

Cohen J (1988). Statistical power analysis for the behavioral sciences (2nd edn). Lawrence
Erlbaum Associates, Hillsdale, NJ, USA, pp. 567.

Dalponte M, Bruzzone L, Gianelle D (2008). Fusion of hyperspectral and LiDAR remote sensing
data for classification of complex forest areas. IEEE Transactions on Geoscience and Remote
Sensing 46: 1416-1427. - doi: 10.1109/TGRS.2008.916480

Fassnacht FE, Latifi H, Stereńczak K, Modzelewska A, Lefsky M, Waser LT, Straub C, Ghosh A
(2016). Review of studies on tree species classification from remotely sensed data. Remote
Sensing of Environment 186: 64-87. - doi: 10.1016/j.rse.2016.08.013

Geirhos R, Jacobsen JH, Michaelis C, Zemel R, Brendel W, Bethge M, Wichmann FA (2020).
Shortcut learning in deep neural networks. Nature Machine Intelligence 2: 665-673. - doi:
10.1038/s42256-020-00257-z

Jucker T, Caspersen J, Chave J, Antin C, Barbier N, Bongers F, Dalponte M, van Ewijk KY,
Forrester DI, Haeni M, Higgins SI, Holdaway RJ, Iida Y, Lorimer C, Marshall PL, Momo S,
Moncrieff GR, Ploton P, Poorter L, Rahman KA, Schlund M, Sonké B, Sterck FJ, Trugman AT,
Usoltsev VA, Vanderwel MC, Waldner P, Wedeux BMM, Wirth C, Wöll H, Woods M, Xiang W,
Zimmermann NE, Coomes DA (2017). Allometric equations for integrating remote sensing
imagery into forest monitoring programmes. Global Change Biology 23: 177-190. - doi:
10.1111/gcb.13388

Kaartinen H, Hyyppä J, Yu X, Vastaranta M, Hyyppä H, Kukko A, Holopainen M, Heipke C,
Hirschmugl M, Morsdorf F, Næsset E, Pitkänen J, Popescu S, Solberg S, Wolf BM, Wu JC
(2012). An international comparison of individual tree detection and extraction using
airborne laser scanning. Remote Sensing 4: 950-974. - doi: 10.3390/rs4040950

Kapoor S, Narayanan A (2023). Leakage and the reproducibility crisis in machine-learning-based
science. Patterns 4: 100804. - doi: 10.1016/j.patter.2023.100804

Kaufman S, Rosset S, Perlich C, Stitelman O (2012). Leakage in data mining: formulation,
detection, and avoidance. ACM Transactions on Knowledge Discovery from Data 6: 1-21. - doi:
10.1145/2382577.2382579

Lindeberg T (1998). Feature detection with automatic scale selection. International Journal
of Computer Vision 30: 79-116. - doi: 10.1023/A:1008045108935

Meyer H, Pebesma E (2021). Predicting into unknown space? Estimating the area of
applicability of spatial prediction models. Methods in Ecology and Evolution 12: 1620-1633.
- doi: 10.1111/2041-210X.13650

Mohan M, Silva CA, Klauberg C, Jat P, Catts G, Cardil A, Hudak AT, Dia M (2017). Individual
tree detection from unmanned aerial vehicle (UAV) derived canopy height model in an open
canopy mixed conifer forest. Forests 8: 340. - doi: 10.3390/f8090340

National Ecological Observatory Network [NEON] (n.d.). Woody plant vegetation structure
(DP1.10098.001). NSF NEON, Boulder, CO, USA. [online] URL: https://data.neonscience.org/data-products/DP1.10098.001

Pearl J (2009). Causality: models, reasoning and inference (2nd edn). Cambridge University
Press, Cambridge, UK, pp. 484.

Ploton P, Mortier F, Réjou-Méchain M, Barbier N, Picard N, Rossi V, Dormann C, Cornu G,
Viennois G, Bayol N, Lyapustin A, Gourlet-Fleury S, Pélissier R (2020). Spatial validation
reveals poor predictive performance of large-scale ecological mapping models. Nature
Communications 11: 4540. - doi: 10.1038/s41467-020-18321-y

Popescu SC (2011). Satellite lidar vs. small footprint airborne lidar: comparing accuracy
of tree height estimation. Photogrammetric Engineering and Remote Sensing 77: 549-560.

Ramachandra TV, Aithal BH, Kulkarni G, Vinay S (2017). Green spaces in Bengaluru:
quantification through geospatial techniques. Indian Forester 143: 307-320.

Reiersen G, Dao D, Lütjens B, Klemmer K, Amara K, Steinegger A, Zhang C, Zhu XX (2022).
ReforesTree: a dataset for estimating tropical forest carbon stock with deep learning and
aerial imagery. Proceedings of the AAAI Conference on Artificial Intelligence 36:
12119-12125. - doi: 10.1609/aaai.v36i11.21471

Roberts DR, Bahn V, Ciuti S, Boyce MS, Elith J, Guillera-Arroita G, Hauenstein S,
Lahoz-Monfort JJ, Schröder B, Thuiller W, Warton DI, Wintle BA, Hartig F, Dormann CF
(2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or
phylogenetic structure. Ecography 40: 913-929. - doi: 10.1111/ecog.02881

Weinstein BG, Graves SJ, Marconi S, Singh A, Zare A, Stewart D, Bohlman SA, White EP
(2021). A benchmark dataset for individual tree crown delineation in co-registered
airborne RGB, LiDAR and hyperspectral imagery from the National Ecological Observation
Network. PLOS Computational Biology 17: e1009180. - doi: 10.1371/journal.pcbi.1009180

White JC, Coops NC, Wulder MA, Vastaranta M, Hilker T, Tompalski P (2016). Remote sensing
technologies for enhancing forest inventories: a review. Canadian Journal of Remote Sensing
42: 619-641. - doi: 10.1080/07038992.2016.1207484

Yu X, Hyyppä J, Vastaranta M, Holopainen M, Viitala R (2011). Predicting individual tree
attributes from airborne laser point clouds based on the random forests technique. ISPRS
Journal of Photogrammetry and Remote Sensing 66: 28-37. - doi:
10.1016/j.isprsjprs.2010.08.003

---

## Figure captions

**Figure 1** — RPPT workflow schematic: crown geometry → allometric equation → AGB label →
residualization → parallel raw/residual model evaluation → Leakage Sensitivity Index.

**Figure 2** — Taxonomy of leakage channels in remote-sensing-based ecological modelling
(spatial, target, allometric, annotation, shortcut learning) and RPPT's position within it.

**Figure 3** — Out-of-fold Ridge predictions for the Gabor and vegetation-index-ensemble
groups: true vs. predicted log(AGB) (top) and true vs. predicted allometric residual
(bottom), visually showing the Gabor group's collapse to a near-flat residual prediction
against the vegetation-index ensemble's retained residual structure.

**Figure 4** — Leakage Sensitivity Index by feature group and model with 95% bootstrap
confidence intervals, showing the vegetation-index ensemble's sign flip for XGBoost and
LightGBM but not Random Forest, and the Gabor group's stability across all five models.

**Figure 5** — Cross-site comparison of allometric tautology across GKVK, NEON structural
and Chave-equation tests, and the ReforesTree bounding-box test (Table 4).

**Figure 6** — (a) Crown area vs. AGB with the OLS log-log fit; (b) the resulting
allometric residual distribution, showing a species-systematic offset (mango, palm, other)
not captured by the area/diameter-only baseline.

**Figure 7** — Per-feature Proxy Dependence Score vs. Residual Biological Information Score
across all feature groups, showing Gabor features clustered at high proxy-dependence/
near-zero residual information, and the flagged vegetation-index feature's outlier position
before subgroup exclusion.

**Figure 8** — Gabor-proxy generalization test at two independent ReforesTree sites: (a)
R²_raw and R²_resid at GKVK vs. all four ReforesTree site × kernel-configuration
combinations, all negative; (b) crown-size differences between GKVK and both ReforesTree
sites motivating independently recalibrated, crown-relative kernel sizes per site.

---

## Appendix — RPPT practitioner checklist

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
after excluding any subgroup where that feature had a documented role in label or
pseudo-label construction, compare its nonlinear-model residual against a geometry-only
negative control, and confirm the result under spatially blocked cross-validation. (7) For
any feature group flagged in Step 5, do not discard it — retrain it to predict allometric
residuals and sum its prediction with the explicit baseline (Table 6).

Code: `src/evaluation/leakage_metrics.py`. Scripts: `run_leakage_diagnostics.py`,
`run_extended_diagnostics.py`, `run_robustness_checks.py`, `run_residual_mitigation.py`
(all in this repository's `scripts/` directory).
