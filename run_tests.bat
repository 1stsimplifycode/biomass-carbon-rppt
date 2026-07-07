@echo off
REM ============================================================
REM  run_tests.bat — Run the unit test suite
REM ============================================================
echo.
echo ============================================================
echo   RUNNING UNIT TESTS
echo ============================================================
echo.
python -m pytest tests/ -v --tb=short --cov=src --cov-report=term-missing
echo.
echo Tests complete.
pause
