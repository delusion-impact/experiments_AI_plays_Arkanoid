@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

REM Change to script directory
cd /d "%~dp0"

echo ========================================
echo УСТАНОВКА ЗАВИСИМОСТЕЙ ARKANOID
echo ========================================
echo.

REM Check for .venv first (local virtual environment)
if exist ".venv\Scripts\python.exe" (
    set "PY_CMD=.venv\Scripts\python.exe"
    echo Используется Python из .venv:
    .venv\Scripts\python.exe --version
) else (
    REM Check for Python using py launcher
    py --version >nul 2>&1
    if %ERRORLEVEL% NEQ 0 (
        python --version >nul 2>&1
        if %ERRORLEVEL% NEQ 0 (
            echo Python не найден! Установите Python 3.11-3.14
            echo Убедитесь, что Python добавлен в PATH
            pause
            exit /b 1
        ) else (
            set "PY_CMD=python"
        )
    ) else (
        set "PY_CMD=py"
    )
    echo Используется системный Python:
    %PY_CMD% --version
)

REM Get full path to Python executable
for /f "delims=" %%i in ('%PY_CMD% -c "import sys; print(sys.executable)"') do set "PYTHON_PATH=%%i"
echo Python path: !PYTHON_PATH!
echo.

echo [STEP 1] Upgrading pip...
%PY_CMD% -m pip install --upgrade pip --quiet 2>nul
echo pip up to date.

echo.
echo [STEP 2] Installing pygame-ce (better Windows support)...
%PY_CMD% -m pip install pygame-ce --quiet 2>nul
if !ERRORLEVEL! NEQ 0 (
    %PY_CMD% -m pip install pygame --quiet
    if !ERRORLEVEL! NEQ 0 (
        echo Failed to install pygame!
        goto error_exit
    )
)
echo pygame installed.

echo.
echo [STEP 3] Installing numpy and pillow...
%PY_CMD% -m pip install numpy pillow --quiet
if !ERRORLEVEL! NEQ 0 (
    echo Failed to install numpy or pillow!
    goto error_exit
)
echo numpy and pillow installed.

echo.
echo [STEP 4] Installing scikit-learn (optional, for AI learning)...
%PY_CMD% -m pip install scikit-learn --quiet 2>nul
if !ERRORLEVEL! EQU 0 (
    echo scikit-learn installed.
) else (
    echo scikit-learn not installed (optional for basic gameplay)
)

echo.
echo [STEP 5] Verifying installation...
%PY_CMD% -c "import pygame; print('pygame OK!')" 2>nul
if !ERRORLEVEL! NEQ 0 (
    echo pygame verification failed!
    goto error_exit
)
%PY_CMD% -c "import numpy; print('numpy OK!')" 2>nul
if !ERRORLEVEL! NEQ 0 (
    echo numpy verification failed!
    goto error_exit
)
%PY_CMD% -c "import PIL; print('pillow OK!')" 2>nul
if !ERRORLEVEL! NEQ 0 (
    echo pillow verification failed!
    goto error_exit
)
%PY_CMD% -c "import sklearn; print('scikit-learn OK!')" 2>nul
if !ERRORLEVEL! NEQ 0 (
    echo scikit-learn not available (optional for AI)
)

echo.
echo ========================================
echo УСТАНОВКА ЗАВЕРШЕНА УСПЕШНО
echo ========================================
echo.
echo Игра готова к запуску!
echo.
echo КАК ЗАПУСТИТЬ:
echo    !PYTHON_PATH! game\PyGameBall.py
echo.
echo Или с помощью Python launcher:
echo    py -3 game\PyGameBall.py
echo.
echo Или через скрипт:
echo    .venv\Scripts\activate ^&^& python game\PyGameBall.py
echo.
pause
exit /b 0

:error_exit
echo.
echo ========================================
echo УСТАНОВКА НЕ УДАЛАСЬ
echo ========================================
echo.
echo РЕШЕНИЕ ПРОБЛЕМ:
echo 1. Установите Python 3.11-3.14
echo 2. Добавьте Python в PATH
echo 3. Запустите скрипт от имени Администратора
echo 4. Или установите вручную:
echo    py -m pip install --upgrade pip
echo    py -m pip install pygame-ce numpy pillow scikit-learn
echo.
pause
exit /b 1
