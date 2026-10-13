"""
Module: trajectory_simulation_functions
Чистые функции симуляции движения мяча.
Ответственность: физические расчёты без состояния и побочных эффектов.
"""

import logging
from typing import List, Optional, Tuple

from game.game_config import PADDLE_HEIGHT

from ..game_state import GameState, Point
from .brick_utils import BrickSimulation

BALL_RADIUS = 8

_sim_logger = logging.getLogger("trajectory_sim_functions")


def simulate_trajectory(
    game_state: GameState,
    max_points: int,
    screen_width: int,
    screen_height: int,
) -> List[Point]:
    """Симулирует траекторию мяча"""
    _sim_logger.debug(
        "[SIM START] ball=(%.0f,%.0f) vel=(%.0f,%.0f) paddle=(%.0f,%.0f) bricks=%d",
        game_state.ball_position.x,
        game_state.ball_position.y,
        game_state.ball_velocity.x,
        game_state.ball_velocity.y,
        game_state.paddle_position.x,
        game_state.paddle_position.y,
        len(game_state.remaining_bricks) if game_state.remaining_bricks else 0,
    )

    trajectory = []
    sim_ball = Point(game_state.ball_position.x, game_state.ball_position.y)
    sim_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)

    sim_bricks = BrickSimulation(game_state.remaining_bricks)
    paddle_y = game_state.paddle_position.y

    for step_idx in range(max_points):
        next_x = sim_ball.x + sim_vel.x
        next_y = sim_ball.y + sim_vel.y

        # ПРЕДВАРИТЕЛЬНАЯ ПРОВЕРКА: пересечёт ли мяч платформу на этом шаге
        if sim_vel.y > 0:
            current_bottom = sim_ball.y + BALL_RADIUS
            next_bottom = next_y + BALL_RADIUS

            paddle_bottom = paddle_y + PADDLE_HEIGHT

            if (current_bottom < paddle_bottom) and (next_bottom > paddle_y):
                distance_to_paddle = paddle_y - current_bottom
                step_distance_y = next_bottom - current_bottom
                t = distance_to_paddle / step_distance_y

                exact_x = sim_ball.x + sim_vel.x * t
                exact_y = paddle_y - BALL_RADIUS

                # paddle_position.x = paddle.rect.centerx (ЦЕНТР!)
                paddle_center_x = game_state.paddle_position.x
                paddle_left = paddle_center_x - game_state.paddle_width // 2
                paddle_right = paddle_center_x + game_state.paddle_width // 2

                edge_tolerance = 8
                paddle_hit = (
                    paddle_left - edge_tolerance
                    <= exact_x
                    <= paddle_right + edge_tolerance
                )

                if paddle_hit:
                    _sim_logger.debug(
                        "[SIM PADDLE] step=%d hit x=%.0f paddle=[%.0f..%.0f]",
                        step_idx,
                        exact_x,
                        paddle_left,
                        paddle_right,
                    )

                    sim_ball = Point(exact_x, exact_y)

                    # Отскок — идентично game_loop_physics_paddle.py
                    gs_ball_speed = game_state.ball_speed
                    sim_vel.y = -gs_ball_speed

                    relative_offset = (exact_x - paddle_center_x) / (
                        game_state.paddle_width / 2
                    )
                    relative_offset = max(-0.88, min(0.88, relative_offset))

                    PZ_CENTER_K = 0.20
                    PZ_OUTER_K = 0.60
                    abs_offset = abs(relative_offset)
                    k = PZ_CENTER_K + (abs_offset / 0.88) * (
                        PZ_OUTER_K - PZ_CENTER_K
                    )
                    direction = 1 if relative_offset >= 0 else -1
                    sim_vel.x = direction * int(gs_ball_speed * k)

                    next_x = exact_x + sim_vel.x
                    next_y = exact_y + sim_vel.y

                    _sim_logger.debug(
                        "[SIM PADDLE BOUNCE] step=%d pos=(%.0f,%.0f) vel=(%.0f,%.0f)",
                        step_idx,
                        exact_x,
                        exact_y,
                        sim_vel.x,
                        sim_vel.y,
                    )
                    continue
                else:
                    _sim_logger.debug(
                        "[SIM PADDLE MISS] step=%d x=%.0f paddle=[%.0f..%.0f]",
                        step_idx,
                        exact_x,
                        paddle_left,
                        paddle_right,
                    )

        # Добавляем текущую точку (кроме шага с отскоком от платформы)
        trajectory.append(Point(sim_ball.x, sim_ball.y))

        # Обработка отскока от боковых стен — с учётом BALL_RADIUS (как в
        # PyGameBall.update)
        min_x = BALL_RADIUS
        max_x = screen_width - BALL_RADIUS
        if next_x <= min_x:
            next_x = min_x
            sim_vel.x *= -1
        elif next_x >= max_x:
            next_x = max_x
            sim_vel.x *= -1

        # Обработка отскока от потолка — с учётом BALL_RADIUS
        if next_y <= BALL_RADIUS:
            next_y = BALL_RADIUS
            sim_vel.y *= -1

        # Столкновение с блоками (как в игре — только flip vel_y, без коррекции
        # позиции)
        if sim_bricks.remaining:
            next_x, next_y, sim_vel = _handle_brick_collision(
                sim_bricks, next_x, next_y, sim_vel
            )

        sim_ball = Point(next_x, next_y)

        if next_y >= screen_height:
            _sim_logger.debug(
                "[SIM LOST] step=%d pos=(%.0f,%.0f) traj_len=%d",
                step_idx,
                next_x,
                next_y,
                len(trajectory),
            )
            break
    else:
        _sim_logger.debug(
            "[SIM END] max_points=%d reached, traj_len=%d",
            max_points,
            len(trajectory),
        )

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
        remaining_time > 0
        and abs(current_vel_x) > 0.001
        and bounce_count < max_bounces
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


def _handle_brick_collision(
    sim_bricks: BrickSimulation, next_x: float, next_y: float, sim_vel: Point
) -> Tuple[float, float, Point]:
    """Обрабатывает столкновение с блоками (векторно через NumPy).

    Поведение соответствует реальной игре (game_loop_physics_bricks.py):
    - Только flip vel_y (ball.bounce_vertical)
    - Без коррекции позиции мяча
    """
    if sim_bricks.remaining == 0:
        return next_x, next_y, sim_vel

    hit_index = sim_bricks.hit_index(next_x, next_y, BALL_RADIUS)
    if hit_index < 0:
        return next_x, next_y, sim_vel

    _sim_logger.debug(
        "[SIM BRICK] pos=(%.0f,%.0f) vel=(%.0f,%.0f)",
        next_x,
        next_y,
        sim_vel.x,
        sim_vel.y,
    )
    sim_vel.y *= -1
    sim_bricks.remove(hit_index)
    return next_x, next_y, sim_vel
