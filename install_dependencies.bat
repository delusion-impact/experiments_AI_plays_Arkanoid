@echo off
setlocal EnableDelayedExpansion

REM Change to script directory
cd /d "%~dp0"

echo ========================================
echo DEPENDENCY INSTALLATION FOR ARKANOID
echo ========================================
echo.

REM Check for Python
python --version >nul 2>&1
if !ERRORLEVEL! NEQ 0 (
    echo Python not found! Install Python 3.11-3.13
    echo Make sure Python is in PATH
    pause
    exit /b 1
)

echo Using Python:
python --version
echo.

REM [STEP 1] Create .venv if missing
if exist ".venv\Scripts\python.exe" (
    echo Virtual environment .venv already exists
) else (
    echo [STEP 1] Creating virtual environment .venv...
    python -m venv .venv
    if !ERRORLEVEL! NEQ 0 (
        echo Failed to create virtual environment!
        goto error_exit
    )
    echo Virtual environment .venv created.
)

echo.
echo [STEP 2] Activating virtual environment...
call .venv\Scripts\activate.bat
if !ERRORLEVEL! NEQ 0 (
    echo Failed to activate virtual environment!
    goto error_exit
)

echo.
echo [STEP 3] Check/install Poetry in .venv...
.venv\Scripts\python.exe -m poetry --version >nul 2>&1
if !ERRORLEVEL! EQU 0 (
    echo Poetry already installed in .venv
) else (
    echo Installing Poetry in .venv...
    .venv\Scripts\python.exe -m pip install poetry --quiet
    if !ERRORLEVEL! NEQ 0 (
        echo Failed to install Poetry!
        goto error_exit
    )
    echo Poetry installed in .venv.
)

echo.
echo [STEP 4] Configure Poetry to use .venv...
.venv\Scripts\python.exe -m poetry env use .venv\Scripts\python.exe --quiet
if !ERRORLEVEL! NEQ 0 (
    echo Warning: could not set Poetry to use .venv
    echo Continuing...
)

echo.
echo [STEP 5] Updating dependencies with Poetry...
echo    (updating to latest compatible versions)
.venv\Scripts\python.exe -m poetry update --no-root
if !ERRORLEVEL! NEQ 0 (
    echo Warning: could not update dependencies
    echo Trying install from poetry.lock...
    .venv\Scripts\python.exe -m poetry install --no-root
    if !ERRORLEVEL! NEQ 0 (
        echo Failed to install dependencies!
        goto error_exit
    )
) else (
    echo Dependencies updated successfully.
)

echo.
echo [STEP 6] Verifying installation...
.venv\Scripts\python.exe -c "import pygame, numpy, sklearn; print('All dependencies OK!')"
if !ERRORLEVEL! NEQ 0 (
    echo Libraries failed after install!
    goto error_exit
)

echo.
echo ========================================
echo INSTALLATION SUCCESSFUL
echo ========================================
echo.
echo Game is ready to run!
echo.
echo NOTE: .venv activation in this script is only for this run.
echo    To run the game later, activate .venv again or use full path to Python.
echo.
echo HOW TO RUN:
echo.
echo 1. Use run_game.bat (recommended):
echo    run_game.bat
echo.
echo 2. Manual with .venv:
echo    .venv\Scripts\activate.bat
echo    python game\PyGameBall.py
echo.
echo 3. Without activating (full path):
echo    "%~dp0.venv\Scripts\python.exe" "%~dp0game\PyGameBall.py"
echo.
echo Virtual env: .venv\
echo Poetry is installed locally in .venv
echo.
goto success_exit

:error_exit
echo.
echo ========================================
echo INSTALLATION FAILED
echo ========================================
echo.
echo TROUBLESHOOTING:
echo 1. Install Python 3.11-3.13
echo 2. Add Python to PATH
echo 3. Run this script as Administrator
echo 4. Or run manually:
echo    python -m venv .venv
echo    .venv\Scripts\activate.bat
echo    .venv\Scripts\python.exe -m pip install poetry
echo    .venv\Scripts\python.exe -m poetry update --no-root
echo    (or .venv\Scripts\python.exe -m poetry install --no-root)
echo.
pause
exit /b 1

:success_exit
echo Supported features:
echo    - Normal game
echo    - High scores
echo    - Difficulty settings
echo.
pause
exit /b 0
