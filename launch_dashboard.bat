@echo off
REM ============================================================
REM  launch_dashboard.bat — Start the Streamlit visualization dashboard
REM ============================================================
echo.
echo ============================================================
echo   LAUNCHING BIOMASS CARBON DASHBOARD
echo ============================================================
echo.
echo Starting Streamlit server...
echo Open your browser at: http://localhost:8501
echo Press Ctrl+C to stop.
echo.
streamlit run src/visualization/dashboard.py --server.port 8501
pause
