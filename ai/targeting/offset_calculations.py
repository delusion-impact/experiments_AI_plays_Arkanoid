"""
Модуль расчёта оптимальных смещений на платформе для прицеливания.

Содержит логику вычисления смещения от центра платформы
для достижения целевых кирпичей с учётом траектории мяча.
"""

import math
from typing import Any

from game.game_config import (
    PADDLE_ANGLE_LEFT_CENTER,
    PADDLE_ANGLE_LEFT_EDGE,
    PADDLE_ANGLE_RIGHT_CENTER,
    PADDLE_ANGLE_RIGHT_EDGE,
    PADDLE_ANGLE_SPAN,
    PADDLE_OFFSET_MAX,
)

from ..game_state import GameState

# Константы расчёта смещений
DEFAULT_BRICK_WIDTH: int = 60
DEFAULT_BRICK_HEIGHT: int = 20
VELOCITY_THRESHOLD: float = 0.1
EDGE_OFFSET_RATIO: float = 0.15
MAX_EDGE_OFFSET: int = 10
MIN_OFFSET_THRESHOLD: float = 0.1
MINIMUM_OFFSET_VALUE: float = 0.25
MIN_DELTA_X_THRESHOLD: int = 10
MINIMUM_DELTA_OFFSET: float = 0.2
BRICK_GRID_SIZE_X: int = 60
BRICK_GRID_SIZE_Y: int = 30
HISTORY_WEIGHT: float = 0.3
CURRENT_OFFSET_WEIGHT: float = 0.7


def calculate_optimal_offset(
    landing_x: float,
    target_brick: Any,
    game_state: GameState,
    paddle_width: int,
    hit_patterns: dict,
) -> float:
    """
    Рассчитывает оптимальное смещение на платформе для попадания в кубик.

    Args:
        landing_x: X-координата приземления мяча
        target_brick: Целевой кубик
        game_state: Текущее состояние игры
        paddle_width: Ширина платформы
        hit_patterns: Словарь с историей успешных ударов

    Returns:
        Смещение от -0.88 до 0.88 (0 — центр платформы)
    """
    if landing_x is None:
        return 0.0
    if not target_brick or not game_state:
        return 0.0
    if paddle_width is None or paddle_width <= 0:
        return 0.0
    if hit_patterns is None:
        hit_patterns = {}

    try:
        landing_x = float(landing_x)
        paddle_width = int(paddle_width)
    except (TypeError, ValueError):
        return 0.0

    if not hasattr(game_state, "remaining_bricks"):
        return 0.0

    bricks_count = len(game_state.remaining_bricks)

    if bricks_count == 1:
        return _calculate_offset_for_last_brick(
            landing_x, target_brick, game_state, paddle_width
        )

    return _calculate_offset_for_multiple_bricks(
        landing_x, target_brick, game_state, hit_patterns
    )


def _calculate_offset_for_last_brick(
    landing_x: float,
    target_brick: Any,
    game_state: GameState,
    paddle_width: int,
) -> float:
    """Рассчитывает смещение для случая когда остался только один кирпич."""
    brick_center_x = (
        getattr(target_brick, "x", 0)
        + getattr(target_brick, "width", DEFAULT_BRICK_WIDTH) / 2
    )
    brick_y = getattr(target_brick, "y", 0)

    paddle_y = game_state.paddle_position.y
    delta_x = brick_center_x - landing_x
    delta_y = paddle_y - brick_y

    if delta_y <= 0:
        return 0.0

    target_angle_deg = math.degrees(math.atan2(delta_y, delta_x))

    if delta_x >= 0:
        target_clamped = max(
            PADDLE_ANGLE_RIGHT_EDGE,
            min(PADDLE_ANGLE_RIGHT_CENTER, target_angle_deg),
        )
        offset = (
            (PADDLE_ANGLE_RIGHT_CENTER - target_clamped)
            / PADDLE_ANGLE_SPAN
            * PADDLE_OFFSET_MAX
        )
    else:
        target_clamped = max(
            PADDLE_ANGLE_LEFT_CENTER,
            min(PADDLE_ANGLE_LEFT_EDGE, target_angle_deg),
        )
        offset = (
            -(target_clamped - PADDLE_ANGLE_LEFT_CENTER)
            / (PADDLE_ANGLE_LEFT_EDGE - PADDLE_ANGLE_LEFT_CENTER)
            * PADDLE_OFFSET_MAX
        )

    offset = max(-PADDLE_OFFSET_MAX, min(PADDLE_OFFSET_MAX, offset))
    return offset


def _calculate_offset_for_multiple_bricks(
    landing_x: float,
    target_brick: Any,
    game_state: GameState,
    hit_patterns: dict,
) -> float:
    """Рассчитывает смещение для случая когда осталось несколько кирпичей."""
    brick_x = getattr(target_brick, "x", 0)
    brick_y = getattr(target_brick, "y", 0)
    brick_width = getattr(target_brick, "width", DEFAULT_BRICK_WIDTH)
    brick_height = getattr(target_brick, "height", DEFAULT_BRICK_HEIGHT)

    brick_center_x = brick_x + brick_width / 2
    brick_center_y = brick_y + brick_height / 2

    ball_vel_x = game_state.ball_velocity.x

    if abs(ball_vel_x) > 0:
        ball_x = game_state.ball_position.x
        if ball_vel_x > 0 and ball_x < brick_center_x:
            target_x = brick_center_x + min(
                brick_width * EDGE_OFFSET_RATIO, MAX_EDGE_OFFSET
            )
        elif ball_vel_x < 0 and ball_x > brick_center_x:
            target_x = brick_center_x - min(
                brick_width * EDGE_OFFSET_RATIO, MAX_EDGE_OFFSET
            )
        else:
            target_x = brick_center_x
    else:
        target_x = brick_center_x

    brick_left = brick_x
    brick_right = brick_x + brick_width
    target_x = max(brick_left, min(brick_right, target_x))

    delta_x = target_x - landing_x
    delta_y = game_state.paddle_position.y - brick_center_y

    if delta_y <= 0:
        return 0.0

    if delta_y < 20:
        return 0.0

    target_angle_deg = math.degrees(math.atan2(delta_y, delta_x))

    if delta_x >= 0:
        target_clamped = max(
            PADDLE_ANGLE_RIGHT_EDGE,
            min(PADDLE_ANGLE_RIGHT_CENTER, target_angle_deg),
        )
        offset = (
            (PADDLE_ANGLE_RIGHT_CENTER - target_clamped)
            / PADDLE_ANGLE_SPAN
            * PADDLE_OFFSET_MAX
        )
    else:
        target_clamped = max(
            PADDLE_ANGLE_LEFT_CENTER,
            min(PADDLE_ANGLE_LEFT_EDGE, target_angle_deg),
        )
        offset = (
            -(target_clamped - PADDLE_ANGLE_LEFT_CENTER)
            / (PADDLE_ANGLE_LEFT_EDGE - PADDLE_ANGLE_LEFT_CENTER)
            * PADDLE_OFFSET_MAX
        )

    offset = max(-PADDLE_OFFSET_MAX, min(PADDLE_OFFSET_MAX, offset))
    offset = _apply_offset_corrections(offset, delta_x)
    offset = adjust_offset_from_history(offset, target_brick, hit_patterns)
    return offset


def _apply_offset_corrections(offset: float, delta_x: float) -> float:
    """Применяет коррекции смещения для избежания симметричных паттернов."""
    if abs(offset) < MIN_OFFSET_THRESHOLD:
        offset = MINIMUM_OFFSET_VALUE if delta_x > 0 else -MINIMUM_OFFSET_VALUE
    elif abs(delta_x) < MIN_DELTA_X_THRESHOLD:
        if delta_x > 0:
            offset = max(offset, MINIMUM_DELTA_OFFSET)
        else:
            offset = min(offset, -MINIMUM_DELTA_OFFSET)

    return offset


def adjust_offset_from_history(
    offset: float, target_brick: Any, hit_patterns: dict
) -> float:
    """
    Корректирует смещение на основе истории успешных ударов по данному кубику.

    Args:
        offset: Текущее смещение
        target_brick: Целевой кубик
        hit_patterns: Словарь с историей попаданий

    Returns:
        Скорректированное смещение
    """
    brick_x = getattr(target_brick, "x", 0)
    brick_y = getattr(target_brick, "y", 0)
    brick_key = f"{int(brick_x / BRICK_GRID_SIZE_X)}_{int(brick_y / BRICK_GRID_SIZE_Y)}"

    pattern = hit_patterns.get(brick_key)
    if not pattern:
        return offset

    successful_offsets = pattern.get("successful_offsets", [])
    if not successful_offsets:
        return offset

    avg_successful_offset = sum(successful_offsets) / len(successful_offsets)
    return (
        offset * CURRENT_OFFSET_WEIGHT + avg_successful_offset * HISTORY_WEIGHT
    )
