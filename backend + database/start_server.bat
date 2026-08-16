@echo off
echo ============================================
echo       SkillSwap Server Startup
echo ============================================
echo.

REM Activate virtual environment
echo [1/2] Activating Python virtual environment...
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo [NOTE] Virtual environment not found in venv\, running with system python...
)

echo.
echo [2/2] Starting SkillSwap FastAPI Server...
echo.
echo  ============================================
echo   Web App URL:   http://localhost:8000
echo   API Docs:      http://localhost:8000/docs
echo  ============================================
echo.
echo  Press Ctrl+C to stop the server.
echo.

if exist venv\Scripts\python.exe (
    venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
) else (
    python -m uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
)
