# PROJECT_PLAN.md
# Satellite-Based Biomass and Carbon Stock Estimation from 1 m Imagery

## Overview
End-to-end pipeline converting very-high-resolution (VHR, ≈1 m) satellite imagery into
individual tree biomass and carbon stock estimates using deep learning, remote sensing, and
allometric modeling — without requiring LiDAR.

---

## Milestones & Timeline

| Phase | Month | Title | Status |
|-------|-------|-------|--------|
| 1 | 1 | Problem Formulation & Literature Survey | [ ] |
| 2 | 2 | Dataset Construction | [ ] |
| 3 | 3 | Vegetation & Tree Cover Detection | [ ] |
| 4 | 4 | Individual Tree Crown Delineation | [ ] |
| 5 | 5 | Species Classification | [ ] |
| 6 | 6 | Crown Metric Extraction & Biomass Modeling | [ ] |
| 7 | 7 | Carbon Stock Estimation | [ ] |
| 8 | 8 | Validation & Manuscript Preparation | [ ] |

---

## Phase Details

### Phase 1 — Problem Formulation & Literature Survey
**Goal:** Establish research context, identify gaps, refine objectives.

**Deliverables:**
- Literature review draft (biomass estimation, allometry, DL in forestry)
- Research gap analysis
- SOTA comparison table
- Problem statement & hypotheses

**Key References:**
- IPCC carbon accounting (carbon fraction ~0.5)
- CNN crown detection accuracy >90% (U-Net, Mask R-CNN)
- NDVI/EVI vegetation indices
- Allometric equations (crown area → biomass)

---

### Phase 2 — Dataset Construction
**Goal:** Assemble and prepare imagery and reference data.

**Target Datasets (Public):**
| Dataset | Description | Access |
|---------|-------------|--------|
| NEON AOP | 1 m airborne RGB+hyperspectral, tree inventory | neonscience.org |
| ReforesTree | 750 RGB drone images, 5 species, biomass labels | Zenodo |
| TreeSatAI | 50 cm aerial images, 15 tree species | Zenodo |
| ForestNet | Landsat + field plots | GitHub |
| GEDI L4A | Global biomass estimates (reference) | EarthData |
| Sentinel-2 | 10 m multispectral for NDVI context | Copernicus |

**Deliverables:**
- Dataset v1: georeferenced images, NDVI/EVI layers, vegetation masks
- Metadata repository
- Data dictionary & annotation handbook
- Train/Val/Test splits (70/15/15)

---

### Phase 3 — Vegetation & Tree Cover Detection
**Research Question:** Can we accurately extract vegetated regions from 1 m imagery?

**Models:**
| Model | Architecture | Loss |
|-------|-------------|------|
| U-Net | Encoder-Decoder + skip connections | BCE + Dice |
| DeepLabV3+ | Atrous convolution + ASPP | CrossEntropy |

**Metrics:** IoU, Dice coefficient, Precision, Recall, F1

**Target:** IoU > 0.85 on vegetation segmentation

---

### Phase 4 — Individual Tree Crown Delineation
**Research Question:** Can we detect individual tree crowns from canopy imagery?

**Models:**
| Model | Type | Backbone |
|-------|------|---------|
| YOLOv8 | One-stage detector | CSPDarknet |
| RT-DETR | Transformer detector | ResNet50 |
| Mask R-CNN | Two-stage instance seg | ResNet50-FPN |

**Metrics:** mAP@50, mAP@50:95, IoU per instance

**Target:** mAP@50 > 0.75 on crown detection

---

### Phase 5 — Species Classification
**Research Question:** Can we distinguish palm and mango trees at 1 m resolution?

**Models:**
| Model | Architecture | Params |
|-------|-------------|--------|
| ResNet-50 | CNN | 25M |
| EfficientNet-B3 | CNN + Compound Scaling | 12M |
| ViT-B/16 | Vision Transformer | 86M |

**Metrics:** Accuracy, F1 (macro), Per-class precision/recall, Confusion matrix

**Target:** F1 > 0.80 per species class

---

### Phase 6 — Crown Metric Extraction & Biomass Modeling
**Research Question:** Can crown characteristics predict biomass?

**Crown Features:**
- Geometric: area, diameter, perimeter, circularity, compactness
- Spectral: mean/std NDVI, mean/std EVI, canopy density
- Species label

**Regression Models:**
| Model | Type |
|-------|------|
| Random Forest | Ensemble |
| XGBoost | Gradient Boosting |
| LightGBM | Gradient Boosting |
| Neural Regressor | MLP |

**Metrics:** RMSE, MAE, R², MAPE

**Target:** R² > 0.75, RMSE < 30% of mean biomass

---

### Phase 7 — Carbon Stock Estimation
**Research Question:** Can biomass predictions be converted into reliable carbon estimates?

**IPCC Conversion:**
- Carbon fraction: 0.47–0.50 (IPCC Tier 1 default)
- Below-ground biomass ratio: 0.26 (root-to-shoot)
- Total Carbon = AGB × CF + BGB × CF

**Uncertainty Method:** Monte Carlo simulation (N=10,000 samples)

**Deliverables:**
- Carbon stock map (spatial GeoTIFF)
- Carbon estimation report
- Uncertainty bounds (95% CI)
- Validation against GEDI/literature

---

### Phase 8 — Validation & Manuscript Preparation
**Goal:** Final evaluation, documentation, dissemination.

**Validation Methods:**
- 5-fold cross-validation
- Ablation studies
- Statistical significance tests (paired t-test, Wilcoxon)
- Species-aware vs. agnostic comparison

**Manuscript Target:** Remote Sensing of Environment / IEEE TGRS / ISPRS

---

## Evaluation Metrics Summary

| Task | Primary Metric | Secondary Metrics |
|------|---------------|-------------------|
| Vegetation Seg | IoU | Dice, Recall, Precision |
| Crown Detection | mAP@50 | mAP@50:95, F1 |
| Species Class | F1 macro | Accuracy, Per-class F1 |
| Biomass Reg | R² | RMSE, MAE, MAPE |
| Carbon Est | Bias % | RMSE, 95% CI width |

---

## Repository Structure

```
biomass_carbon_estimation/
├── configs/                    # YAML config files per phase
├── data/                       # Raw, processed, sample data
├── src/                        # Core source modules
│   ├── data/                   # Data pipeline
│   ├── models/                 # Model implementations
│   │   ├── segmentation/       # U-Net, DeepLabV3+
│   │   ├── detection/          # YOLO, RT-DETR, Mask R-CNN
│   │   ├── classification/     # ResNet, EfficientNet, ViT
│   │   └── regression/         # RF, XGBoost, LightGBM
│   ├── features/               # Crown metric extraction
│   ├── carbon/                 # Carbon conversion & uncertainty
│   ├── evaluation/             # Metrics, ablation, stats tests
│   ├── visualization/          # Dashboard & plotting
│   └── utils/                  # Geo, IO, logging utilities
├── scripts/                    # CLI entry points
├── notebooks/                  # One notebook per month
├── experiments/                # Config + logs per run
├── outputs/                    # Models, maps, reports, figures
├── tests/                      # Unit tests
├── *.bat                       # Windows batch scripts
└── requirements.txt
```

---

## Key Assumptions & Research Gaps Addressed

| Gap | Our Solution |
|-----|-------------|
| No uncertainty quantification | Monte Carlo error propagation |
| Limited species-specific models | Species-aware biomass regressor |
| Dependence on LiDAR for height | Allometric crown-area equations |
| No end-to-end pipeline | Unified `run_full_pipeline.py` |
| Rare multi-species RS models | Palm + Mango + Other classification |
