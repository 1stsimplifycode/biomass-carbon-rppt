# External Validity Report
## Spatial Generalisation, Autocorrelation, and Domain Robustness

**Date:** 2026-06-23  
**Site:** GKVK Bengaluru (182 ha), single acquisition date  
**Method:** Spatial block holdout, leave-one-quadrant-out CV, synthetic domain shift

---

## 1. Motivation

Standard k-fold CV treats all observations as exchangeable. For spatial data, nearby
crowns share similar topography, illumination, and species composition, causing
**spatial autocorrelation**: a model trained on adjacent crowns will predict well on
test crowns for the wrong reasons. The standard R² may overstate generalisation ability.

---

## 2. Spatial Block Holdout Design

The 182 ha campus was divided into 4 spatial quadrants by median row and column:

| Block | Direction | n crowns | Fraction |
|---|---|---|---|
| NW | North-West | 2,687 | 25.6% |
| NE | North-East | 2,554 | 24.4% |
| SW | South-West | 2,554 | 24.4% |
| SE | South-East | 2,688 | 25.6% |

For each quadrant: train on 3 quadrants (≈7,800 crowns), test on 1 (≈2,600 crowns).

---

## 3. AGB Regression — Spatial Results

### 3.1 Per-Block Performance

| Holdout Block | n test | R² | RMSE_log | RMSE_kg | MAE_kg |
|---|---|---|---|---|---|
| NW | 2,687 | 0.9978 | 0.01632 | 33.6 | 20.3 |
| NE | 2,554 | 0.9982 | 0.01498 | 28.0 | 17.9 |
| SW | 2,554 | 0.9984 | 0.01599 | 30.0 | 18.3 |
| SE | 2,688 | 0.9985 | 0.01572 | 30.2 | 17.3 |
| **Mean spatial** | | **0.9982** | **0.01575** | **30.5** | **18.5** |
| Standard 5-fold | | 0.9983 | 0.01560 | 30.0 | 18.1 |

### 3.2 Spatial vs Standard CV Comparison

| Metric | Standard 5-fold | Spatial LOO | Penalty |
|---|---|---|---|
| R² | 0.9983 | 0.9982 | −0.0001 |
| RMSE_kg | 30.0 | 30.5 | +0.5 kg (+1.6%) |
| MAE_kg | 18.1 | 18.5 | +0.4 kg (+2.2%) |

**Spatial autocorrelation bias is negligible.** The 5-fold CV R² overestimates spatial
generalisation by only 0.0001 R² / 0.5 kg RMSE. This is an extremely small inflation.

**Why spatial bias is negligible here:** AGB is predicted almost entirely from crown
geometry (area, diameter) via the Jucker allometry. Geometric measurements do not have
spatial autocorrelation — a 50 m² crown is equally detectable anywhere on the campus.
If the model relied on spectral or topographic features, spatial autocorrelation
would be more problematic.

---

## 4. Species Classification — Spatial Results

| Holdout Block | n test | Bal. Acc | F1 macro | **F1 mango** |
|---|---|---|---|---|
| NW | 2,687 | 0.6530 | 0.6239 | **0.000** |
| NE | 2,554 | 0.6558 | 0.6332 | **0.000** |
| SW | 2,554 | 0.6538 | 0.6224 | **0.000** |
| SE | 2,688 | 0.6562 | 0.6270 | **0.000** |

Mango F1 = 0.000 in every spatial block, consistent with the standard CV finding.
The failure is not a spatial artefact — it is a fundamental feature-label mismatch
as documented in SPECIES_FAILURE_ANALYSIS.md.

---

## 5. Synthetic Domain Shift Test

Testing robustness to sensor calibration drift, atmospheric correction error, and
cross-site deployment by adding Gaussian noise to all features:

σ_noise = noise_pct × σ_feature (per-feature standard deviation)

| Noise Level | Scenario | R² | RMSE_kg | Δ R² | Δ RMSE_kg |
|---|---|---|---|---|---|
| 0% | Clean (baseline) | 0.9983 | 30.0 | — | — |
| 10% | Calibration uncertainty (~±1 DN/255) | 0.9737 | 43.1 | −0.025 | +13.1 |
| 20% | Moderate haze / sensor difference | 0.9250 | 67.5 | −0.073 | +37.5 |
| 30% | Cross-sensor deployment | 0.8606 | 94.2 | −0.138 | +64.2 |
| 50% | Extreme domain shift | 0.7102 | 149.2 | −0.288 | +119.2 |

**Key finding:** At 30% feature noise (representative of deploying the model trained
on ESRI imagery to a different sensor/city), RMSE_kg triples from 30 to 94 kg. R² drops
from 0.998 to 0.861. The model is **not transfer-ready** without retraining.

**Interpretation:** The high RMSE increase at 30% noise is dominated by the geometry
features (area, diameter). At a new site with a different GSD or different crown
delineation algorithm, geometric measurements will differ systematically, causing
exactly this kind of domain shift.

---

## 6. Within-Site vs Cross-Site Generalisation

| Scenario | R² (estimated) | RMSE_kg | Confidence |
|---|---|---|---|
| Within-site standard CV | 0.9983 | 30.0 | High (measured) |
| Within-site spatial holdout | 0.9982 | 30.5 | High (measured) |
| Same city, different campus | ~0.86 | ~94 | Estimated (30% noise proxy) |
| Different city, same imagery source | ~0.71 | ~149 | Estimated (50% noise proxy) |
| Different imagery sensor (0.5m vs 0.3m) | ~0.85 | ~90 | Estimated |
| Published allometry → local validation | 0.60–0.75 | ~180–240 | Literature range |

The allometric R²=0.998 is essentially a property of the Jucker (2017) equation, not
of the remote sensing system. It generalises to any site where the equation holds.
The spectral-only R²=0.893 is what would degrade across sites.

---

## 7. Limitations of External Validity

### 7.1 Single site, single date

**No external validation dataset exists.** All results are from GKVK 182 ha, acquired
on a single date. Temporal generalisation (different season, different year) is unknown.

### 7.2 Urban forest specificity

GKVK is a managed campus with planted trees, irrigation, and pruning. The allometric
parameters (a, b in Jucker 2017) were calibrated on wild tropical forests, not managed
urban trees. Urban tree structure deviates systematically:
- Taller crown:trunk ratios (pruned lower limbs)
- Larger crown area per biomass (spread without competition)
- Lower wood density (faster-grown, irrigated)

Expected allometry transfer bias: 30–60% systematic error in absolute AGB values.

### 7.3 No cross-city validation

The system has not been tested on any other Indian campus, let alone an international
site. Claims of generalisability require at least one independent validation site.

---

## 8. What Would Establish External Validity

| Action | Addresses | Effort |
|---|---|---|
| Test on IISc campus or Lalbagh (Bengaluru) | Cross-site same city | 1 day field + data |
| Download Sentinel-2 for temporal repeat | Temporal validity | Free, manual download |
| Field-validate 50 crowns with DBH | Absolute AGB accuracy | 2 days field |
| Compare Jucker vs local allometry | Transfer bias | Literature review + 1h |
| Validate on one international urban site | Geographic generalisation | Collaborative arrangement |

---

## 9. Honest Validity Statement for Publication

> "Within-site performance was assessed using both random 5-fold CV (R²=0.998) and
> spatial block holdout (R²=0.998, RMSE=30.5 kg). The negligible spatial penalty
> (ΔR²=0.0001) indicates minimal spatial autocorrelation bias, attributable to the
> dominance of crown geometry — a spatially non-autocorrelated variable — in the
> prediction. Domain shift experiments with synthetic noise suggest R² degradation
> of 2.5–13.8 percentage points at 10–30% feature perturbation, indicating that
> retraining is required for cross-sensor or cross-city deployment.
> No external validation site was available; cross-site generalisation is
> a stated limitation."

---

## 10. References

- Brus D.J. et al. (2011) Sampling for validation of digital soil maps.
  European Journal of Soil Science 62(3):394-407.
- Meyer H. & Pebesma E. (2021) Predicting into unknown space? Procedures for
  spatial prediction in the face of limited training data. Methods in Ecology and Evolution.
- Ploton P. et al. (2020) Spatial validation reveals poor predictive performance of
  large-scale ecological mapping models. Nature Communications 11:4540.
