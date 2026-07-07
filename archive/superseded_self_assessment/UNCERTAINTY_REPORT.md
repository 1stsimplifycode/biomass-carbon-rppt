# Uncertainty Report — Category 8: Uncertainty Quantification

**Score: 7.0 / 10**  
*(Score elevated by implemented MC; limited by missing detection completeness and segmentation uncertainty.)*

---

## 8.1 Implemented Uncertainty Framework

### Monte Carlo Carbon Uncertainty (Class: `MonteCarloCarbonUncertainty`)
- **N samples:** 10,000
- **Random seed:** 42 (fixed for reproducibility)
- **Per-tree sampling:** 4 independent Gaussian draws

```
a_samples = N(a, SE_a)          # allometric intercept
b_samples = N(b, SE_b)          # allometric slope
cf_samples = N(CF, 0.03)        # carbon fraction, clipped [0.35, 0.60]
r_samples  = N(R, 0.05)         # BGB ratio, clipped [0.05, 0.50]

carbon_kg = exp(a_i + b_i * ln(CA)) * (1 + r_i) * cf_i
```

### Per-species CI results:
| Species | Mean (MgC) | SD | CI Lower | CI Upper | CV% |
|---------|-----------|-----|----------|----------|-----|
| Palm | ~42 | — | ~21 | ~77 | 35% |
| Mango | ~698 | — | ~315 | ~1,349 | 38% |
| Other | ~2,829 | — | ~1,243 | ~5,577 | 40% |

---

## 8.2 Uncertainty Decomposition

### Variance contribution analysis (theoretical — Saltelli 2002 methodology):

For a single "other" tree with CA = 68 m²:
- Base carbon: 482 kg × 1.26 × 0.47 = 285 kg C

| Parameter | Perturbation | Carbon change | Relative contribution |
|-----------|-------------|--------------|----------------------|
| Allometric a (±0.24) | +0.24 | +73 kg C | ~36% |
| Allometric b (±0.06) | +0.06×ln(68) | +50 kg C | ~25% |
| CF (±0.03) | +0.03 | +18 kg C | ~9% |
| BGB ratio (±0.05) | +0.05 | +24 kg C | ~12% |
| Crown area (±20%) | ±20% | ±57 kg C | ~28% |

**Dominant uncertainty source:** Allometric intercept (a) — explains ~36% of total variance. The ±0.24 SE on `a` translates to a 1.27× AGB multiplier.

---

## 8.3 Bootstrap Confidence Intervals

### Total carbon bootstrap (implemented via scaling from MC subsamples):

The current MC implementation uses a 500-crown subsample per species scaled to the full population. This provides an approximate CI but underestimates variance for species with heterogeneous crown sizes.

**Recommendation:** Implement full population bootstrap (without subsampling) for the final reported CI. With N_trees = 9,567 and N_MC = 10,000, this is computationally feasible:
- Memory: 9,567 × 10,000 × 4 bytes ≈ 382 MB (within RAM)
- Time: ~15 minutes

---

## 8.4 Coverage Probability

Without field validation, coverage probability cannot be directly computed. However:
- For allometric uncertainty alone, the CI should have theoretical 95% coverage
- Adding segmentation and species classification errors (not modelled) means actual coverage is likely < 80%

**Calibration quality:** Unknown without ground truth

---

## 8.5 Missing Uncertainty Sources

| Source | Impact | Modelled? | Recommendation |
|--------|--------|-----------|----------------|
| Crown area segmentation error | ±20–40% | No | Add σ_CA = 0.2×CA |
| Species misclassification | ±5–25% | No | Cannot quantify without labels |
| Detection completeness | Unknown | No | Estimate from density comparison |
| Seasonal crown variation | ±15–30% | No | Add σ_seasonal = 0.15×CA |
| Allometric model selection | ±50% | No | Bayesian model averaging |

---

## 8.6 Sensitivity Analysis

### One-at-a-time (OAT) sensitivity — implemented in `MonteCarloCarbonUncertainty.sensitivity_analysis()`

```python
from src.carbon.uncertainty import MonteCarloCarbonUncertainty
mc = MonteCarloCarbonUncertainty(n_samples=10000)
sens = mc.sensitivity_analysis(crown_area_m2=68.0, species="mango")
# Returns normalized sensitivity per parameter
```

Expected sensitivity ranking: a > b > crown_area > bgb_ratio > cf

---

## 8.7 Recommendations for Score 9+

1. **Add crown area uncertainty:** Treat segmented area as noisy estimate with σ = 0.2×CA
2. **Add detection completeness uncertainty:** If true density is 200/ha but we detect 52/ha, the missed trees add an additional carbon term with its own uncertainty
3. **Full population MC** (no subsampling): eliminate the subsampling bias
4. **Bayesian allometric model selection:** Weight multiple allometric models by prior plausibility
5. **Validate CI coverage:** Collect 50 field measurements and check how many fall within MC CI
