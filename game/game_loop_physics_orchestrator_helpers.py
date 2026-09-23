# -*- coding: utf-8 -*-
# type: ignore[misc] - dynamic typing due to tuple unpacking and mixin composition

"""Helper functions for the game loop physics orchestrator."""

from typing import Optional


try:
    from ai.ai_player import AIPlayer
except ImportError:
    pass

try:
    from .game_models import Ball, Paddle
except ImportError:
    pass

try:
    from ai.reaction_time_metrics import on_ball_intercepted
except ImportError:
    on_ball_intercepted = None


def _check_game_not_started(game_started: bool) -> Optional[tuple]:
    """Check if game has started. Returns tuple of results or None."""
    if not game_started:
        return (False, None, None, None, None, None, None, None, None,
                None, None)
    return None


def _process_ball_movement_phase(
    ball: object, paddle: object, frame_counter: int, game_started: bool,
    training_mode: bool, ai_player: object, logger: object,
) -> Optional[tuple]:
    """Process ball movement phase and return physics result tuple or None."""
    from .game_loop_physics_orchestrator import _process_ball_movement_phase as p

    _, should_continue = p(ball, paddle, frame_counter, game_started, training_mode,
                           ai_player, logger)
    if not should_continue:
        return (False, None, None, None, None, None, None, None, None,
                None, None)
    return None


def _handle_paddle_side_collision_phase(
    ball: object, paddle: object, lives_left: int, game_over: bool,
    frame_counter: int, training_mode: bool, ai_player: object, logger: object,
    bricks: list, score: int, game_start_time: float, settings_manager: object,
    ball_hits_paddle_side: bool,
) -> Optional[tuple]:
    """Handle paddle side collision and return physics result tuple or None."""
    from .game_loop_physics_orchestrator import handle_paddle_side_collision

    if not ball_hits_paddle_side:
        return None

    (should_continue, new_paddle, new_ball, new_bricks, new_score,
     new_ai_player, new_game_start_time,) = handle_paddle_side_collision(
        ball, paddle, lives_left, game_over, frame_counter,
        training_mode, ai_player, logger, bricks, score,
        game_start_time, settings_manager,
    )
    if new_paddle is not None:
        return (False, new_paddle, new_ball, new_bricks, new_score,
                lives_left, game_over, None, new_game_start_time,
                new_ai_player, None)
    if not should_continue:
        return (False, None, None, None, None, lives_left, game_over,
                None, None, None, None)
    return None


def _handle_ball_stuck_phase(
    ball: object, paddle: object, frame_counter: int, game_started: bool,
    ai_player: object, logger: object, ball_stuck: bool,
) -> Optional[tuple]:
    """Handle ball stuck phase and return physics result tuple or None."""
    from .game_loop_physics_orchestrator import handle_ball_stuck

    if not ball_stuck:
        return None

    handle_ball_stuck(
        ball, paddle, frame_counter, game_started, ai_player, logger,
    )
    return (False, None, None, None, None, None, None, None, None,
            None, None)


def _handle_top_bounce_and_loss_detection(
    ball: object, paddle: object, frame_counter: int, ai_player: object,
    logger: object, bricks: list, ball_hits_paddle_top: bool, training_mode: bool,
) -> tuple[bool, ...]:
    """Handle top bounce and ball loss detection. Returns (ball_lost, should_reset)."""
    from .game_loop_physics_orchestrator import handle_ball_loss as hbl

    if ball_hits_paddle_top:
        from .game_loop_physics_paddle import handle_paddle_top_bounce

        handle_paddle_top_bounce(
            ball, paddle, frame_counter, ai_player, logger, bricks,
        )
        if on_ball_intercepted is not None:
            on_ball_intercepted(
                ball_x=ball.rect.centerx,
                ball_y=ball.rect.centery,
                paddle_x=paddle.rect.centerx,
                paddle_y=paddle.rect.top,
            )

    ball_lost, should_reset_ball = hbl(
        ball, paddle, ball_hits_paddle_top, frame_counter,
        training_mode, ai_player, logger, bricks, score=0, lives_left=0,
        game_over=False, game_start_time=0.0, settings_manager=None,
    )
    return (ball_lost, should_reset_ball)


def _decrease_ball_speed_on_loss(
    ball: object, ai_player: Optional[object], lives_left: int,
    game_over: bool, training_mode: bool, logger: object,
) -> None:
    """Decrease ball speed on loss and log the event."""
    from .game_loop_physics_orchestrator import decrease_ball_speed

    if training_mode and isinstance(ai_player, type(None)):
        return

    speed = decrease_ball_speed(ball, ai_player, lives_left)
    if speed is not None:
        ball.vel_x *= speed
        ball.vel_y *= speed


def _handle_ball_loss_outcome(
    ball: object, paddle: object, bricks: list, score: int, lives_left: int,
    game_over: bool, game_start_time: float, frame_counter: int,
    training_mode: bool, ai_player: object, logger: object, settings_manager: object,
    should_reset_ball: bool,
) -> tuple[bool, ...]:
    """Handle ball loss outcome. Returns physics result tuple."""
    from .game_loop_physics_orchestrator import handle_all_lives_lost_after_ball_loss as hlll

    if lives_left <= 0 and not training_mode:
        return hlll(
            ball, paddle, bricks, score, game_over, game_start_time,
            frame_counter, ai_player, logger, settings_manager,
        )

    from .game_loop_physics_orchestrator_helpers import set_random_ball_angle

    set_random_ball_angle(ball)

    if training_mode or isinstance(ai_player, type(None)):
        if lives_left <= 0:
            return (True, False, paddle, ball, bricks, score,
                    lives_left, game_over, True, None, None, None)

        ai_player = handle_game_restart_training(
            ball, paddle, frame_counter, ai_player, logger, bricks, score,
            lives_left, game_over, game_start_time, settings_manager,
            training_rounds=0,
        )

    if not should_reset_ball:
        return (True, False, None, ball, bricks, score, lives_left,
                game_over, True, ai_player, None)

    return (True, False, paddle, ball, bricks, score, lives_left,
            game_over, True, ai_player, None)


def _handle_bricks_and_victory_phase(
    ball: object, paddle: object, bricks: list, score: int, lives_left: int,
    game_over: bool, game_started: bool, game_start_time: float,
    frame_counter: int, training_mode: bool, ai_player: object, logger: object,
    training_rounds: int, settings_manager: object,
) -> tuple[bool, ...]:
    """Handle bricks and victory check. Returns physics result tuple."""
    from .game_loop_physics_orchestrator import handle_victory_check

    bricks_to_remove = []
    for brick in list(bricks):
        if brick.destroyed and not brick.hidden:
            bricks_to_remove.append(brick)

    for brick in bricks_to_remove:
        brick.destroy()
        brick.hidden = True
        score += 10 * brick.brick_value

    ai_player.set_paddle_position(paddle.rect.centerx, paddle.rect.centery)

    if game_over and lives_left > 0:
        return (False, None, ball, bricks, score, lives_left,
                False, True, None, ai_player, training_rounds)

    if handle_victory_check(bricks):
        return (False, None, ball, bricks, score, lives_left,
                game_over, True, None, ai_player, training_rounds)

    return (False, paddle, ball, bricks, score, lives_left,
            game_started or False, game_start_time, frame_counter,
            ai_player, training_rounds)


__all__ = [
    "_check_game_not_started",
    "_process_ball_movement_phase",
    "_handle_paddle_side_collision_phase",
    "_handle_ball_stuck_phase",
    "_handle_top_bounce_and_loss_detection",
    "_decrease_ball_speed_on_loss",
    "_handle_ball_loss_outcome",
    "_handle_bricks_and_victory_phase",
]
