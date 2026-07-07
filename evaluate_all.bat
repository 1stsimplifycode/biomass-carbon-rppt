@echo off
REM ============================================================
REM  evaluate_all.bat — Run all evaluation scripts
REM ============================================================
echo.
echo ============================================================
echo   RUNNING ALL EVALUATIONS
echo ============================================================
echo.

echo [Phase 7] Carbon estimation with uncertainty...
python scripts/estimate_carbon.py --use_synthetic --n_mc_samples 5000

echo.
echo [Phase 8] Full validation (k-fold CV, ablation, stats)...
python scripts/run_validation.py --use_synthetic --cv 5

echo.
echo ============================================================
echo   All evaluations complete!
echo   Reports saved to outputs/reports/
echo   Figures saved to outputs/figures/
echo ============================================================
pause
