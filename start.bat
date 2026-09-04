@echo off
chcp 65001 >nul
title Expense Tracker 2.0 - Launcher
color 0B

echo ======================================================================
echo           Expense Tracker 2.0 - Automated Setup and Launcher
echo ======================================================================
echo.

:: 1. Verify Prerequisites
echo [*] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.9+ from https://www.python.org/
    pause
    exit /b 1
)

echo [*] Checking Node.js and NPM...
node --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo [ERROR] Node.js is not installed or not in PATH!
    echo Please install Node.js 16+ from https://nodejs.org/
    pause
    exit /b 1
)

echo [OK] Prerequisites found.
echo.

:: 2. Setup Backend
echo ======================================================================
echo [1/3] Verifying Backend Environment...
echo ======================================================================
cd /d "%~dp0backend"

if not exist "venv\Scripts\activate.bat" (
    echo [*] Creating virtual environment in backend\venv...
    python -m venv venv
    if errorlevel 1 (
        color 0C
        echo [ERROR] Failed to create virtual environment!
        pause
        exit /b 1
    )
)

echo [*] Activating venv and checking packages...
call venv\Scripts\activate.bat
python -m pip install -r requirements.txt --quiet
cd /d "%~dp0"
echo [OK] Backend environment is ready.
echo.

:: 3. Setup Frontend
echo ======================================================================
echo [2/3] Verifying Frontend Dependencies...
echo ======================================================================
cd /d "%~dp0frontend"

if not exist "node_modules" (
    echo [*] Installing frontend packages...
    call npm install --omit=dev --prefer-offline --no-audit --no-fund --legacy-peer-deps
) else (
    echo [OK] Frontend packages are installed and ready.
)
cd /d "%~dp0"
echo.

:: 4. Launch Servers
echo ======================================================================
echo [3/3] Launching Servers in separate windows...
echo ======================================================================
echo [*] Starting Backend on http://localhost:8000 ...
start "Expense Tracker - Backend" cmd /k "cd /d "%~dp0backend" && call venv\Scripts\activate.bat && python -m uvicorn app.main:app --reload --port 8000"

echo [*] Starting Frontend on http://localhost:3000 ...
start "Expense Tracker - Frontend" cmd /k "cd /d "%~dp0frontend" && npm start"

echo.
echo ======================================================================
echo   SUCCESS! Both servers have been launched.
echo.
echo   - Web UI:       http://localhost:3000
echo   - Backend API:  http://localhost:8000
echo   - Swagger Docs: http://localhost:8000/docs
echo   - Credentials:  admin / admin
echo.
echo   NOTE: React takes about 10-15 seconds to compile on first start.
echo   Your default browser will open automatically once it is ready!
echo ======================================================================
echo.
pause