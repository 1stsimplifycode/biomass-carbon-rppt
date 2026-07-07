@echo off
REM ============================================================
REM  download_data.bat — Download public datasets
REM ============================================================
echo.
echo ============================================================
echo   DATASET DOWNLOAD
echo ============================================================
echo.
echo Available datasets:
echo   1. ReforesTree  (Zenodo - 750 drone images, biomass labels)
echo   2. TreeSatAI    (Zenodo - 15 species aerial images)
echo   3. GEDI L4A     (NASA - global biomass reference)
echo   4. NEON AOP     (NEON - 1m airborne imagery + inventory)
echo   5. Generate synthetic data (no download required)
echo.

set /p CHOICE="Enter choice (1-5 or 'all'): "

if "%CHOICE%"=="1" (
    python scripts/download_datasets.py --dataset refores_tree
) else if "%CHOICE%"=="2" (
    python scripts/download_datasets.py --dataset treesatai
) else if "%CHOICE%"=="3" (
    python scripts/download_datasets.py --dataset gedi
) else if "%CHOICE%"=="4" (
    python scripts/download_datasets.py --dataset neon
) else if "%CHOICE%"=="5" (
    echo Generating synthetic data for testing...
    python scripts/generate_synthetic_data.py --n_images 100 --n_trees 800 --n_per_class 300
    echo.
    echo Synthetic data generated in data/samples/
) else if "%CHOICE%"=="all" (
    python scripts/download_datasets.py --dataset all
) else (
    echo Invalid choice. Running info mode...
    python scripts/download_datasets.py --dataset info
)

echo.
echo Done. Check data/ directory for downloaded files.
pause
