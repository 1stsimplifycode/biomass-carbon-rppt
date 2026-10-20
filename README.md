<div align="center"><img src="https://raw.githubusercontent.com/1stsimplifycode/1stsimplifycode/main/assets/universal-project-3d.svg" width="100%" alt="Animated isometric engineering project" /></div>

[← Portfolio](https://github.com/1stsimplifycode) · [Domains](https://github.com/1stsimplifycode/1stsimplifycode/blob/main/docs/PROJECT_DIRECTORY.md)

# Satellite-Based Biomass and Carbon Stock Estimation from 1 m Imagery

An end-to-end deep learning pipeline converting very-high-resolution (VHR, ≈1 m) satellite imagery
into individual tree biomass and carbon stock estimates — **without requiring LiDAR**.

## Overview

This project implements an 8-month research roadmap that integrates:
- Vegetation segmentation (U-Net, DeepLabV3+)
- Individual tree crown delineation (YOLOv8, RT-DETR, Mask R-CNN)
- Tree species classification (ResNet-50, EfficientNet-B3, ViT/DeiT)
- Crown metric extraction + spectral vegetation indices
- Biomass regression (Random Forest, XGBoost, LightGBM)
- Carbon stock estimation with Monte Carlo uncertainty (IPCC 2006)
- Interactive visualization dashboard (Streamlit)

## Manuscript reproduction (start here if you want the paper's real results)

`MANUSCRIPT_DRAFT.md` ("A Diagnostic Framework for Allometric Leakage...", target:
iForest — Biogeosciences and Forestry) is evaluated entirely on the **real** GKVK
Bengaluru dataset described below, not the synthetic smoke test in "Quick Start."
**See [`REPRODUCE.md`](REPRODUCE.md) for the exact, tested command sequence** that
regenerates every table and figure in the manuscript — it is the authoritative
reproduction path for this repository. `LICENSE` (MIT) and `requirements-lock.txt`
(exact pinned versions) are also at the repository root.

## Quick Start (synthetic-data pipeline smoke test — NOT the manuscript's evidence)

The rest of this README documents a broader, generic 8-phase pipeline skeleton
(segmentation → detection → species classification → biomass → carbon, trained on
synthetic data by default) that predates and is unrelated to the RPPT manuscript
above. It is useful as an orchestration/capability smoke test but does not produce
any number cited in `MANUSCRIPT_DRAFT.md`.

### 1. Setup
```bat
setup.bat
```
Or manually:
```bash
pip install -r requirements.txt
```

### 2. Generate synthetic data (no real data needed)
```bat
download_data.bat     # choose option 5 for synthetic
```
Or:
```bash
python scripts/generate_synthetic_data.py --n_images 100 --n_trees 800
```

### 3. Run full pipeline
```bat
run_pipeline.bat
```
Or:
```bash
python scripts/run_full_pipeline.py --use_synthetic
```

### 4. Launch dashboard
```bat
launch_dashboard.bat
```
Or:
```bash
streamlit run src/visualization/dashboard.py
```

### 5. Run tests
```bat
run_tests.bat
```
Or:
```bash
python -m pytest tests/ -v
```

## Repository Structure

```
biomass_carbon_estimation/
├── configs/                    # YAML configs for each phase
│   ├── base_config.yaml
│   ├── vegetation_seg.yaml
│   ├── crown_detection.yaml
│   ├── species_classification.yaml
│   ├── biomass_regression.yaml
│   └── carbon_estimation.yaml
├── data/
│   ├── raw/                    # Downloaded raw datasets
│   ├── processed/              # Preprocessed tiles, masks, annotations
│   └── samples/                # Synthetic data for testing
├── src/
│   ├── data/                   # Preprocessing, indices, PyTorch datasets
│   ├── models/
│   │   ├── segmentation/       # U-Net, DeepLabV3+
│   │   ├── detection/          # YOLOv8, RT-DETR, Mask R-CNN
│   │   ├── classification/     # ResNet-50, EfficientNet-B3, ViT
│   │   └── regression/         # RF, XGBoost, LightGBM
│   ├── features/               # Crown metric + spectral feature extraction
│   ├── carbon/                 # IPCC conversion, Monte Carlo uncertainty
│   ├── evaluation/             # Metrics, ablation, statistical tests
│   ├── visualization/          # Streamlit dashboard, plots
│   └── utils/                  # Geo utilities, logging, I/O
├── scripts/
│   ├── download_datasets.py    # Public dataset downloader
│   ├── generate_synthetic_data.py
│   ├── train_vegetation_seg.py
│   ├── train_crown_detection.py
│   ├── train_species_classifier.py
│   ├── train_biomass_regressor.py
│   ├── estimate_carbon.py
│   ├── run_validation.py
│   └── run_full_pipeline.py
├── notebooks/                  # Jupyter notebooks (one per month)
├── tests/                      # Unit tests
├── outputs/                    # Models, maps, reports, figures
├── setup.bat                   # Windows: setup environment
├── run_pipeline.bat            # Windows: run full pipeline
├── train_all.bat               # Windows: train all models
├── evaluate_all.bat            # Windows: run all evaluations
├── download_data.bat           # Windows: dataset downloader
├── launch_dashboard.bat        # Windows: start Streamlit dashboard
├── run_tests.bat               # Windows: run pytest
├── requirements.txt
├── environment.yml
└── archive/                    # Superseded documents and internal process records
```

## Pipeline Phases

| Phase | Month | Method | Key Output |
|-------|-------|--------|-----------|
| 1 | 1 | Literature Review | Gap analysis, hypotheses |
| 2 | 2 | Data Acquisition | Georeferenced dataset |
| 3 | 3 | U-Net / DeepLabV3+ | Vegetation masks (IoU target: >0.85) |
| 4 | 4 | YOLOv8 / RT-DETR / Mask R-CNN | Crown polygons (mAP@50 target: >0.75) |
| 5 | 5 | ResNet-50 / EfficientNet / ViT | Species maps (F1 target: >0.80) |
| 6 | 6 | RF / XGBoost / LightGBM | Biomass predictions (R² target: >0.75) |
| 7 | 7 | IPCC CF + Monte Carlo | Carbon stock map + 95% CI |
| 8 | 8 | k-fold CV, ablation, t-tests | Validated benchmarks |

## Datasets (Public, Open Access)

| Dataset | Description | License |
|---------|-------------|---------|
| [ReforesTree](https://zenodo.org/record/6813783) | 750 drone RGB images, AGB labels | CC BY 4.0 |
| [TreeSatAI](https://zenodo.org/record/6780578) | 15 species, 50cm aerial | CC BY 4.0 |
| [NEON AOP](https://data.neonscience.org) | 1m airborne + tree inventory | Open |
| [GEDI L4A](https://earthdata.nasa.gov) | Global biomass (reference) | Open |

## Key Technical Decisions

1. **No LiDAR**: Uses crown-area allometrics (Jucker 2017) instead of tree height
2. **Species-aware modeling**: Separate allometric equations per species
3. **Monte Carlo uncertainty**: Propagates biomass model error + allometric uncertainty + CF variability
4. **Carbon conversion**: IPCC 2006 Tier 1 (CF=0.47 tropical broadleaf, BGB ratio=0.26)
5. **Models first, data second**: Synthetic data generator lets the pipeline run before real data arrives

## Citing

If you use this pipeline in your research, please cite the relevant methods papers
(Jucker 2017, IPCC 2006, and the detection/segmentation architectures used).

## License

MIT License
