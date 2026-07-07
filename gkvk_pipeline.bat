@echo off
REM ================================================================
REM  GKVK Bengaluru — Real-Data Biomass & Carbon Pipeline
REM
REM  Usage:
REM    gkvk_pipeline.bat demo esri        <- 1km x 1km demo (recommended first run)
REM    gkvk_pipeline.bat full esri        <- Full campus (4km x 4km, ~2100 tiles)
REM    gkvk_pipeline.bat demo sentinel2   <- Sentinel-2 (needs Copernicus account)
REM
REM  Arguments:
REM    %1 = area   : demo | full   (default: demo)
REM    %2 = source : esri | sentinel2 | bhuvan   (default: esri)
REM    %3 = zoom   : tile zoom level (default: 19 = ~0.30m/px)
REM ================================================================

setlocal

set AREA=%1
set SOURCE=%2
set ZOOM=%3

if "%AREA%"==""   set AREA=demo
if "%SOURCE%"=""  set SOURCE=esri
if "%ZOOM%"==""   set ZOOM=19

echo.
echo ================================================================
echo  GKVK Bengaluru Carbon Pipeline
echo  Area: %AREA%   Source: %SOURCE%   Zoom: %ZOOM%
echo ================================================================

cd /d "%~dp0"

echo [1/1] Running full pipeline...
python scripts\gkvk_full_pipeline.py ^
    --area %AREA% ^
    --source %SOURCE% ^
    --zoom %ZOOM%

if errorlevel 1 (
    echo.
    echo [ERROR] Pipeline failed. Check logs above.
    pause
    exit /b 1
)

echo.
echo ================================================================
echo  All done!  Open these outputs:
echo    outputs\gkvk\reports\gkvk_isprs_report.json      (crown/AGB/carbon summary)
echo    outputs\gkvk\reports\leakage_diagnostics_rf.json (manuscript Table II, RF)
echo    outputs\gkvk\reports\leakage_diagnostics_ridge.json (manuscript Table II, Ridge)
echo    outputs\paper_figures\                            (manuscript figures)
echo    See REPRODUCE.md for what each output corresponds to in the manuscript.
echo ================================================================
pause
endlocal
