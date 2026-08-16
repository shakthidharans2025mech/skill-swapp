@echo off
title SkillSwap Full-Stack App
echo ====================================================
echo             Starting SkillSwap App
echo ====================================================
echo.
cd /d "%~dp0backend"

if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
)

echo Starting Backend and Frontend unified server...
echo.
echo   - Web Application: http://localhost:8000
echo   - Interactive API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop the application.
echo.

if exist venv\Scripts\python.exe (
    venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
) else (
    python -m uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
)
pause
