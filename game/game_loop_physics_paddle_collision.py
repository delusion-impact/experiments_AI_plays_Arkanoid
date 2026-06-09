"""
Столкновения с платформой — обнаружение ударов (top/side) и залипание.
Выделено из game_loop_physics_paddle.py при рефакторинге.
"""

import logging
import random
import sys
from typing import Any, Optional, Tuple

try:
    from ai.ai_player import AIPlayer

    from .game_config import BALL_SIZE
    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import BALL_SIZE
    from game.game_models import Ball, Paddle

_bounce_logger = logging.getLogger("bounce_debug")


def _check_sub_stepping(ball: Ball, paddle: Paddle) -> bool:
    if (
        ball.vel_y > 0
        and abs(ball.vel_y) > BALL_SIZE // 2
    ):
        step_px = BALL_SIZE // 2
        total_dy = ball.vel_y
        steps = max(1, (abs(total_dy) + step_px - 1) // step_px)
        for step in range(1, steps):
            t = step / steps
            test_cy = ball.rect.centery - total_dy + int(total_dy * t)
            test_top = test_cy - BALL_SIZE // 2
            test_step_curr_bottom = test_top + BALL_SIZE
            prev_step_cy = (
                ball.rect.centery
                - total_dy
                + int(total_dy * (step - 1) / steps)
            )
            prev_step_bottom = prev_step_cy - BALL_SIZE // 2 + BALL_SIZE
            if (
                prev_step_bottom
                <= paddle.rect.top
                <= test_step_curr_bottom
            ):
                return True
    return False


def _check_vertical_proximity(
    ball: Ball,
    paddle: Paddle,
    prev_ball_bottom: float,
    crossed_paddle_this_frame: bool,
    just_bounced: bool,
    bounce_frame: int,
    frame_counter: int,
) -> bool:
    ball_near_paddle_vertically = (
        ball.rect.bottom >= paddle.rect.top - abs(ball.vel_y)
        and (
            ball.rect.bottom <= paddle.rect.top + abs(ball.vel_y)
            or crossed_paddle_this_frame
        )
    )

    edge_tolerance = BALL_SIZE // 2

    ball_hits_paddle_top = (
        ball.vel_y > 0
        and (
            paddle.rect.left - edge_tolerance
            <= ball.rect.centerx
            <= paddle.rect.right + edge_tolerance
        )
        and ball_near_paddle_vertically
        and prev_ball_bottom <= paddle.rect.top
    )

    if just_bounced and (
        bounce_frame == frame_counter or bounce_frame == frame_counter - 1
    ):
        ball_hits_paddle_top = False

    if ball_hits_paddle_top:
        _bounce_logger.debug(
            f"[BOUNCE DETECTED] frame={frame_counter} "
            f"ball_center=({ball.rect.centerx},{ball.rect.centery}) "
            f"ball_bottom={ball.rect.bottom:.0f} paddle_top={paddle.rect.top:.0f} "
            f"vel=({ball.vel_x},{ball.vel_y})"
        )

    return ball_hits_paddle_top


def _check_side_collision(
    ball: Ball, paddle: Paddle, ball_hits_paddle_top: bool
) -> bool:
    ball_hits_paddle_side = (
        ball.rect.colliderect(paddle.rect)
        and ball.vel_y > 0
        and not ball_hits_paddle_top
        and (
            (
                ball.rect.right >= paddle.rect.left
                and ball.rect.right <= paddle.rect.left + 10
                and ball.rect.centerx < paddle.rect.left
            )
            or (
                ball.rect.left <= paddle.rect.right
                and ball.rect.left >= paddle.rect.right - 10
                and ball.rect.centerx > paddle.rect.right
            )
            or (
                ball.rect.bottom < paddle.rect.top
                and (
                    ball.rect.centerx < paddle.rect.left
                    or ball.rect.centerx > paddle.rect.right
                )
            )
        )
    )
    return ball_hits_paddle_side


def check_paddle_collisions(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> Tuple[bool, bool, bool]:
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Проверяем столкновения с платформой...")

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вычисляем ball_hits_paddle_top...")
    try:
        just_bounced = getattr(ball, "_just_bounced", False)
        bounce_frame = getattr(ball, "_bounce_frame", -1)

        prev_ball_bottom = getattr(
            ball, "_prev_ball_bottom", ball.rect.bottom - ball.vel_y
        )

        crossed_paddle_this_frame = (
            ball.vel_y > 0
            and prev_ball_bottom <= paddle.rect.top <= ball.rect.bottom
        )

        if not crossed_paddle_this_frame:
            crossed_paddle_this_frame = _check_sub_stepping(ball, paddle)

        ball_hits_paddle_top = _check_vertical_proximity(
            ball, paddle, prev_ball_bottom,
            crossed_paddle_this_frame, just_bounced,
            bounce_frame, frame_counter,
        )

        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] ball_hits_paddle_top={ball_hits_paddle_top}"
            )
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_hits_paddle_top: {e}")
            import traceback

            traceback.print_exc()
        raise

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Вычисляем ball_hits_paddle_side...")
    try:
        ball_hits_paddle_side = _check_side_collision(
            ball, paddle, ball_hits_paddle_top
        )
        if frame_counter <= 3:
            logger.debug(
                f"[AI DEBUG] ball_hits_paddle_side={ball_hits_paddle_side}"
            )
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_hits_paddle_side: {e}")
            import traceback

            traceback.print_exc()
        raise

    if frame_counter <= 3:
        logger.debug(
            f"[AI DEBUG] ball_hits_paddle_side={ball_hits_paddle_side}, ball_hits_paddle_top={ball_hits_paddle_top}"
        )

    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Проверяем прилипание мяча...")
    try:
        ball_stuck = (
            ball.rect.colliderect(paddle.rect)
            and ball.vel_y == 0
            and not ball_hits_paddle_top
            and game_started
        )
        if frame_counter <= 3:
            logger.debug(f"[AI DEBUG] ball_stuck={ball_stuck}")
    except Exception as e:
        if not getattr(sys, "frozen", False):
            print(f"[ERROR] Ошибка в вычислении ball_stuck: {e}")
            import traceback

            traceback.print_exc()
        ball_stuck = False

    return ball_hits_paddle_top, ball_hits_paddle_side, ball_stuck


def handle_ball_stuck(
    ball: Ball,
    paddle: Paddle,
    frame_counter: int,
    game_started: bool,
    ai_player: Optional[AIPlayer],
    logger: Any,
) -> None:
    if frame_counter <= 3:
        logger.debug(f"[AI DEBUG] Мяч прилип! Обрабатываем...")
    if ai_player is not None:
        ai_player.performance_logger.log_ball_paddle_positions(
            ball.rect.centerx,
            ball.rect.centery,
            ball.vel_x,
            ball.vel_y,
            paddle.rect.x,
            paddle.rect.y,
            paddle.rect.width,
            paddle.rect.height,
            "BALL_STUCK_DETECTED",
        )

    ball_radius = BALL_SIZE // 2
    ball.rect.centery = paddle.rect.top - ball_radius - 15
    if ball.rect.colliderect(paddle.rect):
        ball.rect.centery = paddle.rect.top - ball_radius - 25
    if ball.vel_y <= 0:
        ball.vel_y = -ball.get_speed()
    if abs(ball.vel_x) < 2:
        ball.vel_x = random.choice([-ball.get_speed(), ball.get_speed()])

    if ai_player is not None:
        ai_player.performance_logger.log_ball_paddle_positions(
            ball.rect.centerx,
            ball.rect.centery,
            ball.vel_x,
            ball.vel_y,
            paddle.rect.x,
            paddle.rect.y,
            paddle.rect.width,
            paddle.rect.height,
            "BALL_STUCK_FIXED",
        )
