"""
Victory/apply logic extracted from game_loop_physics_restart.py.
"""

from .game_loop_physics_restart_training import handle_game_restart_training

"""
Логика перезапуска игры, обработки потери жизней и победы
в отдельном модуле, выделенном из game_loop_physics.py.
"""

import math
import random
import sys
import threading
import time
from typing import Any, Optional, Tuple

from ai.ai_player import AIPlayer

from . import game_state
from .game_config import (
    BALL_SIZE,
    BALL_SPEED_DEFAULT,
    BALL_SPEED_MAX,
    BALL_SPEED_MIN,
    BALL_SPEED_REDUCTION_ON_LOSS,
    BRICK_COLS,
    BRICK_ROWS,
    MAX_LIVES,
    RANDOM_BALL_START_DIRECTION,
)
from .game_models import Ball, Paddle
from .game_utils import build_bricks


def apply_restart_result(
    new_paddle: Optional[Paddle],
    new_ball: Optional[Ball],
    new_bricks: Optional[list],
    new_score: Optional[int],
    new_lives_left: Optional[int],
    new_game_over: Optional[bool],
    new_game_started: Optional[bool],
    new_game_start_time: Optional[float],
    new_ai_player: Optional[AIPlayer],
    paddle: Paddle,
    ball: Ball,
    bricks: list,
    score: int,
    lives_left: int,
    game_over: bool,
    game_started: bool,
    game_start_time: float,
    ai_player: Optional[AIPlayer],
) -> Tuple[
    Paddle, Ball, list, int, int, bool, bool, float, Optional[AIPlayer]
]:
    """
    Применяет результаты перезапуска игры.

    Args:
        new_paddle: Новая платформа (если перезапуск)
        new_ball: Новый мяч (если перезапуск)
        new_bricks: Новые кирпичи (если перезапуск)
        new_score: Новый счет (если перезапуск)
        new_lives_left: Новое количество жизней (если перезапуск)
        new_game_over: Новый флаг окончания игры (если перезапуск)
        new_game_started: Новый флаг запуска игры (если перезапуск)
        new_game_start_time: Новое время начала игры (если перезапуск)
        new_ai_player: Новый AI игрок (если перезапуск)
        paddle: Текущая платформа
        ball: Текущий мяч
        bricks: Текущие кирпичи
        score: Текущий счет
        lives_left: Текущее количество жизней
        game_over: Текущий флаг окончания игры
        game_started: Текущий флаг запуска игры
        game_start_time: Текущее время начала игры
        ai_player: Текущий AI игрок

    Returns:
        Tuple: (paddle, ball, bricks, score, lives_left, game_over, game_started, game_start_time, ai_player)
    """
    if new_paddle is not None:
        # Type narrowing: if new_paddle is not None, all other new_* values
        # should also be not None (guaranteed by calling code).
        if new_ball is None:
            raise RuntimeError(
                "new_ball must not be None when new_paddle is not None"
            )
        if new_bricks is None:
            raise RuntimeError(
                "new_bricks must not be None when new_paddle is not None"
            )
        if new_score is None:
            raise RuntimeError(
                "new_score must not be None when new_paddle is not None"
            )
        if new_lives_left is None:
            raise RuntimeError(
                "new_lives_left must not be None when new_paddle is not None"
            )
        if new_game_over is None:
            raise RuntimeError(
                "new_game_over must not be None when new_paddle is not None"
            )
        if new_game_started is None:
            raise RuntimeError(
                "new_game_started must not be None when new_paddle is not None"
            )
        if new_game_start_time is None:
            raise RuntimeError(
                "new_game_start_time must not be None when new_paddle is not None"
            )
        # Защитная проверка: если new_ai_player None - используем существующий
        if new_ai_player is None:
            new_ai_player = ai_player

        return (
            new_paddle,
            new_ball,
            new_bricks,
            new_score,
            new_lives_left,
            new_game_over,
            new_game_started,
            new_game_start_time,
            new_ai_player,
        )
    return (
        paddle,
        ball,
        bricks,
        score,
        lives_left,
        game_over,
        game_started,
        game_start_time,
        ai_player,
    )


def handle_victory_check(
    bricks: list,
    ball: Ball,
    paddle: Paddle,
    score: int,
    lives_left: int,
    game_start_time: float,
    frame_counter: int,
    training_mode: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
    training_rounds: int,
    settings_manager: Any,
) -> Tuple[
    bool,
    Optional[Paddle],
    Optional[Ball],
    Optional[list],
    Optional[int],
    Optional[int],
    Optional[bool],
    Optional[bool],
    Optional[float],
    Optional[AIPlayer],
    Optional[int],
]:
    """
    Обрабатывает проверку победы (все кирпичи сбиты).
    В авторежиме сразу перезапускает игру без показа экранов результатов.

    Args:
        bricks: Список кирпичей
        ball: Объект мяча
        paddle: Объект платформы
        score: Текущий счет
        lives_left: Количество жизней
        game_start_time: Время начала игры
        frame_counter: Счетчик кадров
        training_mode: Режим обучения (всегда True)
        ai_player: Объект AI игрока
        logger: Логгер
        settings_manager: Менеджер настроек
        training_rounds: Количество раундов обучения

    Returns:
        Tuple: (should_exit, new_paddle, new_ball, new_bricks, new_score, new_lives_left, new_game_over, new_game_started, new_game_start_time, new_ai_player, new_training_rounds)
    """
    # ✅ Нормальная проверка на целое число
    if not isinstance(training_rounds, int) or training_rounds < 0:
        logger.warning(
            f"[WARNING] Некорректное значение training_rounds: тип={type(training_rounds)}, значение={training_rounds}. Используем 0."
        )
        actual_training_rounds = 0
    else:
        actual_training_rounds = training_rounds

    if len(bricks) > 0:
        return (
            False,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        )

    # В режиме обучения не показываем экран результатов, сразу перезапускаем
    # Перезапускаем игру в режиме обучения
    (
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        new_game_over,
        new_game_started,
        new_game_start_time,
    ) = handle_game_restart_training(
        ball,
        paddle,
        bricks,
        score,
        lives_left,
        game_start_time,
        training_mode,
        ai_player,
        settings_manager,
        logger,
        is_victory=True,
    )
    # ✅ ИСПРАВЛЕНО: Используем actual_training_rounds вместо training_rounds
    # для корректного инкрементирования счётчика раундов
    return (
        False,
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        new_game_over,
        new_game_started,
        new_game_start_time,
        ai_player,
        actual_training_rounds + 1,
    )
