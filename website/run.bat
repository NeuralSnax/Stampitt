@echo off
title CrowdSafe Engine v3.0 - Web Interface
echo.
echo  ====================================
echo    CROWDSAGE ENGINE v3.0
echo    Web Interface Launcher
echo  ====================================
echo.
echo  Starting server on http://localhost:8000
echo  Press Ctrl+C to stop
echo.
cd /d "%~dp0"
python app.py
