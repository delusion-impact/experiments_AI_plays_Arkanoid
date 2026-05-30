@echo off
REM Скрипт для сборки exe файла игры Arkanoid
REM Использование: build_exe.bat

REM Устанавливаем кодировку UTF-8 для корректного отображения русских символов
chcp 65001 >nul 2>&1

REM Переходим в корневую директорию проекта
cd /d "%~dp0.."

echo ========================================
echo Сборка Arkanoid в EXE файл
echo ========================================
echo.

REM Проверка наличия PyInstaller
python -m pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [ШАГ 0/4] Установка PyInstaller...
    python -m pip install pyinstaller
    if errorlevel 1 (
        echo [ОШИБКА] Не удалось установить PyInstaller
        pause
        exit /b 1
    )
)

echo.
echo [ШАГ 1/4] Очистка предыдущих сборок...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
echo Готово!

REM Проверка наличия spec-файла
if not exist Arkanoid.spec (
    echo.
    echo [ШАГ 2/4] Создание spec-файла Arkanoid.spec...
    
    python -m PyInstaller ^
        --name Arkanoid ^
        --onefile ^
        --windowed ^
        --add-data ".resources;.resources" ^
        --add-data "ai;ai" ^
        --add-data "game/settings.json;." ^
        --hidden-import pygame ^
        --hidden-import numpy ^
        --hidden-import sklearn ^
        --hidden-import sklearn.cluster ^
        --hidden-import sklearn.ensemble ^
        --hidden-import sklearn.model_selection ^
        --hidden-import sklearn.metrics ^
        --hidden-import PIL ^
        --hidden-import pyglet ^
        --hidden-import ai.trajectory.trajectory_prediction ^
        --hidden-import ai.trajectory.ball_simulation ^
        --hidden-import ai.trajectory.trajectory_cache ^
        --hidden-import ai.trajectory.trajectory_evaluation ^
        --hidden-import ai.learning.learning_core ^
        --hidden-import ai.performance.logging_core ^
        --hidden-import ai.performance.logging_analytics ^
        --hidden-import ai.metrics.reaction_metrics ^
        --hidden-import ai.metrics.performance_metrics ^
        --hidden-import ai.positioning.position_optimizer ^
        --hidden-import ai.strategy.zone_handler ^
        --hidden-import ai.targeting.target_selector ^
        --hidden-import ai.targeting.position_calculator ^
        game\PyGameBall.py

    if errorlevel 1 (
        echo.
        echo [ОШИБКА] Не удалось создать spec-файл!
        pause
        exit /b 1
    )
    
    REM Очищаем build и dist после создания spec (PyInstaller создаёт их автоматически)
    if exist build rmdir /s /q build
    if exist dist rmdir /s /q dist
    
    echo Spec-файл создан: Arkanoid.spec
)

echo.
echo [ШАГ 3/4] Сборка exe файла...
echo Это может занять несколько минут...
echo.

python -m PyInstaller Arkanoid.spec --clean --noconfirm

if errorlevel 1 (
    echo.
    echo [ОШИБКА] Сборка не удалась!
    echo Проверьте сообщения об ошибках выше.
    pause
    exit /b 1
)

echo.
echo [ШАГ 4/4] Проверка результата...
if exist dist\Arkanoid.exe (
    echo.
    echo ========================================
    echo [УСПЕХ] Сборка завершена успешно!
    echo ========================================
    echo.
    echo EXE файл находится в: dist\Arkanoid.exe
    echo Размер файла:
    dir dist\Arkanoid.exe | find "Arkanoid.exe"
    echo.
    echo Вы можете запустить игру двойным кликом по файлу dist\Arkanoid.exe
    echo.
) else (
    echo.
    echo [ОШИБКА] EXE файл не найден в папке dist!
    pause
    exit /b 1
)

echo Нажмите любую клавишу для выхода...
pause >nul
