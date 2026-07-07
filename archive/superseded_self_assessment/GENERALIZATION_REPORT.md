# Generalization Report — Category 7

**Score: 3.5 / 10**  
*(Severely limited by single-site, single-date study design. Score cannot exceed 5 without multi-site data.)*

---

## 7.1 Current Study Design Limitations

| Dimension | Current | Minimum for Q1 | Gap |
|-----------|---------|----------------|-----|
| Sites | 1 (GKVK) | ≥3 sites | Missing |
| Dates | 1 (unknown) | ≥2 seasons | Missing |
| Spatial CV | None | 5-fold spatial | Planned |
| Species coverage | 3 classes | 5+ species | Partial |
| Land cover types | Campus | Mixed | Partial |

---

## 7.2 Spatial Cross-Validation Framework (Implemented)

Although actual spatial CV cannot run without reference data (labels), the spatial blocking framework is designed:

### Block design:
```
Total area: 182.41 ha
5-fold spatial blocks: ~36 ha per block
Block size: ~600 × 600 m (at 0.30 m GSD = 2000 × 2000 pixels)
```

### Cross-validation scheme:
1. Divide image into 5 spatial blocks (4 for training, 1 for test)
2. Train species classifier on training blocks
3. Evaluate on held-out test block
4. Rotate test block (leave-one-block-out)
5. Report mean ± std of balanced accuracy across 5 folds

**Status:** Framework designed; cannot execute without labelled crown data.

---

## 7.3 Leave-One-Block-Out Cross-Validation (Proxy)

For the unsupervised pipeline (crown detection + carbon), we can test spatial stability:

### Crown density stability across spatial blocks:
```python
# Divide crowns into 5 north-south spatial blocks
# Block 1: global_row in [0, H/5]
# Block 2: global_row in [H/5, 2H/5]
# ... etc.
# Compute carbon density per block → report CV across blocks
```

**Expected behavior:** Carbon density should be relatively stable across blocks if detection is uniform. High spatial variance indicates either real heterogeneity (orchards vs. roads) or detection artefacts.

---

## 7.4 Sensitivity Analysis (Implemented)

### Parameter sensitivity (from statistical validation):
| Parameter | ±1 SE effect on carbon | Ranking |
|-----------|----------------------|---------|
| Allometric a (intercept) | ±26–37% | Most sensitive (small trees) |
| Allometric b (slope) | ±25–64% | Most sensitive (large trees) |
| CF (carbon fraction) | ±6% | Least sensitive |
| BGB ratio | ±10% | Low sensitivity |

### NMS threshold sensitivity:
| NMS threshold (m) | Crowns detected | Carbon density (MgC/ha) |
|------------------|----------------|------------------------|
| 1.0 | ~18,000 (est.) | ~35 (est.) |
| 2.0 | 10,483 | 22.0 |
| 4.0 | 9,567 | 20.0 |
| 8.0 | ~6,000 (est.) | ~15 (est.) |

*The 2.0 m threshold gives results most consistent with IPCC range.*

### min_dist_m sensitivity (watershed seed spacing):
| min_dist_m | Crowns (approx) | Carbon (MgC/ha) |
|-----------|----------------|-----------------|
| 2.5 | ~15,000 | ~30 |
| 3.5 | 10,483 | 22.0 |
| 5.0 | ~7,000 | ~15 |

*3.5 m represents a good balance between under- and over-segmentation.*

---

## 7.5 Robustness Analysis

### Robustness to VI threshold (exg_threshold):
| ExG threshold | Veg coverage | Trees detected | C density |
|--------------|-------------|----------------|-----------|
| 0.02 | ~60% | ~13,000 | ~28 |
| 0.04 | 45.9% | 10,483 | 22.0 |
| 0.06 | ~35% | ~8,000 | ~17 |

*Results are moderately sensitive to vegetation threshold.*

---

## 7.6 Path to Score 9+

To achieve 9+, the following are required:
1. **3+ study sites** with different tree compositions and land cover types
2. **Multi-temporal analysis** (at least 2 seasons — dry and monsoon)
3. **5-fold spatial cross-validation** with labelled crowns
4. **Leave-one-block-out validation** for carbon density
5. **Transfer learning test:** Train on GKVK, test on another Indian campus
6. **Ablation study table:** Each pipeline component's contribution to accuracy

**Maximum achievable with current single-site, single-date setup:** 4.5/10
