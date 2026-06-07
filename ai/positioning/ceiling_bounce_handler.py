"""
Module: ceiling_bounce_handler
Логика позиционирования при отскоке мяча от потолка с прицеливанием в блоки.
Ответственность: отбить мяч от потолка в оставшиеся блоки, а не обратно в потолок.
"""

import math
from typing import Optional

from ..game_state import GameState


def handle_ceiling_bounce(
    game_state: GameState,
    screen_width: int,
    paddle_width: int,
    boundary_offset: int,
    brick_coordinates: Optional[list[dict]] = None,
) -> int:
    """
    Вычисляет позицию платформы для отбивания мяча после отскока от потолка
    с прицеливанием в оставшиеся блоки.

    Вместо примитивного отслеживания или случайного смещения рассчитывает
    угол отскока, необходимый для попадания в блоки, аналогично few_bricks_optimizer.

    Args:
        game_state: Текущее состояние игры
        screen_width: Ширина экрана
        paddle_width: Ширина платформы
        boundary_offset: Отступ от края экрана
        brick_coordinates: Координаты оставшихся блоков

    Returns:
        Целевая X-позиция центра платформы
    """
    ball_x = game_state.ball_position.x
    ball_y = game_state.ball_position.y
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y
    paddle_half_width = paddle_width / 2

    if ball_y < 30 and vel_y > 0:
        bricks = _get_remaining_bricks(game_state, brick_coordinates)
        if bricks:
            target_x = _calculate_brick_aiming_position(
                ball_x,
                ball_y,
                vel_x,
                bricks,
                screen_width,
                paddle_half_width,
                boundary_offset,
            )
        else:
            target_x = _calculate_follow_position(
                ball_x,
                vel_x,
                screen_width,
                paddle_half_width,
                boundary_offset,
            )

        min_x = paddle_half_width + 5
        max_x = screen_width - paddle_half_width - boundary_offset
        target_x = int(max(min_x, min(max_x, int(target_x))))
        return target_x

    return int(_fallback_track_position(game_state, screen_width))


def _get_remaining_bricks(
    game_state: GameState,
    brick_coordinates: Optional[list[dict]],
) -> list:
    """Извлекает список оставшихся блоков из состояния игры или координат."""
    if hasattr(game_state, "remaining_bricks") and game_state.remaining_bricks:
        return list(game_state.remaining_bricks)
    if not brick_coordinates:
        return []
    return [
        b
        for b in brick_coordinates
        if isinstance(b, dict) and "x" in b and "y" in b
    ]


def _calculate_brick_aiming_position(
    ball_x: float,
    ball_y: float,
    vel_x: float,
    bricks: list,
    screen_width: int,
    paddle_half_width: float,
    boundary_offset: int,
) -> float:
    """
    Рассчитывает позицию платформы, чтобы после отскока от потолка мяч
    полетел в направление блоков, а не обратно в потолок.

    Использует средневзвешенную позицию блоков для определения целевого угла.
    """
    if not bricks:
        return screen_width / 2.0

    total_weight = 0.0
    weighted_x = 0.0
    for brick in bricks:
        brick_x = _get_brick_attr(brick, "x", 0)
        brick_y = _get_brick_attr(brick, "y", 0)
        brick_width = _get_brick_attr(brick, "width", 60)
        brick_center_x = brick_x + brick_width / 2.0
        weight = 1.0 / max(brick_y, 1.0)
        weighted_x += brick_center_x * weight
        total_weight += weight

    if total_weight > 0:
        avg_brick_x = weighted_x / total_weight
    else:
        avg_brick_x = screen_width / 2.0

    ball_to_brick_dir = avg_brick_x - ball_x
    follow_ball_x = ball_x + vel_x * 3.0

    if abs(ball_to_brick_dir) < 30:
        return max(
            paddle_half_width + 5,
            min(
                screen_width - paddle_half_width - boundary_offset,
                follow_ball_x,
            ),
        )

    brick_angle_factor = max(-0.8, min(0.8, ball_to_brick_dir / screen_width))
    paddle_offset = brick_angle_factor * paddle_half_width * 1.2
    target_x = follow_ball_x + paddle_offset

    return target_x


def _calculate_follow_position(
    ball_x: float,
    vel_x: float,
    screen_width: int,
    paddle_half_width: float,
    boundary_offset: int,
) -> float:
    """Базовое отслеживание мяча с упреждением, если нет блоков."""
    target_x = ball_x + vel_x * 3.0
    return max(
        paddle_half_width + 5,
        min(screen_width - paddle_half_width - boundary_offset, target_x),
    )


def _get_brick_attr(brick, attr: str, default):
    """Безопасное получение атрибута блока (поддерживает dict и object)."""
    if isinstance(brick, dict):
        return brick.get(attr, default)
    return getattr(brick, attr, default)


def _fallback_track_position(
    game_state: GameState, screen_width: int
) -> float:
    """Базовое отслеживание позиции мяча как запасной вариант"""
    ball_x = game_state.ball_position.x
    vel_x = game_state.ball_velocity.x
    prediction_time = 3
    predicted_x = ball_x + vel_x * prediction_time
    return max(0, min(screen_width, predicted_x))
