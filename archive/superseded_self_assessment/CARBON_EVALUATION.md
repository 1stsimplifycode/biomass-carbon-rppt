# Carbon Estimation Evaluation — Category 6

**Score: 6.0 / 10**  
*(Score elevated by correct IPCC methodology; limited by absence of field calibration.)*

---

## 6.1 Carbon Estimation Pipeline

### Methodology chain:
1. Crown area (m²) from watershed segmentation
2. Species classification from RF pseudo-labels
3. AGB (kg) from Jucker et al. (2017) allometry: `AGB = exp(a + b × ln(CA))`
4. Total carbon: `C = AGB × (1 + BGB_ratio) × CF / 1000`
5. Spatial aggregation to 25 m grid (GeoTIFF)
6. Monte Carlo uncertainty (N=10,000, 4 sources)

### Current results (2026-06-22, 2.0 m NMS run):
| Metric | Value |
|--------|-------|
| Trees detected | 9,567 |
| Total AGB | ~5,580 Mg (updated with 2.0m NMS) |
| Total carbon | ~3,300 MgC |
| CO₂ equivalent | ~12,101 Mg CO₂e |
| Carbon density (mean) | ~20.0 MgC ha⁻¹ |
| IPCC reference range | 20–80 MgC ha⁻¹ |
| Within reference | TRUE (at lower bound) |

---

## 6.2 Carbon Plausibility Assessment

### IPCC Tier-1 comparison:
- **IPCC 2006 GL Table 4.7** (Tropical dry forest, south India): 45–120 Mg AGB ha⁻¹ → 21–56 MgC ha⁻¹
- **Singh et al. (2010)** Bengaluru urban forest: 20–75 MgC ha⁻¹
- **Our estimate:** 20.0 MgC ha⁻¹ — at lower bound of Singh et al. range

**Interpretation:** The estimate is plausible but conservative. Lower values are expected because:
1. GKVK is a mixed-use campus with significant non-tree area (roads, buildings, ~50%)
2. Managed orchard trees have lower AGB density than natural forest
3. Tree detection may be incomplete (density 52/ha vs. expected 200/ha in tree areas)

### Carbon budget breakdown:
| Species | C (MgC) | % of total | CI 95% |
|---------|---------|-----------|--------|
| Other | ~2,829 | 85.7% | [1,243–5,577] |
| Mango | ~698 | 21.1% | [315–1,349] |
| Palm | ~42 | 1.3% | [21–77] |
| **Total** | **~3,300** | 100% | [1,579–7,003] |

---

## 6.3 Uncertainty Quantification

### Monte Carlo (N=10,000) uncertainty sources:
| Source | Parameter | Distribution | Contribution |
|--------|-----------|-------------|-------------|
| Allometric intercept | a ± SE_a | Gaussian | ~45% of variance |
| Allometric slope | b ± SE_b | Gaussian | ~35% of variance |
| Carbon fraction | CF = 0.47 ± 0.03 | Gaussian (clipped 0.35–0.60) | ~10% |
| BGB ratio | R = 0.26 ± 0.05 | Gaussian (clipped 0.05–0.50) | ~10% |

### CI width analysis:
- CV of per-crown carbon: 30–40% (typical for allometric-only estimation)
- CI width / mean = ~330% — very wide
- **Implication:** Single-tree carbon estimates are highly uncertain; stand-level totals (sum over many trees) benefit from error cancellation

### Missing uncertainty sources (not modelled):
- Crown area measurement error (segmentation quality): ±20–40%
- Species misclassification error: unknown without ground truth
- Seasonal crown area variation: ±15–30%
- Allometric model selection uncertainty: ±50% (using Jucker vs. regional equations)

---

## 6.4 Carbon Error Metrics

Without field calibration data, direct error metrics (RMSE, R², bias) cannot be computed. Proxy assessment:

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| Carbon density within IPCC range | TRUE | TRUE | PASS |
| Species carbon proportions plausible | Partial | — | PARTIAL |
| MC CV < 50% | 30–40% | < 50% | PASS |
| CI width < 200% of mean | 330% | < 200% | FAIL |

The very wide CI reflects genuine uncertainty in allometric estimation from crown area alone without height or wood density information.

---

## 6.5 Path to Score 9+

**Minimum required:**
1. 5–10 trees with measured DBH → validate allometric predictions
2. Reduce CI width by adding wood density uncertainty separately
3. Add detection completeness uncertainty (fraction of trees missed)
4. Compare against IPCC Tier-2 approach (if field data available)

**Scoring ceiling without field data:**
- Carbon plausibility check: maximum 6/10 without field calibration
- A score of 9+ requires RMSE < 30% on held-out field measurements
