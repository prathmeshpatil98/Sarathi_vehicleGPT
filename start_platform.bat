@echo off
title Sarathi VehicleGPT Startup Manager
echo =====================================================================
echo           Sarathi VehicleGPT Unified Local Startup Manager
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

:: 3. Verify Node/NPM installation
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not found in your system PATH.
    echo Please install Node.js version 18 or higher to compile the React frontend.
    pause
    exit /b 1
)

:: 4. Build React frontend
echo [INFO] Installing React dependencies and compiling static assets...
cd frontend
cmd /c npm install && cmd /c npm run build
if errorlevel 1 (
    echo [ERROR] Failed to compile React frontend static assets.
    cd ..
    pause
    exit /b 1
)
cd ..
echo [SUCCESS] Frontend compilation complete.
echo.

:: 5. Apply database migrations
echo [INFO] Running database schema upgrades via Alembic...
python -m alembic -c backend/alembic.ini upgrade head
if errorlevel 1 (
    echo [WARNING] Alembic migrations reported an error.
    echo Please make sure your database server is running and credentials match.
    choice /M "Do you want to ignore this and try launching anyway?"
    if errorlevel 2 exit /b 1
)
echo [SUCCESS] Database migrations completed.
echo.

:: 6. Start the unified service
echo [INFO] Launching Unified Sarathi Platform on http://127.0.0.1:8000...
echo - UI Web Portal: http://127.0.0.1:8000
echo - Interactive Swagger API Docs: http://127.0.0.1:8000/docs
echo.
set PYTHONPATH=backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
if errorlevel 1 (
    echo [ERROR] Failed to run uvicorn server.
    pause
    exit /b 1
)
