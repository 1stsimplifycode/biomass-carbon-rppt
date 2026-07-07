@echo off
REM ============================================================
REM  train_all.bat — Train all models in sequence
REM ============================================================
echo.
echo ============================================================
echo   TRAINING ALL MODELS
echo ============================================================
echo.

echo Generating synthetic data...
python scripts/generate_synthetic_data.py --n_images 100 --n_trees 800 --n_per_class 300

echo.
echo [Phase 3a] U-Net Vegetation Segmentation...
python scripts/train_vegetation_seg.py --model unet --epochs 20 --use_synthetic

echo.
echo [Phase 3b] DeepLabV3+ Vegetation Segmentation...
python scripts/train_vegetation_seg.py --model deeplabv3plus --epochs 20 --use_synthetic

echo.
echo [Phase 4] Crown Detection (YOLOv8)...
python scripts/train_crown_detection.py --model yolo --epochs 30 --use_synthetic

echo.
echo [Phase 5] Species Classification (all models)...
python scripts/train_species_classifier.py --model all --epochs 20 --use_synthetic

echo.
echo [Phase 6] Biomass Regression (all models)...
python scripts/train_biomass_regressor.py --use_synthetic

echo.
echo All training complete! See outputs/models/ for saved weights.
pause
