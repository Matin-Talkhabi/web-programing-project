@echo off
chcp 65001 >nul
title Expense Tracker 2.0 - Stopper
color 0C

echo ======================================================================
echo                 Stopping Expense Tracker Services
echo ======================================================================
echo.

echo [*] Closing processes running on port 8000 (Backend)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo [*] Closing processes running on port 3000 (Frontend)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :3000') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo [OK] All Expense Tracker services stopped successfully.
echo.
timeout /t 3 >nul
exit /b 0