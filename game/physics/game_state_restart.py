"""
Module: game_state_restart
Основной модуль для перезапуска игры.
"""

from typing import Any, Optional, Tuple

try:
    from ..game_config import BALL_SIZE, MAX_LIVES
    from ..game_models import Ball, Paddle
except ImportError:
    from game.game_models import Ball, Paddle
    from game.game_config import MAX_LIVES, BALL_SIZE

from .game_state_restart_helpers import (
    create_new_game_objects,
    finalize_game_restart,
)
from .game_state_restart_training import handle_training_result


def position_ball_on_paddle(
    ball: Ball, paddle: Paddle, game_started: bool
) -> None:
    """Позиционирует мяч на платформе, если игра не запущена."""
    if not game_started:
        ball.rect.center = paddle.rect.midtop
        ball.rect.y -= BALL_SIZE


def apply_restart_result(
    new_paddle: Optional[Paddle],
    new_ball: Optional[Ball],
    new_bricks: Optional[list],
    new_score: Optional[int],
    new_lives_left: Optional[int],
    new_game_over: Optional[bool],
    new_game_started: Optional[bool],
    new_game_start_time: Optional[float],
    new_ai_player: Optional[Any],
    paddle: Paddle,
    ball: Ball,
    bricks: list,
    score: int,
    lives_left: int,
    game_over: bool,
    game_started: bool,
    game_start_time: float,
    ai_player: Optional[Any],
) -> Tuple[Paddle, Ball, list, int, int, bool, bool, float, Optional[Any]]:
    """Применяет результаты перезапуска игры."""
    if new_paddle is not None:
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


def handle_game_restart_training(
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    game_start_time: float,
    training_mode: bool,
    ai_player: Optional[Any],
    settings_manager: Any,
    logger: Any,
    is_victory: bool = False,
) -> Tuple[Paddle, Ball, list, int, int, bool, bool, float]:
    """Обрабатывает перезапуск игры в режиме обучения."""
    from .game_state_restart_training import update_perfect_win_counter

    update_perfect_win_counter(is_victory, lives_left, logger, ai_player)

    if not training_mode or ai_player is None:
        return (
            paddle,
            ball,
            bricks,
            score,
            lives_left,
            True,
            False,
            game_start_time,
        )

    handle_training_result(
        ai_player,
        is_victory,
        bricks,
        score,
        game_start_time,
        lives_left,
        training_mode,
    )

    # games_played инкрементируется внутри ai_player.on_game_end (вызывается из handle_training_result)
    # Дублирующий инкремент здесь УДАЛЁН — он приводил к двойному счёту игр.

    ai_player._reset_game_state_trackers()

    new_paddle, new_ball, new_bricks = create_new_game_objects(
        ai_player, settings_manager, is_victory
    )
    new_game_start_time = finalize_game_restart(
        ai_player, new_paddle, new_ball, new_bricks, is_victory
    )

    return (
        new_paddle,
        new_ball,
        new_bricks,
        0,
        MAX_LIVES,
        False,
        True,
        new_game_start_time,
    )
