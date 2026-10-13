# -*- coding: utf-8 -*-
"""Оркестратор физики и AI для game loop"""

from typing import Any, Tuple

from .game_config import BALL_SPEED_MIN
from .game_loop_ai import create_ai_player_system, update_ai_logic
from .game_loop_physics import (
    apply_restart_result,
    check_brick_collisions,
    handle_all_lives_lost_after_ball_loss,
    handle_victory_check,
    process_ball_physics_and_collisions,
)

# Re-export helper functions from orchestrator_helpers for
# game_loop_physics.py which imports them from this module
from .game_loop_physics_orchestrator_helpers import (  # noqa: F401
    _check_game_not_started,
    _handle_ball_stuck_phase,
    _handle_paddle_side_collision_phase,
    _handle_top_bounce_and_loss_detection,
    _process_ball_movement_phase,
)
from .level_generator import handle_level_generation


def process_physics_and_ai(
    ball: Any,
    paddle: Any,
    bricks: list,
    score: int,
    lives_left: int,
    game_over: bool,
    game_started: bool,
    game_start_time: float,
    frame_counter: int,
    training_mode: bool,
    ai_player: Any,
    logger: Any,
    settings_manager: Any,
    training_rounds: int,
) -> Tuple[
    bool,
    bool,
    Any,
    Any,
    list,
    int,
    int,
    bool,
    bool,
    float,
    Any,
    int,
]:
    """Обрабатывает физику мяча, столкновения, рестарты и AI."""
    if not game_started:
        return (
            False,
            False,
            paddle,
            ball,
            bricks,
            score,
            lives_left,
            game_over,
            game_started,
            game_start_time,
            ai_player,
            training_rounds,
        )

    physics_result = process_ball_physics_and_collisions(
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
        settings_manager,
        training_rounds,
    )

    if physics_result[0]:
        return (
            False,
            True,
            paddle,
            ball,
            bricks,
            score,
            lives_left,
            game_over,
            game_started,
            game_start_time,
            ai_player,
            training_rounds,
        )

    new_paddle = physics_result[1]
    if new_paddle is not None:
        processed_bricks = handle_level_generation(physics_result[3])
        restart_params = list(physics_result[1:10])
        restart_params[2] = processed_bricks
        restart_params = tuple(restart_params) + (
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
        result = apply_restart_result(
            *restart_params
        )  # type: ignore[arg-type]
        new_training_rounds = physics_result[10]
        if new_training_rounds is not None:
            training_rounds = new_training_rounds
        return (True, False, *result, training_rounds)

    if training_mode:
        if ai_player is None:
            logger.error(
                "[CRITICAL ERROR] ai_player is None in training mode! "
                "Recreating..."
            )
            ai_player = create_ai_player_system(logger)
            if ai_player is None:
                raise RuntimeError(
                    "Failed to create AIPlayer in training mode"
                )
        update_ai_logic(
            ai_player,
            ball,
            paddle,
            bricks,
            score,
            lives_left,
            game_start_time,
            frame_counter,
            training_mode,
            settings_manager,
            logger,
        )

    score = physics_result[4] if physics_result[4] is not None else score
    lives_left = (
        physics_result[5] if physics_result[5] is not None else lives_left
    )
    game_over = (
        physics_result[6] if physics_result[6] is not None else game_over
    )
    game_started = (
        physics_result[7] if physics_result[7] is not None else game_started
    )

    return (
        False,
        False,
        paddle,
        ball,
        bricks,
        score,
        lives_left,
        game_over,
        game_started,
        game_start_time,
        ai_player,
        training_rounds,
    )


def _decrease_ball_speed_on_loss(
    ball,
    ai_player,
    lives_left,
    game_over,
    training_mode,
    logger,
):
    if ball.current_speed > BALL_SPEED_MIN:
        speed_before = ball.current_speed
        ball.decrease_speed()
        if ai_player is not None:
            if hasattr(ai_player, "training_parameters"):
                ai_player.training_parameters["ball_speed"] = (
                    ball.current_speed
                )
            if hasattr(ai_player, "performance_metrics"):
                ai_player.performance_metrics["current_ball_speed"] = (
                    ball.current_speed
                )
        logger.info(
            f"[SPEED TRACK] Потеря мяча #{4 - lives_left}! "
            f"Скорость: {speed_before} -> {ball.current_speed} "
            f"(lives_left={lives_left})"
        )
    if training_mode:
        logger.info(
            f"[LIFE LOSS] Жизни уменьшены! lives_left={lives_left}, "
            f"game_over={game_over}"
        )


def _handle_ball_loss_outcome(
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
):
    if should_reset_ball and lives_left > 0:
        ball.reset(paddle.rect)
        ball.vel_y = 0
        return (
            False,
            None,
            None,
            None,
            None,
            lives_left,
            False,
            None,
            None,
            None,
            None,
        )

    (
        should_continue,
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        new_game_over,
        new_game_started,
        new_game_start_time,
        new_ai_player,
    ) = handle_all_lives_lost_after_ball_loss(
        ball,
        paddle,
        bricks,
        score,
        lives_left,
        game_start_time,
        frame_counter,
        training_mode,
        ai_player,
        logger,
        settings_manager,
    )
    if new_paddle is not None:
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
            new_ai_player,
            None,
        )
    if not should_continue:
        return (
            False,
            None,
            None,
            None,
            None,
            new_lives_left,
            new_game_over,
            None,
            None,
            None,
            None,
        )
    return (
        False,
        None,
        None,
        None,
        None,
        new_lives_left,
        new_game_over,
        None,
        None,
        None,
        None,
    )


def _handle_bricks_and_victory_phase(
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
):
    score_increase, _ = check_brick_collisions(
        ball,
        bricks,
        frame_counter,
        training_mode,
        ai_player,
        logger,
    )
    score += score_increase

    logger.debug(
        f"[VICTORY_CHECK CALL] training_rounds={training_rounds} "
        f"(type={type(training_rounds)}), "
        f"ai_player={ai_player} "
        f"(type={type(ai_player) if ai_player else None})"
    )
    (
        should_exit,
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_lives_left,
        new_game_over,
        new_game_started,
        new_game_start_time,
        new_ai_player,
        new_training_rounds,
    ) = handle_victory_check(
        bricks,
        ball,
        paddle,
        score,
        lives_left,
        game_start_time,
        frame_counter,
        training_mode,
        ai_player,
        logger,
        training_rounds,
        settings_manager,
    )
    logger.debug(
        f"[HANDLE_VICTORY_CHECK] RESULT - should_exit={should_exit}, "
        f"new_paddle={new_paddle is not None}, "
        f"new_ai_player type="
        f"{type(new_ai_player) if new_ai_player else None}, "
        f"new_training_rounds type="
        f"{type(new_training_rounds) if new_training_rounds is not None else None}, "
        f"value={new_training_rounds}"
    )
    if should_exit:
        return (
            True,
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
    if new_paddle is not None:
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
            new_ai_player,
            new_training_rounds,
        )
    return (
        False,
        None,
        None,
        None,
        score,
        lives_left,
        game_over,
        game_started,
        None,
        None,
        None,
    )
