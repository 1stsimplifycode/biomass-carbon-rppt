# Scale Isolation Test
## Do small-scale Gabor kernels carry genuine structural signal?

**Date:** 2026-06-24
**Key question:** When Gabor cannot encode crown scale (3-pixel = 0.9m kernels), does it
still predict AGB beyond crown size?

---

## Answer First

**No. At every scale — 3px (0.9m), 8px (2.4m), 21px (6.3m) — Gabor features collapse
to R²<0 after allometric residualization.** The size-proxy effect is not limited to
large-scale Gabor filters. It is present at all three scales tested, though largest
at 21px.

---

## 1. Scale Definitions

| Scale | Kernel size (px) | Physical size (m) | Spatial frequency |
|---|---|---|---|
| Small | 3 pixels | 0.9 m | Sub-crown (leaf/branch texture) |
| Medium | 8 pixels | 2.4 m | Crown interior regions |
| Large | 21 pixels | 6.3 m | Crown-scale (captures whole small crowns) |

At 0.3 m GSD, a 3-pixel kernel spans one tree branch. A 21-pixel kernel spans
6.3m — larger than the median crown diameter (9.96m / 2 ≈ 5m radius). At 21px,
the filter responds at spatial frequencies comparable to crown-level patterns.

---

## 2. Raw AGB Results (size proxy visible)

| Feature set | n_feat | R² (raw AGB, kg) | R² std | Scale correlation |
|---|---|---|---|---|
| Gabor 3px (sub-crown) | 4 | 0.3753 | 0.0133 | mean\|r_area\|=0.349 |
| Gabor 8px (crown interior) | 4 | 0.4957 | 0.0145 | mean\|r_area\|=0.415 |
| Gabor 21px (crown scale) | 4 | **0.6837** | 0.0102 | mean\|r_area\|=0.444 |
| Gabor all (12 features) | 12 | 0.7153 | 0.0075 | mean\|r_area\|=0.403 |
| VI (for reference) | 16 | 0.3727 | 0.0064 | — |
| Crown area alone | 1 | 0.9964* | — | r=1.000 |

*Area-only linear regression in log space: R²=0.9964

**Scale-R² monotonic relationship:** As kernel size increases from 3px→8px→21px,
R² on raw AGB increases from 0.375→0.496→0.684. This is exactly what is expected
from a size proxy: larger kernels capture crown-scale spatial patterns that more
directly reflect crown area.

---

## 3. Allometric Residuals Results (genuine signal test)

| Feature set | R² (allom. residuals, log) | R² std | Interpretation |
|---|---|---|---|
| Gabor 3px | **−0.054** | 0.011 | Below chance |
| Gabor 8px | **−0.047** | 0.016 | Below chance |
| Gabor 21px | **−0.056** | 0.017 | Below chance |
| Gabor all 12 | **−0.002** | 0.007 | Chance level |
| VI all 16 | **+0.498** | 0.039 | Genuine signal |

**All three Gabor scales produce negative R² on size-corrected AGB.**

The pattern is striking: 21px Gabor has the highest raw-AGB R² (0.684) but the
lowest residual R² (−0.056). This is the opposite of what genuine structural signal
would produce. A true structural predictor would show R²>0 on residuals, and the
signal would not collapse upon size correction.

---

## 4. The Area-Correlation Gradient

Measuring each Gabor feature's Pearson correlation with crown area:

| Scale | Feature | r with crown area | r with raw AGB | r with allom. resid. |
|---|---|---|---|---|
| 21px | Gabor_0_21_mean | −0.498 | −0.507 | ≈0 |
| 21px | Gabor_90_21_mean | −0.482 | −0.492 | ≈0 |
| 8px | Gabor_0_8_mean | −0.428 | −0.447 | ≈0 |
| 8px | Gabor_90_8_mean | −0.419 | −0.437 | ≈0 |
| 3px | Gabor_0_3_mean | −0.329 | −0.341 | ≈0 |
| 3px | Gabor_90_3_mean | −0.324 | −0.335 | ≈0 |

**Key observation:** For every feature, r_area ≈ r_AGB, meaning the Gabor-AGB
correlation is entirely explained by the Gabor-area correlation. There is no
additional predictive component.

The 21px features have the highest area correlation (r≈−0.49) and the highest
raw-AGB R² (0.684), consistent with them acting as the strongest size proxies.

The 3px features have lower area correlation (r≈−0.33), consistent with smaller
kernels being weaker size proxies and producing lower raw-AGB R² (0.375).

---

## 5. Size Leakage Decomposition (Phase 3A)

To isolate the area component vs. the diameter component of the Gabor signal:

**Area-only regression:** log(AGB) = a + b·log(area), R²=0.9964
**Residuals after area-only:** std=0.0228 log-units

Predicting area-only residuals with Gabor by scale:

| Scale | R² on area-only residuals | Interpretation |
|---|---|---|
| Gabor 3px | 0.046 | Tiny residual (diameter/shape proxy) |
| Gabor 8px | 0.097 | Moderate (diameter proxy) |
| Gabor 21px | **0.130** | Stronger diameter proxy |

After adding diameter to the regression (full allometric: area + diam, R²=0.9976):
- All Gabor scales → R²<0 on residuals

**This confirms the mechanism:**
1. Gabor correlates with crown area (size proxy layer 1)
2. 21px Gabor also correlates with crown diameter given area (size proxy layer 2)
3. After removing both area AND diameter, nothing remains

The 21px kernel's additional R²=0.130 on area-only residuals is not genuine structural
information — it is crown shape/elongation information encoded in the diameter variable.

---

## 6. Why Does Sub-Crown (3px) Scale Still Correlate with Area?

A 3-pixel kernel at 0.3m GSD spans 0.9m — clearly sub-crown. Why does it
still correlate with crown area at r=−0.33?

**Mechanism: Edge pixel contamination.**

A small crown (area=10 m²) has a diameter of ~3.6m = 12 pixels. With a 3px kernel,
most positions within this small crown are within 1-2 kernel widths of the crown
boundary. Crown boundaries generate high Gabor responses (edges and texture transitions).

A large crown (area=400 m²) has a diameter of ~23m = 76 pixels. The same 3px kernel,
when averaged across all crown pixels, gives lower mean response because the large
interior area has smooth, uniform canopy texture that contributes low Gabor response.

Therefore even the smallest (3px) kernel retains a size-proxy effect through boundary
edge density. The fraction of pixels near the crown boundary scales inversely with
crown size.

**Implication:** No Gabor mean feature can fully escape this boundary-edge-density
confound without explicit boundary distance correction.

---

## 7. What a Genuine Scale-Dependent Signal Would Look Like

If texture were genuinely encoding crown structural complexity (as the hypothesis
states), we would expect:

| Expected pattern | Observed pattern | Match? |
|---|---|---|
| R²>0 on allometric residuals at at least one scale | R²<0 at all scales | NO |
| Small scales (genuine texture) > large scales (size proxy) on residuals | All scales equivalent at ≈0 | NO |
| Area correlation increases from 3px to 21px (size proxy) | YES: 0.349→0.444 | YES (but shows it IS a proxy) |
| R² on residuals stable across size classes | R²≈0 at all size classes | YES (trivially zero) |

The observed pattern matches a pure size proxy hypothesis, not a structural information hypothesis.

---

## 8. Verdict on the Central Hypothesis

> "In flat agricultural landscapes, high-resolution texture encodes structural
> information that can substitute for height measurements in individual-tree
> biomass estimation."

| Component | Test | Result |
|---|---|---|
| "texture encodes structural information" | Gabor → allom. residuals | FALSIFIED (R²=−0.002) |
| "at sub-0.9m scale" | 3px Gabor → allom. residuals | FALSIFIED (R²=−0.054) |
| "at crown scale" | 21px Gabor → allom. residuals | FALSIFIED (R²=−0.056) |
| "substitute for height" | Gabor adds nothing after size | FALSIFIED |
| "flat terrain" | Topo features R²=−0.069 alone | CONFIRMED (height useless here) |

The hypothesis is fully falsified. Sub-0.5m Gabor texture from crown mean statistics
carries no predictive signal for individual tree AGB beyond crown size, at any spatial
scale from 0.9m to 6.3m.

---

## 9. Implications for the Literature

Published papers citing Gabor texture as a structural predictor for biomass should
be interpreted cautiously. If:
(a) AGB labels are allometric-equation derived from crown size, AND
(b) Gabor features are computed as per-crown means,

then the Gabor-AGB correlation will mechanically arise through the area-proxy pathway.
This residual test should be reported in any such paper.

The positive result (VI R²=0.498 on residuals, driven by json_exg_mean) suggests
that spectral greenness features, not texture, carry the genuine biological signal
in this dataset.
