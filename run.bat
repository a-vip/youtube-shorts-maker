@echo off
echo ============================================================
echo      YOUTUBE SHORTS MAKER - AUTOMATED LAUNCHER
echo ============================================================
echo.

:: Navigate to the directory of this batch file
cd /d "%~dp0"

:: 1. Create virtual environment if it doesn't exist
if not exist "venv" (
    echo [Setup] Creating clean Python virtual environment venv...
    python -m venv venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment. 
        echo Please ensure Python 3.10+ is installed and on your PATH.
        echo.
        pause
        exit /b 1
    )
    echo [Setup] Virtual environment created successfully.
    echo.
)

:: 2. Activate virtual environment
echo [Setup] Activating virtual environment...
call venv\Scripts\activate.bat
echo.

:: 3. Install/upgrade dependencies cleanly
echo [Setup] Verifying and installing package dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo [ERROR] Failed to install dependencies.
    echo Please check internet connection or python configuration.
    echo.
    pause
    exit /b 1
)
echo [Setup] All dependencies verified.
echo.

:: 4. Launch the application
echo [Launch] Starting YouTube Shorts Maker desktop app...
echo.
python main.py
if errorlevel 1 (
    echo.
    echo [Error] The application exited with errors.
    pause
)
