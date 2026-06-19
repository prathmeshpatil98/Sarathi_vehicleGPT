@echo off
title Sarathi VehicleGPT Startup Manager
echo =====================================================================
echo           Sarathi VehicleGPT Local Startup Manager
echo =====================================================================
echo.

:: 1. Environment configuration check
if not exist ".env" (
    echo [INFO] .env file not found. Copying from .env.example...
    copy .env.example .env
    if errorlevel 1 (
        echo [ERROR] Failed to copy .env.example to .env. Please check permissions.
        pause
        exit /b 1
    )
    echo [SUCCESS] Created .env configuration file.
) else (
    echo [INFO] Found existing .env configuration.
)
echo.

:: 2. Verify Python installation
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not found in your system PATH.
    echo Please make sure Python 3.10+ is installed and configured in PATH variables.
    pause
    exit /b 1
)

:: 3. Apply database migrations
echo [INFO] Running database schema upgrades via Alembic...
python -m alembic -c backend/alembic.ini upgrade head
if errorlevel 1 (
    echo [WARNING] Alembic migrations reported an error.
    echo Please make sure your database server is running and credentials match.
    choice /M "Do you want to ignore this and try launching services anyway?"
    if errorlevel 2 exit /b 1
)
echo [SUCCESS] Database migrations completed.
echo.

:: 4. Start FastAPI backend service
echo [INFO] Launching FastAPI Backend on http://127.0.0.1:8000...
start "Sarathi Backend (FastAPI)" /D backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
if errorlevel 1 (
    echo [ERROR] Failed to launch backend service.
    pause
    exit /b 1
)
echo [SUCCESS] Backend service spawned in a new window.
echo.

:: 5. Start Streamlit frontend service
echo [INFO] Launching Streamlit Frontend on http://localhost:8501...
start "Sarathi Frontend (Streamlit)" streamlit run frontend/app.py --server.port 8501
if errorlevel 1 (
    echo [ERROR] Failed to launch Streamlit frontend.
    pause
    exit /b 1
)
echo [SUCCESS] Frontend service spawned in a new window.
echo.

echo =====================================================================
echo [SUCCESS] Sarathi VehicleGPT Services successfully initialized!
echo - Backend API Docs: http://127.0.0.1:8000/docs
echo - Streamlit UI Portal: http://localhost:8501
echo =====================================================================
echo.
pause
