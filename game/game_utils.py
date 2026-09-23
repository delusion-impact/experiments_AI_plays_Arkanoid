"""Утилиты для игры Арканоид.

Contains helper functions for the Arkanoid game loop.
Most functions are dynamically typed to support runtime type resolution
when modules are imported conditionally or from different package layouts.
"""

import math
import os
import random
import sys
import warnings
from contextlib import contextmanager
from typing import Generator, List, Optional, Tuple

import pygame  # type: ignore[reportMissingImports]

try:
    from game.game_models import Ball, Paddle
except ImportError:
    pass  # type: ignore[no-redef]


# Контекстный менеджер для ограниченного подавления предупреждений
@contextmanager
def suppress_pkg_resources_warnings() -> Generator[None, None, None]:
    """Временно подавляет предупреждения о pkg_resources от pygame в ограниченной области"""
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message=".*pkg_resources.*", category=UserWarning
        )
        yield


def resource_path(relative_path: str) -> str:
    """
    Получает абсолютный путь к ресурсу, работает как в разработке, так и в exe.

    Кросс-платформенная функция для получения правильного пути к ресурсам.
    Использует os.path.join для корректной работы на разных ОС.

    Args:
        relative_path: Относительный путь к ресурсу (например, "FVCK_AI.mp3" или "images/d2.gif")
                      Путь должен быть относительно .resources/

    Returns:
        Абсолютный путь к ресурсу, нормализованный для текущей ОС

    Note:
        В режиме разработки использует директорию .resources/ в корне проекта.
        В скомпилированном exe (PyInstaller) ресурсы находятся в _MEIPASS/.resources/.
    """
    try:
        # PyInstaller создает временную папку и сохраняет путь в _MEIPASS
        base_path = sys._MEIPASS  # type: ignore[attr-defined]
        # В exe ресурсы находятся в .resources/ (как указано в --add-data)
        resources_path = os.path.join(base_path, ".resources")
    except AttributeError:
        # В режиме разработки файл находится в game/, нужно подняться на уровень вверх и войти в .resources/
        current_dir = os.path.dirname(os.path.abspath(__file__))  # game/
        project_root = os.path.dirname(current_dir)  # корень проекта
        resources_path = os.path.join(
            project_root, ".resources"
        )  # .resources/

    # Используем os.path.join для кросс-платформенной совместимости
    # и нормализуем путь для корректной работы на всех ОС
    full_path = os.path.join(resources_path, relative_path)
    return os.path.normpath(full_path)


def set_random_ball_angle(ball: Ball) -> Tuple[int, int]:  # noqa: F821
    """
    Устанавливает рандомный угол для мяча при старте.

    Использует секторы 35-55° влево или вправо, исключая почти
    вертикальные углы (-35° до +35°). Это предотвращает вертикальное
    движение мяча и даёт платформе больше времени на реакцию.

    Args:
        ball: Объект мяча.

    Returns:
        Tuple[int, int]: (vel_x, vel_y) — компоненты скорости.
    """
    use_left_sector = random.choice([True, False])
    if use_left_sector:
        angle_degrees = random.uniform(-55, -35)
    else:
        angle_degrees = random.uniform(35, 55)

    angle_radians = math.radians(angle_degrees)
    speed = ball.get_speed()
    vel_x = round(speed * math.sin(angle_radians))
    vel_y = round(-speed * math.cos(angle_radians))

    if vel_y > 0:
        vel_y = -vel_y

    if vel_x == 0 and vel_y == 0:
        vel_x = speed if random.choice([True, False]) else -speed
        vel_y = -speed

    return vel_x, vel_y  # type: ignore[return-value]


def build_bricks() -> List[pygame.Rect]:  # type: ignore[misc]
    """
    Создает сетку кирпичей для игры.

    Returns:
        Список pygame.Rect объектов, представляющих кирпичи на экране

    Note:
        Для генерации уровней см. game.level_generator.generate_new_level()
        Параметры настройки см. game.config.level_settings.LevelSettingsManager
    """
    try:
        from .game_config import (
            BRICK_COLS,
            BRICK_HEIGHT,
            BRICK_OFFSET_TOP,
            BRICK_PADDING,
            BRICK_ROWS,
            BRICK_WIDTH,
            SCREEN_WIDTH,
        )
    except ImportError:
        from game.game_config import (
            BRICK_COLS,
            BRICK_HEIGHT,
            BRICK_OFFSET_TOP,
            BRICK_PADDING,
            BRICK_ROWS,
            BRICK_WIDTH,
            SCREEN_WIDTH,
        )

    bricks = []
    start_x = (
        SCREEN_WIDTH
        - (BRICK_COLS * BRICK_WIDTH + (BRICK_COLS - 1) * BRICK_PADDING)
    ) // 2
    for row in range(BRICK_ROWS):
        for col in range(BRICK_COLS):
            x = start_x + col * (BRICK_WIDTH + BRICK_PADDING)
            y = BRICK_OFFSET_TOP + row * (BRICK_HEIGHT + BRICK_PADDING)
            bricks.append(pygame.Rect(x, y, BRICK_WIDTH, BRICK_HEIGHT))
    return bricks


def create_ai_player(
    screen_width: int, screen_height: int, debug_mode: bool = True
):
    """
    Создает AIPlayer с настройками многопоточности.

    Args:
        screen_width: Ширина экрана
        screen_height: Высота экрана
        debug_mode: Режим отладки

    Returns:
        Экземпляр AIPlayer с настроенным многопоточным режимом (если включен)
    """
    from ai.ai_player import AIPlayer

    # Настройки многопоточности для асинхронных расчетов траектории
    # ✅ ИЗМЕНЕНО: Многопоточность включена по умолчанию для лучшей производительности
    USE_ASYNC_TRAJECTORY = (
        os.getenv("AI_USE_ASYNC_TRAJECTORY", "true").lower() == "true"
    )
    ASYNC_MAX_WORKERS = int(os.getenv("AI_ASYNC_MAX_WORKERS", "2"))

    return AIPlayer(
        screen_width,
        screen_height,
        debug_mode=debug_mode,
        use_async_trajectory=USE_ASYNC_TRAJECTORY,
        async_max_workers=ASYNC_MAX_WORKERS,
    )
