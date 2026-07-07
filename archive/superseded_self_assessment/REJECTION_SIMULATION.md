# Reviewer Rejection Simulation
## 10 Independent Hostile Reviews — GKVK Biomass Pipeline

**Date:** 2026-06-24
**Stance:** Each reviewer is simulated as a hostile expert in their subfield.
Scores follow standard ISPRS/RSE 1–10 scale (1=strong reject, 10=strong accept).
Rejection probability = probability reviewer recommends major revision or reject.

---

## Reviewer 1 — Forest Biomass Ecologist (RSE audience)

**Profile:** 15 years field work, destructive sampling, IPCC carbon expert. Reads
every methods section for AGB validation. Does not care about algorithms.

**Major Criticism:**
> "The paper presents AGB predictions validated against allometric equations.
> No tree has been physically measured. The 'validation' R²=0.998 is therefore the
> model's ability to reproduce the Jucker (2017) formula from features that are
> inputs to that formula. This is a circular calculation, not a validation.
> I cannot recommend acceptance of any paper claiming AGB accuracy without at least
> 30 field-measured trees. The Jucker equation itself carries ±26% uncertainty when
> applied to urban managed trees — wider than the claimed prediction confidence.
> The ±1.3% carbon CI is not credible under any error model I am aware of."

**Requested revisions:**
- Minimum 30 field trees with DBH, height, species
- Corrected uncertainty propagation (detect omission + allometry + species)
- Remove carbon stock claims or clearly mark as preliminary

**Score: 3/10**
**Rejection probability: 95%** (major revisions required before re-review)

---

## Reviewer 2 — ITC Remote Sensing Specialist (ISPRS JPRS audience)

**Profile:** 10 years individual tree crown delineation, expert in watershed and
deep learning ITC. Published IoU benchmarks for tropical forests.

**Major Criticism:**
> "The paper claims to detect 10,483 individual tree crowns but provides no
> quantitative assessment of detection quality. IoU ≥ 0.25 precision-recall
> curves are standard since Zhen et al. 2016 and Weinstein et al. 2019.
> The density of 57.5 trees/ha is approximately 5–7× below the density expected
> in a tropical campus setting. This implies either over-segmentation (reported
> as detection) or severe under-detection, neither of which is quantified.
> Without an IoU-based evaluation against hand-digitised polygons, the ITC
> contribution cannot be assessed."

**Requested revisions:**
- Compute precision/recall at IoU≥0.25 and IoU≥0.5 against minimum 100 reference polygons
- Quantify and honestly report detection completeness
- Compare against state-of-the-art ITC methods (Weinstein 2019, DeepForest)

**Score: 4/10**
**Rejection probability: 80%**

---

## Reviewer 3 — Machine Learning / Remote Sensing (IEEE TGARS audience)

**Profile:** Deep expertise in CV + RS fusion. Cares about fair experiments, ablation
design, reproducibility, and model generalisability. Immediately spots leakage.

**Major Criticism:**
> "The authors report R²=0.998 for AGB prediction. Reading carefully, the target
> variable is AGB estimated from crown area via a deterministic allometric equation.
> The main predictor features include crown area and diameter. The model is therefore
> predicting a monotone function of one of its own inputs. This is not a machine learning
> result — it is the composition of two mathematical functions. The geometry-free R²=0.893
> is the correct result, and it is competitive, but it is buried in an appendix-like
> section rather than leading the paper.
>
> Additionally, the neural fusion comparison (Transformer R²=0.988) was conducted on
> n=3,000 while RF used n=10,483. This comparison is invalid. n=3,000 / n=10,483 = 28%
> sample — the RF would also perform worse at n=3,000. I require a fair comparison
> at equal training set size before any conclusion about fusion method ranking."

**Requested revisions:**
- Reframe paper around geometry-free R²=0.893 as primary result
- Retrain transformer/cross-attention on full n=10,483 for fair comparison
- Report geometry-inclusive results in a clearly labelled supplementary table

**Score: 5/10**
**Rejection probability: 65%** (borderline; fixable without field data)

---

## Reviewer 4 — Species Classification Expert (RSE/Ecol. Informatics audience)

**Profile:** 12 years hyperspectral species mapping. Expert in confusion matrices
and classification methodology. Immediately identifies pseudo-label schemes.

**Major Criticism:**
> "The species classification section is methodologically unsound. The labels
> (mango, palm, other) were assigned by morphological rules applied to the same
> features used for training. The reported F1=0.997 after 'fix' measures the
> model's ability to re-learn a threshold rule from the same data — this is rule
> recovery, not classification. GKVK has 450+ tree species; a 3-class system
> with morphological labels is not a species classification study. It is a
> shape-based clustering with RF applied to re-discover the clusters.
>
> I recommend either (a) removing the species section entirely from this paper
> and reserving it for a future paper with field labels, or (b) clearly labelling
> it as 'morphological pseudo-label recovery' and removing all F1 comparisons to
> field-validated studies."

**Requested revisions:**
- Retitle species section as "morphological pseudo-label evaluation"
- Remove any comparison of F1 to field-labelled benchmark studies
- Add explicit statement that these are heuristic groupings, not species identification

**Score: 4/10** (species section)
**Overall paper score (without species claims): 5.5/10)**
**Rejection probability: 70%** if species claims remain; 45% if properly scoped

---

## Reviewer 5 — Urban Ecology / Urban Forest Scientist (Urban Forestry audience)

**Profile:** Urban forest carbon accounting, city-scale biomass surveys. Familiar
with i-Tree Eco, McPherson allometries. Does not trust remote sensing papers without
ground truth.

**Major Criticism:**
> "The claimed carbon stock (22 MgC/ha for GKVK) has no field validation component.
> Typical urban forests in tropical India range 15–45 MgC/ha — the estimate is
> within the plausible range but that is not the same as being accurate. The
> uncertainty of ±1.3% is smaller than the measurement uncertainty of any physical
> carbon measurement I have seen. The real uncertainty is likely ±40–60% including
> detection completeness and allometric transfer bias.
>
> I also note that the paper uses a pantropical allometry (Jucker 2017) calibrated
> on wild forests, applied to managed campus trees that are pruned, irrigated, and
> selected for ornamental value. Such trees deviate systematically from the allometric
> baseline. Expected bias: 30–60% overestimate of AGB. The paper does not address this."

**Requested revisions:**
- Cite appropriate urban tree allometries (McPherson 2010, Nowak 1994) alongside Jucker
- Restate uncertainty as ±40–60% with explicit error budget
- Add a brief comparison of Jucker vs. urban-calibrated allometry predictions

**Score: 4/10**
**Rejection probability: 75%**

---

## Reviewer 6 — Sub-metre Image Analyst / Photogrammetry (ISPRS JPRS audience)

**Profile:** Expert in commercial satellite imagery at VHR (0.3–1m), knows ESRI,
Maxar, Pleiades. Will ask about image normalisation, shadow effects, atmospheric correction.

**Major Criticism:**
> "The commercial imagery source (described as 'ESRI') is not adequately characterised.
> ESRI World Imagery is a mosaic of multiple sensors, dates, and processing levels —
> the atmospheric correction status, sensor model, and acquisition date are typically
> unavailable for this product. This makes the spectral features (VI, RGB, CS) non-
> reproducible from any other data source. The Gabor texture results may be more
> robust, but the vegetation indices are sensor- and correction-dependent.
>
> The claimed 0.300m GSD is an ESRI zoom level specification, not a camera sensor
> resolution. The actual native resolution of the imagery may be 0.3–1.0m depending
> on the source tile. This must be stated honestly."

**Requested revisions:**
- Clarify ESRI imagery source, acquisition date, atmospheric correction status
- Add uncertainty analysis for VI features due to unknown atmospheric correction
- Validate at least one result with a known-provenance imagery source (e.g., Sentinel-2)

**Score: 5/10**
**Rejection probability: 55%**

---

## Reviewer 7 — Spatial Statistics Expert (Methods-focused)

**Profile:** Expertise in spatial autocorrelation, geostatistics, spatial CV design.
Will test every CV claim.

**Major Criticism:**
> "The spatial block holdout design uses 4 quadrants. This is a coarse spatial
> validation. At a 182 ha campus, 4 quadrants of ~46 ha each contain substantial
> within-quadrant spatial autocorrelation. The Moran's I of AGB residuals should
> be computed to verify the spatial autocorrelation claim (ΔR²=0.0001).
>
> However, I note that the authors correctly identify why spatial bias is negligible:
> the dominant predictor (crown geometry) is a non-spatial variable. This is an
> honest and correct observation. The spatial CV methodology is adequate for the
> claims made."

**Requested revisions:**
- Report Moran's I of AGB residuals as supporting evidence
- Consider a finer-grained spatial CV (10-fold block) for completeness

**Score: 6.5/10**
**Rejection probability: 35%** — this reviewer is the most sympathetic

---

## Reviewer 8 — Reproducibility / Open Science Reviewer (TGARS)

**Profile:** Focuses on code availability, data sharing, reproducibility. Tries
to run every paper's code.

**Major Criticism:**
> "The authors claim full reproducibility but the input imagery is from a commercial
> ESRI service, which is neither freely available nor fully documented in terms of
> provenance. The SRTM data is publicly available, as are the SAM weights.
> However, the full pipeline cannot be reproduced without purchasing or accessing
> the same commercial imagery tile, which is not guaranteed to remain available.
>
> The JSON output files (gkvk_crowns_isprs.json, multimodal_features_v3.npz) should
> be made available on Zenodo or figshare as a minimum data release, allowing the
> ML and analysis stages to be reproduced without the proprietary imagery."

**Requested revisions:**
- Publish derived data (feature matrices, crown polygons) on Zenodo
- Clarify imagery licensing constraints on reproducibility
- Add a 'Limitations on reproducibility' section

**Score: 7/10**
**Rejection probability: 30%** — most fixable review

---

## Reviewer 9 — Deep Learning / Foundation Model Specialist (TGARS)

**Profile:** Publishes on SAM, ViT, large vision models for remote sensing.
Expects rigorous evaluation of any foundation model component.

**Major Criticism:**
> "SAM (Segment Anything) is used for crown boundary refinement but is evaluated
> with no quantitative metric. There is no comparison against watershed-only
> baselines at IoU. The paper claims the pipeline is 'SAM-assisted' but cannot
> demonstrate any improvement over classical segmentation without an IoU evaluation.
> With no IoU results, the SAM integration is an engineering feature, not a
> scientific contribution. Either evaluate it properly or remove it from the
> abstract and introduction."

**Requested revisions:**
- Compute IoU for SAM-refined crowns vs. watershed-only vs. reference polygons
- If SAM does not improve IoU, remove SAM claims from the abstract

**Score: 5/10**
**Rejection probability: 60%**

---

## Reviewer 10 — Associate Editor (Handling Editor)

**Profile:** Experienced editor at RSE. Has seen all of the above criticisms before.
Makes the final recommendation based on patterns across reviewer reports.

**Editorial Assessment:**
> "The paper presents a technically competent urban remote sensing pipeline with one
> genuinely novel finding (Gabor texture achieving R²=0.860 without geometry).
> However, reviewers have raised multiple fundamental concerns:
>
> 1. AGB validation is circular (R1, R3): Fatal for RSE without field data.
> 2. No IoU for crown detection (R2, R9): Required for ITC papers at ISPRS JPRS.
> 3. Species labels are pseudo-labels (R4): Methodological misrepresentation if not scoped.
> 4. Carbon uncertainty is implausible (R1, R5): Must be corrected before acceptance.
>
> The neural fusion comparison (R3) and imagery documentation (R6) are fixable
> without field work. The AGB validation (R1) and crown IoU (R2) are not.
>
> I am inclined to recommend Major Revisions with a re-review requirement for R1
> (field data) and R2 (IoU). Without these two items, this paper cannot be accepted
> at RSE or ISPRS JPRS regardless of other improvements."

**Editor Score: 4.5/10**
**Decision: Major Revisions — re-review required**

---

## 3. Aggregated Scores

| Reviewer | Role | Score | Rejection Prob |
|---|---|---|---|
| R1 | Biomass Ecologist | 3/10 | 95% |
| R2 | ITC Specialist | 4/10 | 80% |
| R3 | ML/RS Fusion | 5/10 | 65% |
| R4 | Species Expert | 4/10 | 70% |
| R5 | Urban Ecologist | 4/10 | 75% |
| R6 | Image Analyst | 5/10 | 55% |
| R7 | Spatial Statistician | 6.5/10 | 35% |
| R8 | Reproducibility | 7/10 | 30% |
| R9 | Foundation Models | 5/10 | 60% |
| R10 | Associate Editor | 4.5/10 | — |
| **Average** | | **4.7/10** | **63%** |

**Simulated outcome: MAJOR REVISIONS (with re-review required)**
Not outright rejection — the paper has real content. But it will not be accepted
without field data (R1 + R2 combination).

---

## 4. Criticisms Addressable Without Field Work

| Reviewer | Criticism | Code/writing fix | Hours |
|---|---|---|---|
| R3 | Unfair neural comparison | Retrain transformer on n=10,483 | 4h GPU |
| R3 | Leaky abstract | Rewrite abstract | 2h |
| R6 | ESRI imagery not characterised | Add data source table | 2h |
| R7 | Moran's I not reported | Compute spatial autocorrelation | 1h |
| R8 | Data not on Zenodo | Upload NPZ + JSON | 2h |
| R9 | SAM not evaluated | Remove SAM from abstract OR add to IoU pipeline | 2h |
| R5 | Urban allometry not cited | Add McPherson 2010 and Nowak 1994 | 1h |
| R4 | Species framing | Rename section to "pseudo-label evaluation" | 1h |

**Total without field work: ~15 hours of targeted writing and re-running**
**Acceptance probability after these fixes: 35–45%** (from current 20–30%)

---

## 5. Criticisms Requiring Field Work

| Reviewer | Criticism | Minimum field effort |
|---|---|---|
| R1, R10 | No field AGB validation | 50 trees, DBH + GPS, 2 days |
| R2, R9 | No crown IoU | 200 crown digitisations in QGIS, 1 day |
| R4 | Pseudo-labels | Species ID for 50 trees, concurrent with R1 |
| R5 | Allometric transfer | 10 trees with destructive sampling (ideal, not minimum) |

**Acceptance probability after all field work: 70–80%**

---

## 6. The Review That Would Accept the Paper As-Is

Only R7 (spatial statistician) and R8 (reproducibility) show <40% rejection probability.
The paper would need all reviewers to be similar to R7/R8 — methodologically rigorous
but not requiring field validation. This is unlikely at RSE, ISPRS JPRS, or IEEE TGARS.

**A realistic journal for acceptance without field data:** Methods in Ecology and Evolution
(IF=6.6), or Remote Sensing (MDPI, IF=5.0) — both accept methods papers without
field-validated results if the contribution is clearly framed as a framework paper.
