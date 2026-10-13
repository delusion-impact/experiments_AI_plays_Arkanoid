# -*- coding: utf-8 -*-
"""Helper functions for the game loop physics orchestrator.

Physics functions are imported lazily inside each helper to avoid the
circular import chain with ``game_loop_physics`` and
``game_loop_physics_orchestrator``.
"""

from typing import Any, Callable, Optional


def _check_game_not_started(game_started: bool) -> Optional[tuple]:
    """Check if game has started. Returns tuple of results or None."""
    if not game_started:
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
    return None


def _process_ball_movement_phase(
    ball: Any,
    paddle: Any,
    frame_counter: int,
    game_started: bool,
    training_mode: bool,
    ai_player: Any,
    logger: Any,
) -> Optional[tuple]:
    """Process ball movement phase and return physics result tuple or None."""
    from .game_loop_physics_ball import update_ball_physics

    _, should_continue = update_ball_physics(
        ball,
        paddle,
        frame_counter,
        game_started,
        training_mode,
        ai_player,
        logger,
    )
    if not should_continue:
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
    return None


def _handle_paddle_side_collision_phase(
    ball: Any,
    paddle: Any,
    lives_left: int,
    game_over: bool,
    frame_counter: int,
    training_mode: bool,
    ai_player: Any,
    logger: Any,
    bricks: list,
    score: int,
    game_start_time: float,
    settings_manager: Any,
    ball_hits_paddle_side: bool,
) -> Optional[tuple]:
    """Handle paddle side collision and return physics result tuple or None."""
    if not ball_hits_paddle_side:
        return None

    from .game_loop_physics_restart import handle_paddle_side_collision

    (
        should_continue,
        new_lives_left,
        new_game_over,
        new_paddle,
        new_ball,
        new_bricks,
        new_score,
        new_ai_player,
        new_game_start_time,
    ) = handle_paddle_side_collision(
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
            None,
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
    return None


def _handle_ball_stuck_phase(
    ball: Any,
    paddle: Any,
    frame_counter: int,
    game_started: bool,
    ai_player: Any,
    logger: Any,
    ball_stuck: bool,
) -> Optional[tuple]:
    """Handle ball stuck phase and return physics result tuple or None."""
    if not ball_stuck:
        return None

    from .game_loop_physics_paddle import handle_ball_stuck

    handle_ball_stuck(
        ball,
        paddle,
        frame_counter,
        game_started,
        ai_player,
        logger,
    )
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


def _handle_top_bounce_and_loss_detection(
    ball: Any,
    paddle: Any,
    frame_counter: int,
    ai_player: Any,
    logger: Any,
    bricks: list,
    ball_hits_paddle_top: bool,
    training_mode: bool,
) -> tuple:
    """Handle top bounce and ball loss detection.

    Returns:
        Tuple: (ball_lost, should_reset_ball)
    """
    from .game_loop_physics_loss import handle_ball_loss
    from .game_loop_physics_paddle import handle_paddle_top_bounce

    on_ball_intercepted: Optional[Callable[..., Any]] = None
    try:
        from ai.reaction_time_metrics import (
            on_ball_intercepted as _on_ball_intercepted,
        )

        on_ball_intercepted = _on_ball_intercepted
    except ImportError:
        pass

    if ball_hits_paddle_top:
        handle_paddle_top_bounce(
            ball,
            paddle,
            frame_counter,
            ai_player,
            logger,
            bricks,
        )
        if on_ball_intercepted is not None:
            on_ball_intercepted(
                ball_x=ball.rect.centerx,
                ball_y=ball.rect.centery,
                paddle_x=paddle.rect.centerx,
                paddle_y=paddle.rect.top,
            )

    ball_lost, should_reset_ball = handle_ball_loss(
        ball,
        paddle,
        ball_hits_paddle_top,
        frame_counter,
        training_mode,
        ai_player,
        logger,
        bricks,
    )
    return ball_lost, should_reset_ball


__all__ = [
    "_check_game_not_started",
    "_process_ball_movement_phase",
    "_handle_paddle_side_collision_phase",
    "_handle_ball_stuck_phase",
    "_handle_top_bounce_and_loss_detection",
]
