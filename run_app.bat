@echo off
echo ===================================================
echo   Antigravity Weather Application Launcher
echo ===================================================
echo.

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Python is not found on your system PATH!
    echo Please run the installation helper script first:
    echo powershell -ExecutionPolicy Bypass -File install_python.ps1
    echo.
    pause
    exit /b 1
)

echo Checking and installing dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo.
    echo Warning: Failed to install or verify dependencies.
    echo Continuing anyway, but the application might fail to run...
    echo.
)

echo Launching application...
python main.py
if %errorlevel% neq 0 (
    echo.
    echo Application exited with error code %errorlevel%.
    pause
)
