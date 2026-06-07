"""
Module: position_calculations
Базовые вычисления позиций для платформы.
Ответственность: чистые функции расчёта без побочных эффектов.
"""

import math
from typing import Optional

from ..game_state import GameState

# Константы расчёта позиций
PADDLE_HEIGHT: int = 15
VELOCITY_ZERO_THRESHOLD: float = 0.001
PREDICTION_TIME_STEPS: int = 3

# Пороги скорости для коррекции
BALL_SPEED_HIGH_THRESHOLD: float = 25.0
BALL_SPEED_MEDIUM_THRESHOLD: float = 20.0

# Коэффициенты коррекции
HIGH_SPEED_CORRECTION_FACTOR: float = 0.08
MEDIUM_SPEED_CORRECTION_FACTOR: float = 0.04


def predict_landing_position(
    game_state: GameState,
    screen_width: int,
    ball_radius: int,
    boundary_offset: int,
    paddle_width: int,
) -> float:
    """
    Точное предсказание X-координаты, где мяч встретится с платформой.
    Исправленная версия с правильным расчетом отскоков от стен.
    Добавлен Safety margin для высокоскоростных мячей.
    """
    if game_state is None:
        return screen_width / 2.0

    if not isinstance(screen_width, int) or screen_width <= 0:
        return 400.0

    if not isinstance(ball_radius, int) or ball_radius < 0:
        ball_radius = 8

    if not isinstance(boundary_offset, int) or boundary_offset < 0:
        boundary_offset = 0

    if not isinstance(paddle_width, int) or paddle_width <= 0:
        paddle_width = 120

    ball_x = game_state.ball_position.x
    ball_y = game_state.ball_position.y
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y
    paddle_y = game_state.paddle_position.y

    paddle_height = PADDLE_HEIGHT
    paddle_top = paddle_y - paddle_height / 2

    # ✅ ИСПРАВЛЕНИЕ v5.3: Полная симуляция траектории, включая отскок от потолка.
    # Раньше при vel_y <= 0 функция возвращала ball_x (текущую позицию мяча),
    # из-за чего платформа следовала за мячом ВВЕРХ вместо того чтобы ехать
    # непосредственно к точке приземления. На скорости 30 это приводило к тому,
    # что платформа уходила к левой стене (60px) вместо точки приземления (460px).
    # Теперь симулируем: подъём до потолка → отскок → спуск до платформы.
    if vel_y <= 0:
        time_to_ceiling = (
            (ball_y - ball_radius) / abs(vel_y) if ball_y > ball_radius else 0
        )
        ceiling_y = ball_radius
        ceiling_x = ball_x + vel_x * time_to_ceiling
        # Wall bounces during ascent
        temp_x = ball_x
        temp_vx = vel_x
        temp_remaining = time_to_ceiling
        while temp_remaining > 0.01 and abs(temp_vx) > VELOCITY_ZERO_THRESHOLD:
            temp_new_x = temp_x + temp_vx * temp_remaining
            if temp_new_x < ball_radius:
                t_wall = (
                    (ball_radius - temp_x) / temp_vx
                    if temp_vx < 0
                    else temp_remaining
                )
                if 0 < t_wall < temp_remaining:
                    temp_x = ball_radius
                    temp_remaining -= t_wall
                    temp_vx = -temp_vx
                else:
                    temp_x = temp_new_x
                    break
            elif temp_new_x > screen_width - ball_radius:
                t_wall = (
                    (screen_width - ball_radius - temp_x) / temp_vx
                    if temp_vx > 0
                    else temp_remaining
                )
                if 0 < t_wall < temp_remaining:
                    temp_x = screen_width - ball_radius
                    temp_remaining -= t_wall
                    temp_vx = -temp_vx
                else:
                    temp_x = temp_new_x
                    break
            else:
                temp_x = temp_new_x
                break
        ceiling_x = temp_x
        # After ceiling bounce: vel_y becomes positive
        ball_y = ceiling_y
        ball_x = ceiling_x
        vel_y = abs(vel_y)
        paddle_height = PADDLE_HEIGHT
        paddle_top = paddle_y - paddle_height / 2
        distance_y = (paddle_top - ball_radius) - ball_y
        if distance_y <= 0:
            return int(ball_x)
        time_to_paddle = distance_y / vel_y
        if time_to_paddle <= 0:
            return int(ball_x)
        current_x = ball_x
        current_vel_x = temp_vx
        remaining_time = time_to_paddle
        min_center_x = ball_radius
        max_center_x = screen_width - ball_radius
    else:
        distance_y = (paddle_top - ball_radius) - ball_y
        if distance_y <= 0:
            return ball_x
        time_to_paddle = distance_y / vel_y
        if time_to_paddle <= 0:
            return ball_x
        current_x = ball_x
        current_vel_x = vel_x
        remaining_time = time_to_paddle
        min_center_x = ball_radius
        max_center_x = screen_width - ball_radius

    while remaining_time > 0 and abs(current_vel_x) > VELOCITY_ZERO_THRESHOLD:
        new_x = current_x + current_vel_x * remaining_time

        if new_x < min_center_x:
            time_to_wall = (
                (min_center_x - current_x) / current_vel_x
                if current_vel_x < 0
                else 0
            )
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = min_center_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
            else:
                current_x = new_x
                break
        elif new_x > max_center_x:
            time_to_wall = (
                (max_center_x - current_x) / current_vel_x
                if current_vel_x > 0
                else 0
            )
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = max_center_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
            else:
                current_x = new_x
                break
        else:
            current_x = new_x
            break

    min_x = paddle_width // 2
    max_x = screen_width - paddle_width // 2 - boundary_offset
    predicted_x = max(min_x, min(max_x, current_x))

    # Safety margin для высокоскоростных мячей
    ball_speed = abs(vel_y)
    if ball_speed >= BALL_SPEED_HIGH_THRESHOLD:
        center_x = screen_width / 2
        corrected_x = (
            predicted_x
            + (center_x - predicted_x) * HIGH_SPEED_CORRECTION_FACTOR
        )
        predicted_x = max(min_x, min(max_x, corrected_x))
    elif ball_speed >= BALL_SPEED_MEDIUM_THRESHOLD:
        center_x = screen_width / 2
        corrected_x = (
            predicted_x
            + (center_x - predicted_x) * MEDIUM_SPEED_CORRECTION_FACTOR
        )
        predicted_x = max(min_x, min(max_x, corrected_x))

    return predicted_x


def track_ball_position(
    game_state: GameState, screen_width: int, ball_radius: int
) -> float:
    """Следим за текущей позицией мяча с небольшим упреждением."""
    if game_state is None:
        return screen_width / 2.0

    if not isinstance(screen_width, int) or screen_width <= 0:
        return 400.0

    if not isinstance(ball_radius, int) or ball_radius < 0:
        ball_radius = 8

    ball_x = game_state.ball_position.x
    vel_x = game_state.ball_velocity.x

    prediction_time = PREDICTION_TIME_STEPS
    predicted_x = ball_x + vel_x * prediction_time

    min_x = ball_radius
    max_x = screen_width - ball_radius

    return max(min_x, min(max_x, predicted_x))
