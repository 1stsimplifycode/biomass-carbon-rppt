# Table Plan — Publication Package

---

## Table 1 — Study Site and Imagery Characteristics
| Parameter | Value |
|-----------|-------|
| Site name | Gandhi Krishi Vigyana Kendra (GKVK) |
| Location | 13.07°N, 77.58°E, Karnataka, India |
| Area mapped | 182.41 ha |
| Imagery source | ESRI World Imagery, zoom-19 |
| Nominal GSD | 0.298 m/px (0.300 m after reprojection) |
| Projection | UTM Zone 43N (EPSG:32643) |
| Image dimensions | 4,488 × 4,516 px |
| Bands | RGB (no NIR) |
| Processing applied | DOS-1, CLAHE |

## Table 2 — Allometric Parameters (Species-specific)
| Species | a | b | SE_a | SE_b | CF | BGB ratio | Source |
|---------|---|---|------|------|-----|-----------|--------|
| Palm | 2.79 | 0.74 | 0.28 | 0.07 | 0.45 | 0.20 | Jucker (2017) adapted |
| Mango | 2.83 | 0.81 | 0.22 | 0.06 | 0.47 | 0.26 | Jucker (2017) adapted |
| Other | 2.78 | 0.80 | 0.24 | 0.06 | 0.47 | 0.26 | Jucker (2017) adapted |

## Table 3 — Crown Detection Results
| Metric | Value |
|--------|-------|
| Tiles processed | 256 |
| Raw crowns (pre-NMS) | 31,437 |
| After NMS (2.0 m) | 10,483 |
| Mean crown area (m²) | 93.4 ± 78.3 |
| Median crown area (m²) | ~57 |
| Crown area range (5–95%) | ~10–240 m² |
| Detection density | 57.5 trees/ha |
| IPCC reference range | 50–450 trees/ha (campus) |

## Table 4 — Species Composition
| Species | Count | % | Mean area (m²) | Total AGB (Mg) |
|---------|-------|---|----------------|----------------|
| Palm | 937 | 8.9% | ~18 | ~135 |
| Mango | 1,642 | 15.7% | ~80 | ~985 |
| Other | 7,904 | 75.4% | ~100 | ~5,138 |
| **Total** | **10,483** | 100% | 93.4 | **~6,258** |

## Table 5 — Carbon Stock Summary
| Parameter | Value | 95% CI | Reference |
|-----------|-------|--------|-----------|
| Total AGB (Mg) | ~6,258 | — | — |
| Total carbon (MgC) | 3,631 | [3,585–3,679]* | — |
| CO₂ equivalent (Mg) | 13,315 | — | — |
| Carbon density (MgC/ha) | 22.0 | — | 20–80 (IPCC Tier-1) |
| Monte Carlo CI total (MgC) | 3,631 | [1,579–7,003]** | — |

*Bootstrap CI (sampling uncertainty only)  
**Monte Carlo CI (allometric uncertainty)

## Table 6 — Statistical Validation Summary
| Test | Statistic | p-value | Interpretation |
|------|-----------|---------|----------------|
| Crown area: mango vs. other | U=7,401,525 | < 0.001 | Significant |
| Crown area: mango vs. palm | U=1,538,554 | < 0.001 | Significant |
| Crown area: other vs. palm | U=7,181,838 | < 0.001 | Significant |
| Species proportion chi2 | 3,273.5 (df=2) | < 0.001 | Mango under-classified |
| Density plausibility (Poisson) | — | < 0.001 | Under-detection |
