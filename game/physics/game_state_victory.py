"""
Module: game_state_victory
"""

import sys
import time
import random
import math
import traceback
from typing import Tuple, Optional, Any

try:
    from ..game_models import Ball, Paddle
    from ..game_config import MAX_LIVES, BALL_SPEED_MAX, BRICK_ROWS, BRICK_COLS
    from game.physics.game_state_restart import handle_game_restart_training
    from ai.ai_player import AIPlayer
except ImportError:
    from game.game_models import Ball, Paddle
    from game.game_config import MAX_LIVES, BALL_SPEED_MAX, BRICK_ROWS, BRICK_COLS
    from game.physics.game_state_restart import handle_game_restart_training
    from ai.ai_player import AIPlayer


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
    settings_manager: Any,
    training_rounds: int,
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

    if bricks:

        return False, None, None, None, None, None, None, None, None, None, None

    # В режиме обучения не показываем экран результатов, сразу перезапускаем

    # Перезапускаем игру в режиме обучения используя модуль game_loop_physics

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
        training_rounds + 1,
    )
