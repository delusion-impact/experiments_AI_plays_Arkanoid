"""
Ядро физики отскока — расчёт offset, угол отскока, коррекция позиции.
"""

import logging
import random
from typing import Optional

try:
    from ai.ai_player import AIPlayer

    from .game_config import (
        BALL_SIZE,
        PADDLE_ZONE_CENTER_K,
        PADDLE_ZONE_OUTER_K,
    )
    from .game_models import Ball, Paddle
except ImportError:
    from ai.ai_player import AIPlayer
    from game.game_config import (
        BALL_SIZE,
        PADDLE_ZONE_CENTER_K,
        PADDLE_ZONE_OUTER_K,
    )
    from game.game_models import Ball, Paddle

_bounce_logger = logging.getLogger("bounce_debug")
_magic_offset_logger = logging.getLogger("magic_offset_debug")


def _calculate_bounce_offset(
    ball: Ball, paddle: Paddle
) -> tuple:
    paddle_center = paddle.rect.centerx
    ball_center = ball.rect.centerx
    offset_px = ball_center - paddle_center

    max_offset_px = paddle.rect.width // 2
    offset_px = max(-max_offset_px, min(max_offset_px, offset_px))

    offset = offset_px / (paddle.rect.width / 2)
    offset = max(-0.88, min(0.88, offset))

    abs_offset_px = abs(offset_px)

    ball_speed = ball.get_speed()
    ball_distance_per_frame = abs(ball.vel_y)

    if abs_offset_px > paddle.rect.width // 2:
        _magic_offset_logger.critical(
            f"🔴 НЕКОРРЕКТНЫЙ OFFSET! offset_px={offset_px:.1f}px > "
            f"max_allowed={paddle.rect.width // 2}px "
            f"(ball_center={ball_center:.1f}, "
            f"paddle_center={paddle_center:.1f})"
        )

    if ball_distance_per_frame >= paddle.rect.width // 2:
        _magic_offset_logger.critical(
            f"⚠️ КРИТИЧЕСКАЯ СИТУАЦИЯ! Скорость мяча "
            f"({ball_distance_per_frame}px) "
            f"РАВНА ИЛИ БОЛЬШЕ половины ширины платформы "
            f"({paddle.rect.width // 2}px)! "
            f"Мяч пролетает всю зону детекта за ОДИН КАДР! "
            f"Это гарантированная потеря мяча!"
        )

    return offset_px, offset


def _apply_bounce_angle(
    ball: Ball, paddle: Paddle, offset: float, frame_counter: int
) -> None:
    ball.bounce_vertical()
    if ball.vel_y >= 0:
        ball.vel_y = -ball.get_speed()

    speed = ball.get_speed()
    abs_offset = abs(offset)
    k = PADDLE_ZONE_CENTER_K + (abs_offset / 0.88) * (
        PADDLE_ZONE_OUTER_K - PADDLE_ZONE_CENTER_K
    )
    direction = 1 if offset >= 0 else -1
    ball.vel_x = direction * max(1, int(speed * k))

    ball._just_bounced = True
    if not hasattr(ball, "_bounce_frame"):
        ball._bounce_frame = 0
    ball._bounce_frame = frame_counter

    min_horizontal_speed = max(1, int(ball.get_speed() * 0.08))
    if abs(ball.vel_x) < min_horizontal_speed:
        direction = 1 if offset >= 0 else -1
        ball.vel_x = direction * min_horizontal_speed

    if not hasattr(ball, "_last_vel_x"):
        ball._last_vel_x = 0
    if abs(ball._last_vel_x) <= 1 and abs(ball.vel_x) <= 1:
        ball.vel_x = min_horizontal_speed * (1 if offset >= 0 else -1)
    ball._last_vel_x = ball.vel_x

    max_horizontal = ball.get_speed()
    ball.vel_x = max(
        -max_horizontal, min(max_horizontal, ball.vel_x)
    )

    if ball.vel_y == 0:
        ball.vel_y = -ball.get_speed()
    elif ball.vel_y >= 0:
        ball.vel_y = -ball.get_speed()
    if abs(ball.vel_y) < ball.get_speed():
        ball.vel_y = -ball.get_speed()


def _handle_empty_bounce_force(
    ball: Ball, paddle: Paddle, ai_player: Optional[AIPlayer]
) -> None:
    min_horizontal_speed = max(1, int(ball.get_speed() * 0.08))
    if ai_player is not None and hasattr(
        ai_player, "empty_bounce_tracker"
    ):
        empty = ai_player.empty_bounce_tracker.get(
            "consecutive_empty_bounces", 0
        )
        if empty > 2:
            min_h = min_horizontal_speed
            required_h = min_h + random.randint(3, 6)
            direction = 1 if ball.vel_x >= 0 else -1
            prev_x = ball.vel_x
            ball.vel_x = direction * required_h
            ball._last_vel_x = ball.vel_x
            _bounce_logger.warning(
                f"[EMPTY BOUNCE FORCE] empty={empty}, "
                f"vel_x {prev_x} -> {ball.vel_x}"
            )
            ai_player.empty_bounce_tracker[
                "consecutive_empty_bounces"
            ] = 0
            _bounce_logger.warning(
                f"[EMPTY BOUNCE FORCE] empty={empty}, "
                f"vel_x {prev_x} -> {ball.vel_x}"
            )


def _correct_ball_position(
    ball: Ball, paddle: Paddle, frame_counter: int
) -> None:
    ball_radius = BALL_SIZE // 2
    if ball.rect.bottom >= paddle.rect.top:
        ball.rect.centery = paddle.rect.top - ball_radius - 1

    ball.last_bounce_type = "paddle"
    ball.last_bounce_x = ball.rect.centerx
    ball.last_bounce_y = paddle.rect.top
    ball.last_bounce_frame = frame_counter
