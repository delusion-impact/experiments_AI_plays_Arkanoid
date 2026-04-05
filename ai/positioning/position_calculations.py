"""
Module: position_calculations
Базовые вычисления позиций для платформы.
Ответственность: чистые функции расчёта без побочных эффектов.
"""

import math
from typing import Optional

from ai.game_state import GameState


def predict_landing_position(
    game_state: GameState,
    screen_width: int,
    ball_radius: int,
    boundary_offset: int,
    paddle_width: int
) -> float:
    """
    Точное предсказание X-координаты, где мяч встретится с платформой.
    Исправленная версия с правильным расчетом отскоков от стен.
    Добавлен Safety margin для высокоскоростных мячей.
    """
    ball_x = game_state.ball_position.x
    ball_y = game_state.ball_position.y
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y
    paddle_y = game_state.paddle_position.y

    if vel_y <= 0:
        return ball_x

    paddle_height = 15
    paddle_top = paddle_y - paddle_height / 2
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

    while remaining_time > 0 and abs(current_vel_x) > 0.001:
        new_x = current_x + current_vel_x * remaining_time

        if new_x < min_center_x:
            time_to_wall = (min_center_x - current_x) / current_vel_x if current_vel_x < 0 else 0
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = min_center_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
            else:
                current_x = new_x
                break
        elif new_x > max_center_x:
            time_to_wall = (max_center_x - current_x) / current_vel_x if current_vel_x > 0 else 0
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
    if ball_speed >= 25:
        center_x = screen_width / 2
        correction_factor = 0.08
        corrected_x = predicted_x + (center_x - predicted_x) * correction_factor
        predicted_x = max(min_x, min(max_x, corrected_x))
    elif ball_speed >= 20:
        center_x = screen_width / 2
        correction_factor = 0.04
        corrected_x = predicted_x + (center_x - predicted_x) * correction_factor
        predicted_x = max(min_x, min(max_x, corrected_x))

    return predicted_x


def track_ball_position(
    game_state: GameState,
    screen_width: int,
    ball_radius: int
) -> float:
    """Следим за текущей позицией мяча с небольшим упреждением."""
    ball_x = game_state.ball_position.x
    vel_x = game_state.ball_velocity.x

    prediction_time = 3
    predicted_x = ball_x + vel_x * prediction_time

    min_x = ball_radius
    max_x = screen_width - ball_radius

    return max(min_x, min(max_x, predicted_x))
