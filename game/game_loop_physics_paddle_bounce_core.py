"""
Ядро физики отскока — расчёт offset, угол отскока, коррекция позиции.
"""

import logging
import math

try:
    from .game_config import (
        BALL_SIZE,
        PADDLE_ANGLE_LEFT_CENTER,
        PADDLE_ANGLE_LEFT_EDGE,
        PADDLE_ANGLE_RIGHT_CENTER,
        PADDLE_ANGLE_SPAN,
        PADDLE_CENTER_GAP,
        PADDLE_OFFSET_MAX,
    )
    from .game_models import Ball, Paddle
except ImportError:
    from game.game_config import (
        BALL_SIZE,
        PADDLE_ANGLE_LEFT_CENTER,
        PADDLE_ANGLE_LEFT_EDGE,
        PADDLE_ANGLE_RIGHT_CENTER,
        PADDLE_ANGLE_SPAN,
        PADDLE_CENTER_GAP,
        PADDLE_OFFSET_MAX,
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
    speed = ball.get_speed()
    abs_offset = min(abs(offset), PADDLE_OFFSET_MAX)

    if offset >= PADDLE_CENTER_GAP:
        angle_deg = (
            PADDLE_ANGLE_RIGHT_CENTER
            - (abs_offset / PADDLE_OFFSET_MAX) * PADDLE_ANGLE_SPAN
        )
    elif offset <= -PADDLE_CENTER_GAP:
        angle_deg = (
            PADDLE_ANGLE_LEFT_CENTER
            + (abs_offset / PADDLE_OFFSET_MAX) * (PADDLE_ANGLE_LEFT_EDGE - PADDLE_ANGLE_LEFT_CENTER)
        )
    else:
        angle_deg = (
            PADDLE_ANGLE_RIGHT_CENTER
            if ball.vel_x >= 0
            else PADDLE_ANGLE_LEFT_CENTER
        )

    angle_rad = math.radians(angle_deg)

    dir_x = math.cos(angle_rad)
    dir_y = -math.sin(angle_rad)

    ball.vel_x = round(dir_x * speed)
    ball.vel_y = round(dir_y * speed)

    if ball.vel_y >= 0:
        ball.vel_y = -max(1, int(speed))

    _bounce_logger.warning(
        f"[BOUNCE ANGLE] frame={frame_counter} "
        f"offset={offset:.3f} angle={angle_deg:.1f}deg "
        f"vel=({ball.vel_x},{ball.vel_y}) speed={speed} "
        f"paddle_cx={paddle.rect.centerx:.0f} ball_cx={ball.rect.centerx:.0f}"
    )

    ball._just_bounced = True
    if not hasattr(ball, "_bounce_frame"):
        ball._bounce_frame = 0
    ball._bounce_frame = frame_counter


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
