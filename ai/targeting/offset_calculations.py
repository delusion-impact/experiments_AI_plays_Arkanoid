"""
Модуль расчёта оптимальных смещений на платформе для прицеливания.

Содержит логику вычисления смещения от центра платформы
для достижения целевых кирпичей с учётом траектории мяча.
"""

import math
from typing import Any, Optional

from ai.game_state import GameState


def calculate_optimal_offset(
    landing_x: float,
    target_brick: Any,
    game_state: GameState,
    paddle_width: int,
    hit_patterns: dict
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
    if not target_brick or not game_state:
        return 0.0

    bricks_count = len(game_state.remaining_bricks)

    if bricks_count == 1:
        return _calculate_offset_for_last_brick(landing_x, target_brick, game_state, paddle_width)

    return _calculate_offset_for_multiple_bricks(landing_x, target_brick, game_state, hit_patterns)


def _calculate_offset_for_last_brick(
    landing_x: float,
    target_brick: Any,
    game_state: GameState,
    paddle_width: int
) -> float:
    """Рассчитывает смещение для случая когда остался только один кирпич."""
    brick_center_x = getattr(target_brick, "x", 0) + getattr(target_brick, "width", 60) / 2
    brick_y = getattr(target_brick, "y", 0)

    ball_x = game_state.ball_position.x
    paddle_y = game_state.paddle_position.y
    vel_x = getattr(game_state.ball_velocity, "x", 0) if hasattr(game_state, "ball_velocity") else 0
    vel_y = getattr(game_state.ball_velocity, "y", 0) if hasattr(game_state, "ball_velocity") else 0

    distance_to_brick = brick_y - paddle_y
    horizontal_distance_needed = brick_center_x - landing_x

    paddle_half_width = paddle_width / 2
    max_angle = math.atan2(paddle_half_width, 50)
    required_angle = math.atan2(horizontal_distance_needed, distance_to_brick)

    normalized_angle = max(-max_angle, min(max_angle, required_angle))
    offset = normalized_angle / max_angle if max_angle > 0 else 0

    if abs(vel_x) > 0.1 and abs(vel_y) > 0.1:
        direction_to_brick = 1.0 if (brick_center_x - ball_x) > 0 else -1.0
        ball_direction = 1.0 if vel_x > 0 else -1.0

        if direction_to_brick == ball_direction:
            offset *= 0.9
        else:
            offset *= 1.1

    max_offset = 1.5
    offset = max(-max_offset, min(max_offset, offset))
    return offset


def _calculate_offset_for_multiple_bricks(
    landing_x: float,
    target_brick: Any,
    game_state: GameState,
    hit_patterns: dict
) -> float:
    """Рассчитывает смещение для случая когда осталось несколько кирпичей."""
    brick_x = getattr(target_brick, "x", 0)
    brick_y = getattr(target_brick, "y", 0)
    brick_width = getattr(target_brick, "width", 60)
    brick_height = getattr(target_brick, "height", 20)

    brick_center_x = brick_x + brick_width / 2
    brick_center_y = brick_y + brick_height / 2

    ball_vel_x = game_state.ball_velocity.x

    if abs(ball_vel_x) > 0:
        ball_x = game_state.ball_position.x
        if ball_vel_x > 0 and ball_x < brick_center_x:
            target_x = brick_center_x + min(brick_width * 0.15, 10)
        elif ball_vel_x < 0 and ball_x > brick_center_x:
            target_x = brick_center_x - min(brick_width * 0.15, 10)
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

    target_angle = math.atan2(delta_x, delta_y)
    max_angle = math.pi / 4
    offset = target_angle / max_angle
    offset = max(-1.0, min(1.0, offset))

    offset = _apply_offset_corrections(offset, delta_x)
    offset = adjust_offset_from_history(offset, target_brick, hit_patterns)
    return offset


def _apply_offset_corrections(offset: float, delta_x: float) -> float:
    """Применяет коррекции смещения для избежания симметричных паттернов."""
    if abs(offset) < 0.1:
        offset = 0.25 if delta_x > 0 else -0.25
    elif abs(delta_x) < 10:
        offset = max(0.2, offset) if delta_x > 0 else min(-0.2, offset)

    return offset


def adjust_offset_from_history(offset: float, target_brick: Any, hit_patterns: dict) -> float:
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
    brick_key = f"{int(brick_x / 60)}_{int(brick_y / 30)}"

    pattern = hit_patterns.get(brick_key)
    if not pattern:
        return offset

    successful_offsets = pattern.get("successful_offsets", [])
    if not successful_offsets:
        return offset

    avg_successful_offset = sum(successful_offsets) / len(successful_offsets)
    return offset * 0.7 + avg_successful_offset * 0.3
