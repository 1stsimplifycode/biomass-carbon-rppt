@echo off
REM ============================================================
REM  setup.bat — Environment setup for Biomass Carbon Pipeline
REM ============================================================
echo.
echo ============================================================
echo   BIOMASS AND CARBON STOCK ESTIMATION — SETUP
echo ============================================================
echo.

REM Check Python
python --version 2>nul
if errorlevel 1 (
    echo [ERROR] Python not found. Install Python 3.11+ from python.org
    pause
    exit /b 1
)

echo [1/5] Upgrading pip...
python -m pip install --upgrade pip

echo [2/5] Installing core requirements...
pip install numpy scipy pandas matplotlib seaborn plotly tqdm pyyaml

echo [3/5] Installing geospatial packages...
pip install rasterio geopandas shapely pyproj fiona rtree opencv-python Pillow scikit-image

echo [4/5] Installing deep learning packages...
pip install torch torchvision timm segmentation-models-pytorch ultralytics albumentations

echo [5/5] Installing ML and dashboard packages...
pip install scikit-learn xgboost lightgbm mlflow streamlit plotly folium streamlit-folium
pip install joblib pymupdf h5py pingouin statsmodels pytest

echo.
echo [INFO] Creating output directories...
if not exist "outputs\models" mkdir "outputs\models"
if not exist "outputs\maps" mkdir "outputs\maps"
if not exist "outputs\reports" mkdir "outputs\reports"
if not exist "outputs\figures" mkdir "outputs\figures"
if not exist "experiments\logs" mkdir "experiments\logs"
if not exist "data\raw" mkdir "data\raw"
if not exist "data\samples" mkdir "data\samples"

echo.
echo ============================================================
echo   Setup complete!
echo   Next steps:
echo     1. Run: download_data.bat    (download public datasets)
echo     2. Run: run_pipeline.bat     (run full pipeline)
echo     3. Or:  train_all.bat        (train all models)
echo ============================================================
echo.
pause
