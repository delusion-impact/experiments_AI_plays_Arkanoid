"""
Модуль расчёта оптимальных смещений на платформе для прицеливания.

Содержит логику вычисления смещения от центра платформы
для достижения целевых кирпичей с учётом траектории мяча.
"""

import math
from typing import Any, Optional

from ..game_state import GameState

# Константы расчёта смещений
ANGLE_CALCULATION_DISTANCE: int = 50
DEFAULT_BRICK_WIDTH: int = 60
DEFAULT_BRICK_HEIGHT: int = 20
VELOCITY_THRESHOLD: float = 0.1
SAME_DIRECTION_MULTIPLIER: float = 0.9
OPPOSITE_DIRECTION_MULTIPLIER: float = 1.1
MAX_ALLOWED_OFFSET: float = 1.5
MAX_ANGLE_RAD: float = math.atan(0.60)  # arctan(PADDLE_ZONE_OUTER_K) ≈ 31°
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
        Смещение от -1.0 до 1.0 (0 — центр платформы)
    """
    # Валидация входных параметров
    if landing_x is None:
        return 0.0
    if not target_brick or not game_state:
        return 0.0
    if paddle_width is None or paddle_width <= 0:
        return 0.0
    if hit_patterns is None:
        hit_patterns = {}

    # Приведение типов
    try:
        landing_x = float(landing_x)
        paddle_width = int(paddle_width)
    except (TypeError, ValueError):
        return 0.0

    # Защита от отсутствия атрибутов в game_state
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

    ball_x = game_state.ball_position.x
    paddle_y = game_state.paddle_position.y
    vel_x = (
        getattr(game_state.ball_velocity, "x", 0)
        if hasattr(game_state, "ball_velocity")
        else 0
    )
    vel_y = (
        getattr(game_state.ball_velocity, "y", 0)
        if hasattr(game_state, "ball_velocity")
        else 0
    )

    # ✅ ИСПРАВЛЕНИЕ: brick_y ВСЕГДА меньше paddle_y (блоки выше платформы),
    # поэтому brick_y - paddle_y даёт отрицательное расстояние.
    # Используем paddle_y - brick_y для положительной дистанции.
    distance_to_brick = paddle_y - brick_y
    horizontal_distance_needed = brick_center_x - landing_x

    paddle_half_width = paddle_width / 2
    max_angle = math.atan2(paddle_half_width, ANGLE_CALCULATION_DISTANCE)
    required_angle = math.atan2(horizontal_distance_needed, distance_to_brick)

    normalized_angle = max(-max_angle, min(max_angle, required_angle))
    offset = normalized_angle / max_angle if max_angle > 0 else 0

    if abs(vel_x) > VELOCITY_THRESHOLD and abs(vel_y) > VELOCITY_THRESHOLD:
        direction_to_brick = 1.0 if (brick_center_x - ball_x) > 0 else -1.0
        ball_direction = 1.0 if vel_x > 0 else -1.0

        if direction_to_brick == ball_direction:
            offset *= SAME_DIRECTION_MULTIPLIER
        else:
            offset *= OPPOSITE_DIRECTION_MULTIPLIER

    offset = max(-MAX_ALLOWED_OFFSET, min(MAX_ALLOWED_OFFSET, offset))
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
    # ✅ ИСПРАВЛЕНИЕ: блоки выше платформы, paddle_y - brick_y = положительное расстояние
    delta_y = game_state.paddle_position.y - brick_center_y

    if delta_y <= 0:
        return 0.0

    # Минимальное расстояние для корректного расчёта угла
    if delta_y < 20:
        return 0.0

    target_angle = math.atan2(delta_x, delta_y)
    max_angle = MAX_ANGLE_RAD
    offset = target_angle / max_angle
    offset = max(-1.0, min(1.0, offset))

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
