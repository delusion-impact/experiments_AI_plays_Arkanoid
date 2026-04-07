"""
Module: ceiling_bounce_handler
Специальная логика для позиционирования при отскоке мяча от потолка.
Ответственность: предотвращение симметричных отскоков и зацикливания.
"""

import random
from typing import Optional

from ai.game_state import GameState


def handle_ceiling_bounce(
    game_state: GameState,
    screen_width: int,
    paddle_width: int,
    boundary_offset: int,
    brick_coordinates: Optional[list[dict]] = None,
) -> int:
    """
    Специальная логика для позиционирования при отскоке мяча от потолка.
    Предотвращает симметричные отскоки и зацикливание.
    """
    ball_x = game_state.ball_position.x
    ball_y = game_state.ball_position.y
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y

    if ball_y < 30 and vel_y > 0:
        if abs(vel_x) < 2:
            if brick_coordinates:
                avg_brick_x = sum(c["x"] for c in brick_coordinates) / len(
                    brick_coordinates
                )
                target_x = (ball_x + avg_brick_x) / 2.0
            else:
                center_x = screen_width // 2
                target_x = center_x + (ball_x - center_x) * 0.3
        else:
            target_x = ball_x + vel_x * 2.0

        target_x += random.choice([-15, -10, 0, 10, 15])

        paddle_half_width = paddle_width / 2
        min_x = paddle_half_width + 5
        max_x = screen_width - paddle_half_width - boundary_offset
        target_x = max(min_x, min(max_x, target_x))
        return int(target_x)

    return int(_fallback_track_position(game_state, screen_width))


def _fallback_track_position(game_state: GameState, screen_width: int) -> float:
    """Базовое отслеживание позиции мяча как запасной вариант"""
    ball_x = game_state.ball_position.x
    vel_x = game_state.ball_velocity.x
    prediction_time = 3
    predicted_x = ball_x + vel_x * prediction_time
    return max(0, min(screen_width, predicted_x))
