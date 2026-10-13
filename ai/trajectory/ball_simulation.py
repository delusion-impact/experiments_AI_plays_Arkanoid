"""
Module: ball_simulation
Симуляция физики движения мяча и отскоков.
Ответственность: чистая физика без зависимостей от кэша и стратегий.
"""

import logging
import math
from typing import List, Optional, Tuple

from ..game_state import GameState, Point
from .brick_utils import BrickSimulation

_sim_logger = logging.getLogger("trajectory_sim")

BALL_RADIUS = 8
PADDLE_HEIGHT = 15
MIN_VELOCITY_THRESHOLD: float = 0.1
PADDLE_ANGLE_RIGHT_CENTER: float = 89.0
PADDLE_ANGLE_RIGHT_EDGE: float = 28.0
PADDLE_ANGLE_LEFT_CENTER: float = 91.0
PADDLE_ANGLE_LEFT_EDGE: float = 152.0
PADDLE_ANGLE_SPAN: float = 61.0
PADDLE_OFFSET_MAX: float = 0.88
PADDLE_CENTER_GAP: float = 0.01
VELOCITY_ZERO_THRESHOLD: float = 0.001


def simulate_ball_trajectory(
    game_state: GameState,
    max_points: int,
    screen_width: int,
    screen_height: int,
) -> List[Point]:
    trajectory = []
    sim_ball = Point(game_state.ball_position.x, game_state.ball_position.y)
    sim_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)
    sim_bricks = BrickSimulation(game_state.remaining_bricks)
    ball_speed = game_state.ball_speed

    paddle_x = game_state.paddle_position.x
    paddle_y = game_state.paddle_position.y
    paddle_width = game_state.paddle_width

    paddle_vel_x = getattr(game_state, "paddle_velocity_x", 0.0)

    _sim_logger.debug(
        "[SIM START] ball=(%.0f,%.0f) vel=(%.0f,%.0f) paddle=(%.0f,%.0f) "
        "paddle_vel_x=%.1f bricks=%d ball_speed=%d",
        sim_ball.x,
        sim_ball.y,
        sim_vel.x,
        sim_vel.y,
        paddle_x,
        paddle_y,
        paddle_vel_x,
        sim_bricks.remaining,
        ball_speed,
    )

    for step_idx in range(max_points):
        trajectory.append(Point(sim_ball.x, sim_ball.y))

        next_x = sim_ball.x + sim_vel.x
        next_y = sim_ball.y + sim_vel.y

        next_x, sim_vel.x = _handle_wall_bounce_x(
            next_x, sim_vel.x, screen_width
        )
        next_y, sim_vel.y = _handle_wall_bounce_y(next_y, sim_vel.y)

        # Paddle teleports (>2000px/frame), so constant-velocity feed-forward
        # is invalid and previously destabilised the landing prediction
        # (amplified paddle_vel_x by ~1000s of px). The ball's pre-contact
        # path is independent of the paddle x, so keep it fixed.
        paddle_x_est = paddle_x

        hit, next_x, next_y, sim_vel = _handle_paddle_collision(
            next_x,
            next_y,
            sim_vel,
            paddle_x_est,
            paddle_y,
            paddle_width,
            screen_width,
            ball_speed,
        )
        if hit:
            _sim_logger.debug(
                "[SIM BOUNCE] step=%d pos=(%.0f,%.0f) vel=(%.0f,%.0f) "
                "paddle_x_est=%.0f bricks_left=%d",
                step_idx,
                next_x,
                next_y,
                sim_vel.x,
                sim_vel.y,
                paddle_x_est,
                sim_bricks.remaining,
            )

        bricks_before = sim_bricks.remaining
        sim_bricks, sim_vel.y = _handle_brick_collisions(
            next_x, next_y, sim_bricks, sim_vel.y
        )
        if sim_bricks.remaining < bricks_before:
            _sim_logger.debug(
                "[SIM BRICK HIT] step=%d pos=(%.0f,%.0f) vel=(%.0f,%.0f) bricks_left=%d",
                step_idx,
                next_x,
                next_y,
                sim_vel.x,
                sim_vel.y,
                sim_bricks.remaining,
            )

        sim_ball = Point(next_x, next_y)

        if next_y >= screen_height:
            _sim_logger.debug(
                "[SIM LOST] step=%d pos=(%.0f,%.0f) vel=(%.0f,%.0f) traj_len=%d",
                step_idx,
                next_x,
                next_y,
                sim_vel.x,
                sim_vel.y,
                len(trajectory),
            )
            break

    return trajectory


def calculate_simple_intersection(
    game_state: GameState, paddle_y: float, screen_width: int
) -> Optional[Point]:
    """Упрощённый расчёт пересечения без проверки блоков"""
    if game_state.ball_velocity.y <= 0:
        return None

    ball_x = game_state.ball_position.x
    ball_y = game_state.ball_position.y
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y

    if abs(vel_y) < MIN_VELOCITY_THRESHOLD:
        return None

    time_to_paddle = (paddle_y - ball_y) / vel_y
    if time_to_paddle <= 0:
        return None

    min_x = BALL_RADIUS
    max_x = screen_width - BALL_RADIUS

    current_x = ball_x
    current_vel_x = vel_x
    remaining_time = time_to_paddle

    while remaining_time > 0 and abs(current_vel_x) > VELOCITY_ZERO_THRESHOLD:
        new_x = current_x + current_vel_x * remaining_time

        if new_x < min_x:
            time_to_wall = (
                (min_x - current_x) / current_vel_x if current_vel_x < 0 else 0
            )
            if time_to_wall > 0 and time_to_wall < remaining_time:
                current_x = min_x
                remaining_time -= time_to_wall
                current_vel_x = -current_vel_x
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
            else:
                current_x = new_x
                break
        else:
            current_x = new_x
            break

    return Point(int(current_x), int(paddle_y))


def calculate_ultra_fast_intersection(
    game_state: GameState, paddle_y: float, screen_width: int
) -> Optional[Point]:
    """Максимально быстрый расчёт для очень высоких скоростей"""
    if game_state.ball_velocity.y <= 0:
        return None

    ball_x = game_state.ball_position.x
    ball_y = game_state.ball_position.y
    vel_x = game_state.ball_velocity.x
    vel_y = game_state.ball_velocity.y

    if abs(vel_y) < MIN_VELOCITY_THRESHOLD:
        return None

    time_to_paddle = (paddle_y - ball_y) / vel_y
    if time_to_paddle <= 0:
        return None

    min_x = BALL_RADIUS
    max_x = screen_width - BALL_RADIUS

    final_x = ball_x + vel_x * time_to_paddle

    if final_x < min_x:
        distance_to_wall = ball_x - min_x
        time_to_wall = distance_to_wall / abs(vel_x) if vel_x < 0 else 0
        if time_to_wall > 0 and time_to_wall < time_to_paddle:
            remaining_time = time_to_paddle - time_to_wall
            reflected_x = min_x + abs(vel_x) * remaining_time
            if reflected_x > max_x:
                excess = reflected_x - max_x
                final_x = max_x - excess
            else:
                final_x = reflected_x
    elif final_x > max_x:
        distance_to_wall = max_x - ball_x
        time_to_wall = distance_to_wall / vel_x if vel_x > 0 else 0
        if time_to_wall > 0 and time_to_wall < time_to_paddle:
            remaining_time = time_to_paddle - time_to_wall
            reflected_x = max_x - abs(vel_x) * remaining_time
            if reflected_x < min_x:
                excess = min_x - reflected_x
                final_x = min_x + excess
            else:
                final_x = reflected_x

    final_x = max(BALL_RADIUS, min(max_x, final_x))
    return Point(int(final_x), int(paddle_y))


def _handle_wall_bounce_x(
    pos_x: float, vel_x: float, screen_width: int
) -> Tuple[float, float]:
    """Обработать отскок от боковых стен (с учётом радиуса мяча)"""
    min_x = BALL_RADIUS
    max_x = screen_width - BALL_RADIUS
    if pos_x < min_x or pos_x > max_x:
        vel_x *= -1
        pos_x = max(min_x, min(max_x, pos_x))
    return pos_x, vel_x


def _handle_wall_bounce_y(pos_y: float, vel_y: float) -> Tuple[float, float]:
    """Обработать отскок от верхней стены (с учётом радиуса мяча)"""
    if pos_y < BALL_RADIUS:
        vel_y *= -1
        pos_y = max(BALL_RADIUS, pos_y)
    return pos_y, vel_y


def _handle_brick_collisions(
    next_x: float,
    next_y: float,
    sim_bricks: BrickSimulation,
    vel_y: float,
) -> Tuple[BrickSimulation, float]:
    """Обработать столкновения мяча с блоками (векторно через NumPy).

    Одна векторная операция вместо цикла по всем блокам на каждом шаге —
    устраняет квадратичный O(n×m) Python-overhead полной симуляции.
    """
    if sim_bricks.remaining == 0:
        return sim_bricks, vel_y

    hit_index = sim_bricks.hit_index(next_x, next_y, BALL_RADIUS)
    if hit_index < 0:
        return sim_bricks, vel_y

    _sim_logger.debug(
        "[SIM BRICK HIT] pos=(%.0f,%.0f) vel_y=%.0f->%.0f bricks_left=%d",
        next_x,
        next_y,
        vel_y,
        -vel_y,
        sim_bricks.remaining - 1,
    )
    vel_y *= -1
    sim_bricks.remove(hit_index)
    return sim_bricks, vel_y


def _handle_paddle_collision(
    next_x: float,
    next_y: float,
    sim_vel: Point,
    paddle_x: float,
    paddle_y: float,
    paddle_width: int,
    screen_width: int,
    ball_speed: int = 5,
) -> Tuple[bool, float, float, Point]:
    if sim_vel.y <= 0:
        return False, next_x, next_y, sim_vel

    paddle_rect_left = paddle_x - paddle_width // 2
    paddle_rect_top = paddle_y - PADDLE_HEIGHT // 2
    paddle_rect_right = paddle_x + paddle_width // 2
    paddle_rect_bottom = paddle_y + PADDLE_HEIGHT // 2

    ball_bottom = next_y + BALL_RADIUS
    ball_top = next_y - BALL_RADIUS

    tunnel_tolerance = abs(sim_vel.y)
    if ball_bottom < paddle_rect_top - tunnel_tolerance:
        return False, next_x, next_y, sim_vel
    if ball_top > paddle_rect_bottom:
        return False, next_x, next_y, sim_vel

    edge_tolerance = 8

    if (
        paddle_rect_left - edge_tolerance
        <= next_x
        <= paddle_rect_right + edge_tolerance
    ):
        paddle_center = paddle_x
        relative_offset = (next_x - paddle_center) / (paddle_width / 2)
        relative_offset = max(
            -PADDLE_OFFSET_MAX, min(PADDLE_OFFSET_MAX, relative_offset)
        )

        abs_offset = abs(relative_offset)

        if relative_offset >= PADDLE_CENTER_GAP:
            angle_deg = (
                PADDLE_ANGLE_RIGHT_CENTER
                - (abs_offset / PADDLE_OFFSET_MAX) * PADDLE_ANGLE_SPAN
            )
        elif relative_offset <= -PADDLE_CENTER_GAP:
            angle_deg = PADDLE_ANGLE_LEFT_CENTER + (
                abs_offset / PADDLE_OFFSET_MAX
            ) * (PADDLE_ANGLE_LEFT_EDGE - PADDLE_ANGLE_LEFT_CENTER)
        else:
            angle_deg = (
                PADDLE_ANGLE_RIGHT_CENTER
                if sim_vel.x >= 0
                else PADDLE_ANGLE_LEFT_CENTER
            )

        angle_rad = math.radians(angle_deg)
        dir_x = math.cos(angle_rad)
        dir_y = -math.sin(angle_rad)

        sim_vel.x = round(dir_x * ball_speed)
        sim_vel.y = round(dir_y * ball_speed)

        if sim_vel.y >= 0:
            sim_vel.y = -max(1, int(ball_speed))

        next_y = paddle_rect_top - BALL_RADIUS

        return True, next_x, next_y, sim_vel

    return False, next_x, next_y, sim_vel
