"""
Module: trajectory_simulation_functions
Чистые функции симуляции движения мяча.
Ответственность: физические расчёты без состояния и побочных эффектов.
"""

import math
from typing import Dict, List, Optional, Tuple

from ai.game_state import GameState, Point

BALL_RADIUS = 8


def simulate_trajectory(
    game_state: GameState, max_points: int, screen_width: int, screen_height: int
) -> List[Point]:
    """Симулирует траекторию мяча"""
    trajectory = []
    sim_ball = Point(game_state.ball_position.x, game_state.ball_position.y)
    sim_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)

    sim_bricks = _create_bricks_copy(game_state)

    for _ in range(max_points):
        trajectory.append(Point(sim_ball.x, sim_ball.y))

        next_x = sim_ball.x + sim_vel.x
        next_y = sim_ball.y + sim_vel.y

        # Отскок от стен
        if next_x <= 0 or next_x >= screen_width:
            sim_vel.x *= -1
            next_x = max(0, min(screen_width, next_x))

        if next_y <= 0:
            sim_vel.y *= -1
            next_y = max(0, next_y)

        # Столкновение с блоками
        if sim_bricks:
            next_x, next_y, sim_vel = _handle_brick_collision(
                sim_bricks, next_x, next_y, sim_vel
            )

        sim_ball = Point(next_x, next_y)

        if next_y >= screen_height:
            break

    return trajectory


def simulate_intersection(
    game_state: GameState, paddle_y: float, screen_width: int
) -> Optional[Point]:
    """Симулирует движение до платформы"""
    ball_x = game_state.ball_position.x
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y

    if abs(vel_y) < 0.1 or vel_y <= 0:
        return None

    time_to_paddle = (paddle_y - game_state.ball_position.y) / vel_y
    if time_to_paddle <= 0 or time_to_paddle > 1000:
        return None

    min_x = BALL_RADIUS
    max_x = screen_width - BALL_RADIUS

    current_x = ball_x
    current_vel_x = vel_x
    remaining_time = time_to_paddle
    bounce_count = 0
    max_bounces = 3

    while (
        remaining_time > 0 and abs(current_vel_x) > 0.001 and bounce_count < max_bounces
    ):
        new_x = current_x + current_vel_x * remaining_time

        if new_x < min_x:
            time_to_wall = (
                (min_x - current_x) / current_vel_x if current_vel_x < 0 else 0
            )
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = min_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
                bounce_count += 1
            else:
                current_x = new_x
                break
        elif new_x > max_x:
            time_to_wall = (
                (max_x - current_x) / current_vel_x if current_vel_x > 0 else 0
            )
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = max_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
                bounce_count += 1
            else:
                current_x = new_x
                break
        else:
            current_x = new_x
            break

    return Point(int(current_x), int(paddle_y))


def _create_bricks_copy(game_state: GameState) -> List[Dict]:
    """Создает копию списка блоков для симуляции"""
    sim_bricks = []
    if not game_state.remaining_bricks:
        return sim_bricks

    for brick in game_state.remaining_bricks:
        brick_data = {
            "left": getattr(brick, "left", getattr(brick, "x", 0)),
            "right": getattr(
                brick,
                "right",
                getattr(brick, "left", getattr(brick, "x", 0))
                + getattr(brick, "width", 60),
            ),
            "top": getattr(brick, "top", getattr(brick, "y", 0)),
            "bottom": getattr(
                brick,
                "bottom",
                getattr(brick, "top", getattr(brick, "y", 0))
                + getattr(brick, "height", 20),
            ),
        }
        sim_bricks.append(brick_data)

    return sim_bricks


def _handle_brick_collision(
    sim_bricks: List[Dict], next_x: float, next_y: float, sim_vel: Point
) -> Tuple[float, float, Point]:
    """Обрабатывает столкновение с блоками"""
    for brick_data in sim_bricks[:]:
        brick_left = brick_data["left"]
        brick_right = brick_data["right"]
        brick_top = brick_data["top"]
        brick_bottom = brick_data["bottom"]

        if (
            brick_left - BALL_RADIUS <= next_x <= brick_right + BALL_RADIUS
            and brick_top - BALL_RADIUS <= next_y <= brick_bottom + BALL_RADIUS
        ):
            center_in_brick = (
                brick_left <= next_x <= brick_right
                and brick_top <= next_y <= brick_bottom
            )
            closest_x = max(brick_left, min(next_x, brick_right))
            closest_y = max(brick_top, min(next_y, brick_bottom))
            distance = math.sqrt((next_x - closest_x) ** 2 + (next_y - closest_y) ** 2)

            if center_in_brick or distance <= BALL_RADIUS:
                sim_vel.y *= -1
                sim_bricks.remove(brick_data)
                break

    return next_x, next_y, sim_vel
