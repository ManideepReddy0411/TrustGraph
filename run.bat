@echo off
title Trust Graph Dashboard Launcher
echo ==========================================================
echo        TRUST GRAPH FRAUD DETECTION ENGINE
echo                    AI BUILD 2026
echo ==========================================================
echo.
echo [1/3] Initializing SQLite database schema...
py -m backend.database

echo [2/3] Seeding e-commerce simulation data...
py -m backend.simulation

echo [3/3] Running Graph Anomaly Engine risk assessment...
py -m backend.anomaly_detector

echo.
echo ==========================================================
echo Launching local FastAPI & Dashboard Web Server...
echo Open your web browser at: http://localhost:8000
echo ==========================================================
echo.
py -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
pause
