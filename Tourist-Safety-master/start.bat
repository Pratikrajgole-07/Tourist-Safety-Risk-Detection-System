@echo off
title Smart Tourist Safety System

cd /d "%~dp0backend"

echo ==========================================
echo   SMART TOURIST SAFETY SYSTEM
echo ==========================================
echo.
echo Starting local server...
echo.

start "" http://127.0.0.1:8000/login.html

python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000

pause