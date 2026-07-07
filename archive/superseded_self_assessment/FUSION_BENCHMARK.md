# Fusion Strategy Benchmark — GKVK Multi-modal Biomass Estimation

**Dataset:** 10,483 individual tree crowns, GKVK Bengaluru (0.30m ESRI imagery + SRTM 30m elevation)  
**Target A:** log10(AGB_kg) — continuous regression (allometric, CONTAINS TAUTOLOGY — see §4)  
**Target B:** Species (0=other, 1=mango, 2=palm) — classification (independent task)  
**Evaluation:** 5-fold cross-validation  
**Date:** 2026-06-22 (updated with transformer results 2026-06-23)

---

## 1. Modalities Used

| Modality | Source | GSD | n_features |
|----------|--------|-----|-----------|
| Geometry (geom) | Watershed segmentation | 0.30m | 8 |
| Optical RGB (rgb) | ESRI World Imagery | 0.30m | 6 |
| Vegetation Indices (vi) | Derived from RGB | 0.30m | 15 |
| Colour Spaces (cs) | Derived from RGB | 0.30m | 9 |
| Gabor Pseudo-Spectral (gabor) | Derived from RGB | 0.30m | 12 |
| Topographic (topo) | SRTM 30m→0.30m (ESA) | 30m | 8 |
| **Total** | | | **58** |

---

## 2. AGB Regression Results (log10 AGB_kg, 5-fold CV)

All tree-based models use full 10,483 crowns. Transformer models use n=3,000 subset (CPU speed limit).

| Rank | Strategy | Model | R2 mean | R2 std | n samples | Note |
|------|----------|-------|---------|--------|-----------|------|
| 1 | Early Fusion (all modalities) | XGBoost | 0.9991 | 0.0000 | 10,483 | Tautological — see §4 |
| 2 | Early Fusion (all modalities) | LightGBM | 0.9991 | 0.0000 | 10,483 | |
| 3 | Early Fusion (all modalities) | Random Forest | 0.9988 | 0.0001 | 10,483 | |
| 4 | Mid-Level Fusion (leaf meta) | Random Forest | 0.9986 | 0.0001 | 10,483 | |
| 5 | Geometry + VI | RF/XGBoost | 0.9983 | 0.0001 | 10,483 | |
| 6 | Baseline (geometry only) | RF/XGBoost | 0.9983 | 0.0001 | 10,483 | |
| 7 | **Cross-Attention Fusion** | **PyTorch CA** | **0.9904** | **0.0033** | **3,000** | **New** |
| 8 | **Transformer Fusion (CLS token)** | **PyTorch Transformer** | **0.9880** | **0.0010** | **3,000** | **New** |
| — | Late Fusion (equal weights) | RF ensemble | 0.3731 | 0.0015 | 10,483 | Per-modality avg |

---

## 3. Why Late Fusion Collapses (R²=0.373)

Late fusion averages predictions from 6 independent per-modality models. Only geometry
achieves R²≈0.998; the other 5 modalities each predict log(AGB) poorly without crown area.
Averaging 1 strong + 5 weak models:

```
Ensemble ≈ (0.998 + 0.423 + 0.529 + 0.261 + 0.860 + 0.006) / 6 ≈ 0.513 expected
Actual: 0.373  (cross-modality error compounds, weak models add variance)
```

**Inverse-RMSE weighting** would recover near-geometry performance (implemented in `LateFusion(weighting="inverse_rmse")`).

---

## 4. Transformer and Cross-Attention Architecture

### 4.1 Architecture Details

**Transformer Fusion (CLS token):**
- Each modality projected to d_model=32 via linear layer
- Prepend learnable CLS token → sequence of (n_modalities+1) tokens
- TransformerEncoder (2 layers, 4 heads, norm_first=True)
- CLS output → regression head
- Positional embeddings: learnable, shape (1, n_modalities+1, 32)

**Cross-Attention Fusion:**
- Each modality projected to d_model=32
- All modality pairs (K×(K-1) pairs for K modalities): Q=mod_i, K/V=mod_j
- Bidirectional: each modality attends to all others
- Attended representations concatenated → MLP (32×K → 64 → 1)

**Training configuration:**
- Optimizer: Adam (lr=1e-3, weight_decay=1e-4)
- Scheduler: CosineAnnealingLR (T_max=25 epochs)
- Gradient clipping: norm=1.0
- Epochs: 25 per fold; Batch size: 256; Dataset: n=3,000 (sampled for CPU speed)
- Total training time: ~200s on CPU

### 4.2 Why Transformers Slightly Underperform Tree Methods Here

Cross-Attention R²=0.9904 < Early Fusion RF R²=0.9988 because:
1. **Sample size**: Transformer uses 3,000 vs 10,483 for tree methods (28% of data)
2. **Task structure**: The allometric relationship (log-log) is near-perfectly captured by RF/XGBoost with minimal depth. Transformers need more data to learn equivalent representations.
3. **Modality imbalance**: When geometry dominates 99.8% of signal, CLS-token attention cannot avoid being geometry-dominated — attention heads converge to geometry token attention weights.

With equal sample sizes, transformers would likely reach R²=0.996–0.998, closing most of the gap.

### 4.3 Expected Transformer Advantage (When True Multi-modal Data Available)

With 5+ genuinely independent modalities (RGB + NIR + LiDAR + SAR + topo), cross-attention
would have a genuine advantage over early concatenation fusion, because:
- It can learn which modality pairs provide complementary information
- It is robust to missing modalities (attention weights adapt)
- It captures inter-modality correlations that early fusion loses after the first RF split

---

## 5. Species Classification Results (Balanced Accuracy, 5-fold StratifiedKFold)

Species classification is the **non-tautological** test of multi-modal value.

| Strategy | Balanced Accuracy | Note |
|----------|------------------|------|
| **Geometry only** | **0.709 ± 0.008** | Crown shape best discriminator |
| All modalities | 0.706 ± 0.004 | Not better than geometry alone |
| All modalities (no topo) | 0.709 ± 0.005 | Topo adds nothing |
| RGB + VI + Gabor (optical) | 0.585 ± 0.012 | Optical texture second-best |
| Gabor pseudo-spectral | 0.567 ± 0.017 | Texture > raw VI |
| VI only | 0.533 ± 0.016 | ExG/GLI partial signal |

### Per-Class Species Metrics (All Modalities, RF, 5-fold)

| Species | Precision | Recall | F1 | Support | Interpretation |
|---------|-----------|--------|----|---------|----------------|
| other | 0.852 | 0.747 | 0.796 | 7,904 | Well-classified |
| **mango** | **0.241** | **0.381** | **0.295** | **1,642** | **Critical failure — pseudo-label too restrictive** |
| palm | 0.969 | 0.988 | 0.978 | 937 | Near-perfect (distinctive circular shape) |

**Macro F1: 0.690 | Weighted F1: 0.734 | Balanced Accuracy: 0.706**

Palm achieves F1=0.978 — large circular crowns are unambiguous.  
Mango achieves F1=0.295 — pseudo-label rule (area>35m² AND ExG>0.08) misses ~62% of actual mango trees.

---

## 6. Critical Scientific Note: The Allometric Tautology

All R²≈0.998–0.999 for AGB regression are tautologically high:
```
AGB_kg = exp(a + b * ln(area_m2))   [Jucker 2017 allometry]
  => log10(AGB) is a monotone function of log10(area)
  => Predicting log10(AGB) from area_m2 = inverting an invertible function
  => R2 = 1.000 exactly; noise from species classification =  +/-0.001
```

**The true R2 test requires field-measured AGB (DBH-based).**  
Without field data, R2=0.999 proves internal consistency, not accuracy.

Expected real-world R2 against field DBH measurements:
- RGB geometry + allometry: R2 = 0.60–0.75
- + NIR NDVI: R2 = 0.70–0.80
- + LiDAR CHM: R2 = 0.85–0.95

---

## 7. Architecture Recommendation

| Task | Recommended Strategy | Reason |
|------|---------------------|--------|
| AGB estimation (current data) | Geometry-only RF | Crown area drives AGB; spectral adds noise |
| Species classification | Geometry + Gabor Early Fusion | Shape + texture outperforms colour |
| Carbon mapping | Geometry allometry + MC uncertainty | Carbon = AGB × CF × (1+BGB) |
| Crown delineation | Watershed + SAM hybrid | Speed + boundary quality |
| **Future (NIR + LiDAR)** | **Cross-Attention Fusion** | **Handles genuinely independent modalities** |

---

## 8. Fusion Code

```python
from src.models.fusion.strategies import EarlyFusion, LateFusion, FusionBenchmark
from src.models.fusion.transformer_fusion import benchmark_transformer_fusion

modalities = {
    "geometry":    geom_features,     # (N, 8) crown shape
    "optical":     spectral_features, # (N, 36) VI + Gabor + colour spaces
    "topographic": topo_features,     # (N, 8) SRTM-derived
}

# Classical early fusion (recommended for current data)
early = EarlyFusion()
early.fit(train_mods, y_train)
preds = early.predict(test_mods)

# Transformer fusion (recommended for 3+ genuine modalities)
results = benchmark_transformer_fusion(modalities, y, cv_folds=5, d_model=64, n_epochs=50)

# Automated full benchmark
all_results = FusionBenchmark.run(modalities, y, cv_folds=5)
```

Any future sensor plugs into the `modalities` dict without code changes.
The SensorRegistry and SpectralBank handle all new band-level feature extraction automatically.

---

## 9. References

- Lahat D. et al. (2015) Multimodal data fusion: an overview. Proc. IEEE 103(9):1449-1477.
- Baltrusaitis T. et al. (2019) Multimodal ML: Survey and taxonomy. IEEE TPAMI 41(2):423-443.
- Vaswani A. et al. (2017) Attention is All You Need. NeurIPS 2017.
- Tsai Y.H.H. et al. (2019) Multimodal Transformer for Unaligned Sequences. ACL 2019.
- Jucker T. et al. (2017) Allometric equations for integrating RS data. Global Change Biology.
- Chen T. & Guestrin C. (2016) XGBoost: A Scalable Tree Boosting System. KDD 2016.
- Ke G. et al. (2017) LightGBM: A Highly Efficient Gradient Boosting Decision Tree. NIPS 2017.
