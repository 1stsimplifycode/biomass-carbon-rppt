# TODO.md — Biomass & Carbon Estimation Project

Last updated: 2026-06-21

## Legend
- [x] Complete
- [~] In progress
- [ ] Pending

---

## Phase 1 — Problem Formulation & Literature Survey
- [x] Read and analyze the 8-month research roadmap PDF
- [x] Write PROJECT_PLAN.md
- [x] Initialize repository structure
- [x] Write TODO.md and RESEARCH_LOG.md
- [x] Write requirements.txt and environment.yml
- [x] Write .gitignore
- [ ] Populate literature review notebook (01_literature_review_summary.ipynb)
- [ ] Generate SOTA comparison table

## Phase 2 — Dataset Construction
- [x] Write dataset download scripts (scripts/download_datasets.py)
- [x] Write data preprocessing pipeline (src/data/preprocessing.py)
- [x] Write NDVI/EVI index computation (src/data/indices.py)
- [x] Write annotation utilities (src/data/annotation.py)
- [x] Write PyTorch Dataset classes (src/data/dataset.py)
- [x] Write synthetic data generator (scripts/generate_synthetic_data.py)
- [ ] Download NEON AOP data
- [ ] Download ReforesTree dataset
- [ ] Download TreeSatAI dataset
- [ ] Run data preparation pipeline
- [ ] Verify train/val/test splits

## Phase 3 — Vegetation Segmentation
- [x] Implement U-Net (src/models/segmentation/unet.py)
- [x] Implement DeepLabV3+ (src/models/segmentation/deeplabv3plus.py)
- [x] Write training script (scripts/train_vegetation_seg.py)
- [x] Write segmentation config (configs/vegetation_seg.yaml)
- [ ] Train U-Net on real data
- [ ] Train DeepLabV3+ on real data
- [ ] Compare IoU/Dice scores
- [ ] Generate vegetation masks for study region

## Phase 4 — Crown Delineation
- [x] Implement YOLOv8 trainer (src/models/detection/yolo_trainer.py)
- [x] Implement RT-DETR trainer (src/models/detection/rtdetr_trainer.py)
- [x] Implement Mask R-CNN trainer (src/models/detection/maskrcnn_trainer.py)
- [x] Write training script (scripts/train_crown_detection.py)
- [x] Write detection config (configs/crown_detection.yaml)
- [ ] Train YOLOv8 on crown annotations
- [ ] Train RT-DETR on crown annotations
- [ ] Train Mask R-CNN on crown annotations
- [ ] Compare mAP scores
- [ ] Extract crown polygon layer

## Phase 5 — Species Classification
- [x] Implement ResNet-50 classifier (src/models/classification/resnet.py)
- [x] Implement EfficientNet-B3 (src/models/classification/efficientnet.py)
- [x] Implement ViT-B/16 (src/models/classification/vit.py)
- [x] Write training script (scripts/train_species_classifier.py)
- [x] Write classification config (configs/species_classification.yaml)
- [ ] Train ResNet-50 on species patches
- [ ] Train EfficientNet-B3 on species patches
- [ ] Train ViT on species patches
- [ ] Compare F1 scores
- [ ] Generate species distribution map

## Phase 6 — Crown Metrics & Biomass Modeling
- [x] Implement crown metric extractor (src/features/crown_metrics.py)
- [x] Implement spectral features (src/features/spectral_features.py)
- [x] Implement Random Forest regressor (src/models/regression/random_forest.py)
- [x] Implement XGBoost regressor (src/models/regression/xgboost_model.py)
- [x] Implement LightGBM regressor (src/models/regression/lightgbm_model.py)
- [x] Write training script (scripts/train_biomass_regressor.py)
- [ ] Train and compare all regressors
- [ ] Generate feature importance plots
- [ ] Compare species-specific vs general models

## Phase 7 — Carbon Stock Estimation
- [x] Implement biomass-to-carbon conversion (src/carbon/conversion.py)
- [x] Implement Monte Carlo uncertainty (src/carbon/uncertainty.py)
- [x] Implement spatial aggregation (src/carbon/aggregation.py)
- [x] Write carbon estimation script (scripts/estimate_carbon.py)
- [ ] Generate tree-level carbon estimates
- [ ] Create carbon stock map (GeoTIFF)
- [ ] Run uncertainty analysis
- [ ] Validate against GEDI/literature

## Phase 8 — Validation & Manuscript
- [x] Implement evaluation metrics (src/evaluation/metrics.py)
- [x] Implement ablation study runner (src/evaluation/ablation.py)
- [x] Implement statistical tests (src/evaluation/statistical_tests.py)
- [x] Write validation script (scripts/run_validation.py)
- [ ] Run k-fold cross-validation for all models
- [ ] Conduct ablation studies
- [ ] Run statistical significance tests
- [ ] Create all figures and tables
- [ ] Draft manuscript

## Infrastructure
- [x] setup.bat — environment setup
- [x] run_pipeline.bat — full pipeline runner
- [x] download_data.bat — dataset download
- [x] train_all.bat — train all models
- [x] evaluate_all.bat — run all evaluations
- [x] Streamlit dashboard (src/visualization/dashboard.py)
- [x] Unit tests (tests/)
- [ ] CI/CD configuration
- [ ] Docker container
