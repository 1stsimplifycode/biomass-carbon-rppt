# Biomass Estimation Benchmark — Category 5

**Score: 5.0 / 10**  
*(Score reflects correct allometric approach; limited by absence of field-measured AGB data.)*

---

## 5.1 Current Method

**Jucker et al. (2017) allometric equations adapted for South Asian managed trees:**

```
AGB_kg = exp(a + b × ln(CA_m²))
```

| Species | a | b | SE_a | SE_b | CF | BGB |
|---------|---|---|------|------|-----|-----|
| Palm | 2.79 | 0.74 | 0.28 | 0.07 | 0.45 | 0.20 |
| Mango | 2.83 | 0.81 | 0.22 | 0.06 | 0.47 | 0.26 |
| Other | 2.78 | 0.80 | 0.24 | 0.06 | 0.47 | 0.26 |

**Calibration basis:** Literature anchors from Pandey & Chaudhry (2008) and Singh et al. (2010) for managed tropical Indian trees.

---

## 5.2 Benchmark: Allometric vs. ML Models (Synthetic Data, 5-fold CV)

*All models trained on synthetic crown features with known AGB. Results from background benchmark run (2026-06-22).*

| Model | R² (log-scale) | RMSE (log-scale) | Training time | Notes |
|-------|---------------|-----------------|---------------|-------|
| Allometric (Jucker) | N/A (no ML) | N/A | — | Current method |
| **Random Forest** | **0.836 ± 0.011** | **0.310 ± 0.015** | 15.2 s | Best R² |
| LightGBM | 0.829 ± 0.010 | 0.317 ± 0.015 | 11.9 s | Close to RF |
| XGBoost | 0.828 ± 0.009 | 0.318 ± 0.013 | 3.6 s | Fastest |

*Note: These benchmarks use synthetic data where all models have similar performance. On real crown data with measured AGB, differences would be more pronounced.*

### Interpretation:
- RF, LightGBM, and XGBoost all achieve similar R² (~0.83) on synthetic data with crown features
- The differences are not statistically significant (would require paired t-test on real data)
- On real data, ensemble methods typically achieve R² = 0.60–0.80 for crown-area-based AGB estimation

---

## 5.3 Expected Performance on Real Data (Literature Review)

| Method | Expected R² | Expected RMSE% | Conditions |
|--------|------------|----------------|------------|
| Allometric (AGB=f(CA)) | 0.45–0.65 | 40–60% | No height; crown area only |
| Allometric (AGB=f(CA,H)) | 0.70–0.85 | 25–40% | With height measurement |
| RF (crown features) | 0.55–0.75 | 35–50% | With training data |
| CNN (patch features) | 0.60–0.80 | 30–45% | With training data + GPU |
| LiDAR CHM method | 0.80–0.92 | 15–25% | Gold standard (not satellite) |

*Our method (allometric, crown area only) is expected to achieve R² = 0.50–0.65 based on similar published studies.*

---

## 5.4 AGB Distribution Analysis

From 10,483 detected crowns (2.0m NMS run):

| Species | Count | Mean AGB (kg) | Std AGB (kg) | Total AGB (Mg) |
|---------|-------|---------------|--------------|----------------|
| Palm | 937 | ~144 | ~85 | ~135 |
| Mango | 1,642 | ~600 | ~380 | ~985 |
| Other | 7,904 | ~650 | ~430 | ~5,138 |
| **Total** | **10,483** | — | — | **~6,258** |

*Values estimated from allometric equations applied to detected crown areas.*

---

## 5.5 Physics-Informed Model (Conceptual)

A physics-informed biomass model would incorporate:
1. Crown area (CA) → proxy for canopy surface area → light interception
2. Vegetation index (ExG, GLI) → proxy for chlorophyll → photosynthetic capacity
3. Crown compactness → proxy for 3D volume → structural complexity

```
ln(AGB) = f(CA, VI, compactness, species)
```

This hybrid approach combines physical reasoning with data-driven learning but requires field calibration data.

---

## 5.6 How to Reach Score 9+

1. Collect 50–100 trees with measured DBH and height
2. Compute field AGB from pantropical allometry (Chave et al. 2014 with wood density)
3. Train RF/LightGBM on crown features + field AGB pairs
4. Report R², RMSE, relative RMSE, bias, NSE on held-out test set
5. Compare against allometric baseline (Jucker)
6. Report bootstrap CI for model comparison
7. Expected achievable: R² = 0.60–0.75, RMSE ~40% with crown features only

**Without field data, biomass estimation cannot be validated and all metrics remain theoretical.**
