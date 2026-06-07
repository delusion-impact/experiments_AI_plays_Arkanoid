# -*- coding: utf-8 -*-
"""Helper functions for the game loop physics orchestrator."""

from typing import Any

from .game_config import BALL_SPEED_MIN
from .game_loop_physics import (
    handle_ball_loss,
    handle_ball_stuck,
    handle_paddle_side_collision,
    handle_paddle_top_bounce,
    update_ball_physics,
)

try:
    from ai.reaction_time_metrics import on_ball_intercepted
except ImportError:
    on_ball_intercepted = None


def _check_game_not_started(game_started):
    if not game_started:
        return (
            False, None, None, None, None, None, None, None, None,
            None, None,
        )
    return None


def _process_ball_movement_phase(
    ball, paddle, frame_counter, game_started, training_mode,
    ai_player, logger,
):
    _, should_continue = update_ball_physics(
        ball, paddle, frame_counter, game_started, training_mode,
        ai_player, logger,
    )
    if not should_continue:
        return (
            False, None, None, None, None, None, None, None, None,
            None, None,
        )
    return None


def _handle_paddle_side_collision_phase(
    ball, paddle, lives_left, game_over, frame_counter,
    training_mode, ai_player, logger, bricks, score,
    game_start_time, settings_manager, ball_hits_paddle_side,
):
    if not ball_hits_paddle_side:
        return None

    (
        should_continue,
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_ai_player,
        new_game_start_time,
    ) = handle_paddle_side_collision(
        ball, paddle, lives_left, game_over, frame_counter,
        training_mode, ai_player, logger, bricks, score,
        game_start_time, settings_manager,
    )
    if new_paddle is not None:
        return (
            False,
            new_paddle,
            new_ball,
            new_bricks,
            new_score,
            lives_left,
            game_over,
            None,
            new_game_start_time,
            new_ai_player,
            None,
        )
    if not should_continue:
        return (
            False, None, None, None, None, lives_left, game_over,
            None, None, None, None,
        )
    return None


def _handle_ball_stuck_phase(
    ball, paddle, frame_counter, game_started, ai_player, logger,
    ball_stuck,
):
    if not ball_stuck:
        return None

    handle_ball_stuck(
        ball, paddle, frame_counter, game_started, ai_player, logger,
    )
    return (
        False, None, None, None, None, None, None, None, None,
        None, None,
    )


def _handle_top_bounce_and_loss_detection(
    ball, paddle, frame_counter, ai_player, logger, bricks,
    ball_hits_paddle_top, training_mode,
):
    if ball_hits_paddle_top:
        handle_paddle_top_bounce(
            ball, paddle, frame_counter, ai_player, logger, bricks,
        )
        if on_ball_intercepted:
            on_ball_intercepted(
                ball_x=ball.rect.centerx,
                ball_y=ball.rect.centery,
                paddle_x=paddle.rect.centerx,
                paddle_y=paddle.rect.top,
            )

    ball_lost, should_reset_ball = handle_ball_loss(
        ball, paddle, ball_hits_paddle_top, frame_counter,
        training_mode, ai_player, logger, bricks,
    )
    return ball_lost, should_reset_ball
