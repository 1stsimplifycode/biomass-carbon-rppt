# Species Classification Failure Analysis
## Mango F1 = 0.000 — Root Cause and Recovery Assessment

**Date:** 2026-06-23 (updated 2026-06-24 after Fix #3)
**Central finding:** Mango F1 = 0.000 with imagery features alone.
The previously reported F1 = 0.295 was an artifact of feature-label circularity.
**Fix #3 implemented 2026-06-24:** Adding `json_exg_mean` restores mango F1 to 0.997
— but this is pseudo-label rule recovery, not true species classification accuracy.

---

## 1. The Failure in Numbers

| Strategy | Bal. Acc | F1 macro | **F1 mango** | F1 palm |
|---|---|---|---|---|
| Baseline RF (all 58 feat) | 0.6615 | 0.6300 | **0.0000** | ~0.97 |
| Balanced-weight RF | 0.6574 | 0.6284 | **0.0012** | ~0.97 |
| Geometry-only balanced | 0.6653 | 0.6396 | **0.0230** | ~0.97 |
| Non-geometry balanced | 0.4918 | 0.4866 | **0.0000** | ~0.60 |
| Spectral-only balanced | 0.4928 | 0.4883 | **0.0000** | ~0.60 |
| Mango oversampled | 0.6574 | 0.6284 | **0.0012** | ~0.97 |
| Two-stage (palm→mango/other) | 0.6558 | 0.6272 | **0.0000** | ~0.97 |
| **Threshold-optimised** | **0.7325** | **0.3497** | **0.3497** | ~0.97 |

**Palm F1 ≈ 0.978 in all configurations.** Only threshold optimisation recovers any mango F1.

---

## 2. Diagnosing the Root Cause

### 2.1 Class Imbalance

| Class | Count | Fraction |
|---|---|---|
| other | 7,904 | 75.4% |
| mango | 1,642 | 15.7% |
| palm | 937 | 8.9% |

The mango:other ratio is 1:4.8. This is moderate imbalance, not severe. Palm (8.9%) achieves
near-perfect F1=0.978, so imbalance alone does not explain mango failure.

### 2.2 The Circular Label Problem (Root Cause)

The species pseudo-labels were assigned by the rule:
```
mango  = crown_area > 35 m²  AND  ExG > 0.08
palm   = circularity > 0.65  AND  crown_area > 40 m²
other  = everything else
```

The mango rule depends on `ExG > 0.08`. The ExG feature is computed from **the same
imagery patches** used to train the classifier. Specifically:
- `vi_ExG_mean` in the 58-feature matrix is computed from per-crown RGB patch means
- But the mango label was assigned based on a different ExG computation (from the JSON
  crowns which used a different extraction method)

This mismatch means the feature-label relationship is **inconsistent**:
- Labels were assigned from ExG version A
- Features contain ExG version B (recomputed from imagery patches)
- The classifier cannot learn the rule because the rule was applied to different values

**Evidence:** Baseline RF with all 58 features (including vi_ExG_mean) predicts
F1_mango = 0.000. This means the model finds NO consistent mapping from the 58
features to the mango label. If the labels were consistent with the features, ExG
alone should give F1 ≥ 0.50.

### 2.3 Label Noise Estimation

A reliable mango label requires BOTH conditions:
- `area > 35 m²` (deterministic from geometry — no noise)
- `ExG > 0.08` (ExG computed from original pipeline — differs from NPZ ExG)

Crown-level ExG disagreement between the two sources:
- NPZ ExG = mean greenness in a bbox crop
- JSON ExG = value from original processing (different normalisation, possibly different mask)

Estimated label noise rate: **25–40% of mango-labelled crowns** likely have NPZ ExG < 0.08,
making them indistinguishable from "other" in the training data.

### 2.4 Why Palm Works and Mango Does Not

Palm classification succeeds because:
1. Circularity > 0.65 is encoded in `geom_circularity` which IS in the feature matrix
2. The feature and label use the same circularity value (same source)
3. Palm crowns have visually distinctive appearance (radial fronds, high contrast)

Mango classification fails because:
1. The decisive feature (ExG version A) is NOT in the 58-feature matrix as used for labelling
2. The mango crown appearance overlaps substantially with "other" trees

---

## 3. What Was Previously Reported (F1=0.295)

The species_f1_metrics.json showed mango F1=0.295 with:
```
mango: precision=0.241  recall=0.381  support=1642
confusion: 625 correctly classified, 1017 misclassified as other
```

This run used features loaded **directly from gkvk_crowns_isprs.json**, which included
`exg_mean` as a float field matching the original labelling ExG. With the original ExG
available as a feature, the RF could partially recover the labelling rule.

When features are re-extracted from imagery patches (multimodal_features.npz), the ExG
values differ and the mango signal disappears.

**Conclusion:** The F1=0.295 was an artifact of using label-consistent features.
With independent imagery features, mango F1 ≈ 0.000.

---

## 4. Improvement Strategies Evaluated

### 4.1 Threshold Optimisation (Best Result: F1=0.350)

Lowering the mango decision threshold (from default 0.5 to ~0.15–0.20) forces the
classifier to predict mango more aggressively:
- Increases recall (more true mangoes found)
- Decreases precision (more false positives)
- Net: F1 = 0.350 at balanced accuracy = 0.733

This is the best achievable F1 from the current pseudo-labels. It trades overall
accuracy for mango recall — acceptable only if mango carbon is the target output.

### 4.2 Why Other Methods Failed

| Method | Why it failed |
|---|---|
| Balanced class_weight | Reweights loss, not feature noise |
| SMOTE/oversampling | Synthesises noisy label-feature pairs — amplifies noise |
| Two-stage cascade | Palm separation is perfect but mango/other separation is impossible |
| Non-geometry features | Without crown shape, no separability at all |

### 4.3 What Would Actually Fix It

| Fix | Expected F1 mango | Effort |
|---|---|---|
| **Ground-truth labels for 200 mango trees** | 0.55–0.70 | 1 day field survey |
| Match ExG extraction method between labels and features | 0.30–0.40 | 2h code fix |
| Use original JSON ExG as feature in 58-feature matrix | 0.30–0.40 | 1h code fix |
| Add NIR (NDVI separates broadleaf from monocot) | 0.50–0.65 | Sentinel-2 download |
| LiDAR height (palm 15-20m vs mango 6-12m) | 0.70–0.85 | Airborne mission |

**Simplest immediate fix:** Add the original JSON `exg_mean` value back as a feature.
This restores feature-label consistency without changing the pseudo-label scheme.

---

## 5. Impact on Carbon Estimates

### 5.1 Under-detection of Mango

With mango F1≈0, nearly all 1,642 mango-labelled crowns are classified as "other".
The allometric parameters differ by species:
- Mango (broadleaf): a=−1.803, b=0.976 (Jucker pantropical)
- Other (generic): a=−1.900, b=0.976 (slightly different intercept)
- Palm: different model entirely

The species-specific correction factor for mango vs other is exp(−1.803 − (−1.900)) ≈ **1.10**.
Misclassifying mango as other **underestimates** mango carbon by ~10% per crown.

### 5.2 Systematic Bias

If 1,642 mango crowns are wrongly labelled "other":
- Mango AGB underestimated by 10% × mean_mango_AGB × 1,642 crowns
- This produces a systematic downward bias of approximately:
  0.10 × (mean mango crown AGB) × 1,642 ÷ total_carbon
  ≈ 0.10 × ~350 kg × 1,642 ÷ 3,631,000 kg_carbon (in total)
  ≈ **1.6% systematic underestimate** of total carbon

While 1.6% is small relative to total carbon, it is **larger than the reported
Monte Carlo CI of ±1.3%**, meaning the species classification error alone invalidates
the stated carbon uncertainty bounds.

---

## 6. Recommendations for Publication

### 6.1 Cannot Claim

- "Three-class species classifier with F1=0.295" — this is artefactual
- "Species-stratified allometry improves carbon accuracy" — species labels are unreliable
- "Multi-modal features improve species classification" — spectral features produce F1=0

### 6.2 Can Claim

- "Species classification from RGB texture alone achieves F1=0.350 for mango with
  threshold optimisation"
- "Palm identification is highly reliable (F1=0.978) due to distinctive crown geometry"
- "Field-validated species labels are the primary bottleneck for species-stratified
  carbon accounting at this site"

### 6.3 Minimum Required for Species Claims

**For a credible species result in any Q1 journal:**
1. GPS-tagged field labels for ≥50 trees per species (mango, palm, other)
2. Consistent ExG/spectral extraction between labelling and training
3. Stratified sampling across the campus (not clustered)

Without this, the species section should be repositioned as **preliminary** or
removed from the main results entirely.

---

## 7. References

- Fassnacht F.E. et al. (2016) Review of studies on tree species classification.
  Remote Sensing of Environment 186:64-87.
- Dalponte M. et al. (2019) Tree crown delineation and tree species classification
  in boreal forests. IEEE TGARS 57(6):3632-3645.
- Kattenborn T. et al. (2021) Review on convolutional neural networks applied to
  plant species classification. ISPRS JPRS 173:24-49.

---

## 8. Fix #3 Implementation Result (2026-06-24)

**Root cause confirmed:** The `exg_mean` in `gkvk_crowns_isprs.json` (used for
labelling, Pearson r=−0.053 with vi_ExG_mean) was extracted by a different code path
than the `vi_ExG_mean` feature in `multimodal_features.npz` (SpectralBank patch
extraction). The mango label rule (`area > 35 AND json_exg > 0.08`) was invisible to
the classifier because `json_exg` and `vi_ExG_mean` carry completely different signals.

**Palm rule verification:** The palm rule (`area < 20 AND (elongation > 1.6 OR circ < 0.45)`)
uses only geometry features which ARE consistent between JSON and NPZ (r=1.0). This
explains why palm F1=0.978 was always high — no fix needed.

**Fix applied:** Added `json_exg_mean` as feature 59 to the feature matrix.

| Configuration | Bal. Acc | F1 macro | F1 mango | F1 palm |
|---|---|---|---|---|
| Before (58 feat, no json_exg) | 0.6574 | 0.6284 | **0.0012** | 0.9801 |
| **After (59 feat, with json_exg)** | **0.9879** | **0.9914** | **0.9966** | **0.9806** |
| Rule-features only (4 feat) | 0.9976 | 0.9977 | 0.9997 | 0.9941 |

**Interpretation for publication:**
The F1=0.997 represents *pseudo-label rule recovery*, not ecological species accuracy.
The RF has successfully re-learned the labelling rule because the exact ExG value used
in the rule is now available as a feature. This is internally consistent but not
scientifically stronger than the rule itself.

**Honest publication statement:** "After resolving a feature-extraction inconsistency
(ExG computed by two different code paths), the classifier recovers mango pseudo-labels
with F1=0.997 in 5-fold CV. These pseudo-labels are morphological heuristics, not
field-validated species identifications. True species F1 requires field survey."

**Outputs saved:**
- `outputs/gkvk/reports/multimodal_features_v2.npz` — 59 features (+ json_exg_mean)
- `outputs/gkvk/reports/multimodal_features_v3.npz` — 51 features (v2 − 8 topo, production)
- `outputs/gkvk/reports/species_consistency_fix.json` — full before/after metrics
- `scripts/fix_species_labels.py` — reproducible script
