@echo off
REM ============================================================
REM  run_pipeline.bat — Run the full biomass/carbon pipeline
REM ============================================================
echo.
echo ============================================================
echo   BIOMASS AND CARBON STOCK ESTIMATION — FULL PIPELINE
echo ============================================================
echo.

REM Check if synthetic mode requested
set SYNTHETIC=--use_synthetic
echo Running in SYNTHETIC mode (no real data required)
echo To use real data, edit this file and remove --use_synthetic
echo.

echo [Phase 1] Generating synthetic data...
python scripts/generate_synthetic_data.py --n_images 50 --n_trees 600 --n_per_class 200
echo.

echo [Phase 3] Training vegetation segmentation (U-Net, 10 epochs)...
python scripts/train_vegetation_seg.py --model unet --epochs 10 %SYNTHETIC%
echo.

echo [Phase 6] Training biomass regressors...
python scripts/train_biomass_regressor.py %SYNTHETIC%
echo.

echo [Phase 7] Estimating carbon stocks...
python scripts/estimate_carbon.py %SYNTHETIC% --n_mc_samples 2000
echo.

echo [Phase 8] Running validation...
python scripts/run_validation.py %SYNTHETIC% --cv 3
echo.

echo ============================================================
echo   Pipeline complete!
echo.
echo   Results:
echo     outputs/models/           - Trained models
echo     outputs/maps/             - Carbon density maps
echo     outputs/reports/          - JSON metric reports
echo     outputs/figures/          - Plots and visualizations
echo.
echo   Launch dashboard:
echo     streamlit run src/visualization/dashboard.py
echo ============================================================
pause
