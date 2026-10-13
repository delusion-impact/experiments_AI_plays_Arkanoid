"""
Фасадный модуль физики/столкновений.

Ранее содержал слишком много кода и был разбит на небольшие
модули. Этот файл оставлен как совместимый фасад: старые
импорты продолжают работать.
"""

from typing import Any, Optional, Tuple

try:
    from ai.ai_player import AIPlayer

    from .game_models import Ball, Paddle
except ImportError:
    from game.game_models import Ball, Paddle
    from ai.ai_player import AIPlayer

from .game_loop_physics_ball import update_ball_physics
from .game_loop_physics_bricks import check_brick_collisions
from .game_loop_physics_loss import handle_ball_loss, position_ball_on_paddle
from .game_loop_physics_paddle import (
    check_paddle_collisions,
    handle_ball_stuck,
    handle_paddle_top_bounce,
)
from .game_loop_physics_restart import (
    apply_restart_result,
    handle_all_lives_lost_after_ball_loss,
    handle_game_restart_training,
    handle_paddle_side_collision,
    handle_victory_check,
    set_random_ball_angle,
)

try:
    from ai.reaction_time_metrics import on_ball_intercepted
except ImportError:
    on_ball_intercepted = None

__all__ = [
    "process_ball_physics_and_collisions",
    "position_ball_on_paddle",
    "update_ball_physics",
    "check_paddle_collisions",
    "handle_paddle_top_bounce",
    "handle_ball_stuck",
    "check_brick_collisions",
    "handle_ball_loss",
    "set_random_ball_angle",
    "handle_game_restart_training",
    "handle_paddle_side_collision",
    "handle_all_lives_lost_after_ball_loss",
    "apply_restart_result",
    "handle_victory_check",
]


def process_ball_physics_and_collisions(
    ball: Ball,
    paddle: Paddle,
    bricks: list,
    score: int,
    lives_left: int,
    game_over: bool,
    game_started: bool,
    game_start_time: float,  # type: ignore[return-value]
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
    from .game_loop_physics_orchestrator import (
        _check_game_not_started,
        _decrease_ball_speed_on_loss,
        _handle_ball_loss_outcome,
        _handle_ball_stuck_phase,
        _handle_bricks_and_victory_phase,
        _handle_paddle_side_collision_phase,
        _handle_top_bounce_and_loss_detection,
        _process_ball_movement_phase,
    )

    result = _check_game_not_started(game_started)
    if result is not None:
        return result

    result = _process_ball_movement_phase(
        ball,
        paddle,
        frame_counter,
        game_started,
        training_mode,
        ai_player,
        logger,
    )
    if result is not None:
        return result

    ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck = (
        check_paddle_collisions(
            ball,
            paddle,
            frame_counter,
            game_started,
            ai_player,
            logger,
        )
    )
    logger.debug(
        f"[PHYSICS] ball_hits_paddle_top={ball_hits_paddle_top}, "
        f"ball_hits_paddle_side={ball_hits_paddle_side}, "
        f"ball_stuck={ball_stuck}, ball_vel_y={ball.vel_y}"
    )

    result = _handle_paddle_side_collision_phase(
        ball,
        paddle,
        lives_left,
        game_over,
        frame_counter,
        training_mode,
        ai_player,
        logger,
        bricks,
        score,
        game_start_time,
        settings_manager,
        ball_hits_paddle_side,
    )
    if result is not None:
        return result

    result = _handle_ball_stuck_phase(
        ball,
        paddle,
        frame_counter,
        game_started,
        ai_player,
        logger,
        ball_stuck,
    )
    if result is not None:
        return result

    ball_lost, should_reset_ball = _handle_top_bounce_and_loss_detection(
        ball,
        paddle,
        frame_counter,
        ai_player,
        logger,
        bricks,
        ball_hits_paddle_top,
        training_mode,
    )

    if ball_lost:
        lives_left -= 1
        if ai_player is not None:
            ai_player.on_ball_lost()
        _decrease_ball_speed_on_loss(
            ball,
            ai_player,
            lives_left,
            game_over,
            training_mode,
            logger,
        )
        return _handle_ball_loss_outcome(
            ball,
            paddle,
            bricks,
            score,
            lives_left,
            game_over,
            game_start_time,
            frame_counter,
            training_mode,
            ai_player,
            logger,
            settings_manager,
            should_reset_ball,
        )

    return _handle_bricks_and_victory_phase(
        ball,
        paddle,
        bricks,
        score,
        lives_left,
        game_over,
        game_started,
        game_start_time,
        frame_counter,
        training_mode,
        ai_player,
        logger,
        training_rounds,
        settings_manager,
    )
