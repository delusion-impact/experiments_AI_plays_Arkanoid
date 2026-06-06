"""
Module: ball_simulation
Симуляция физики движения мяча и отскоков.
Ответственность: чистая физика без зависимостей от кэша и стратегий.
"""

import math
import random
from typing import Any, Dict, List, Optional, Tuple

from ai.game_state import GameState, Point

BALL_RADIUS = 8
PADDLE_HEIGHT = 15
MIN_VELOCITY_THRESHOLD: float = 0.1
PADDLE_ZONE_CENTER_K: float = 0.20
PADDLE_ZONE_OUTER_K: float = 0.70
VELOCITY_ZERO_THRESHOLD: float = 0.001
DEFAULT_BRICK_WIDTH: int = 60
DEFAULT_BRICK_HEIGHT: int = 20


def simulate_ball_trajectory(
    game_state: GameState, max_points: int, screen_width: int, screen_height: int
) -> List[Point]:
    """Симулировать полную траекторию движения мяча"""
    trajectory = []
    sim_ball = Point(game_state.ball_position.x, game_state.ball_position.y)
    sim_vel = Point(game_state.ball_velocity.x, game_state.ball_velocity.y)
    sim_bricks = _prepare_bricks_simulation(game_state)
    ball_speed = game_state.ball_speed

    paddle_x = game_state.paddle_position.x
    paddle_y = game_state.paddle_position.y
    paddle_width = game_state.paddle_width

    bricks_count = len(game_state.remaining_bricks) if game_state.remaining_bricks else 50

    for _ in range(max_points):
        trajectory.append(Point(sim_ball.x, sim_ball.y))

        next_x = sim_ball.x + sim_vel.x
        next_y = sim_ball.y + sim_vel.y

        next_x, sim_vel.x = _handle_wall_bounce_x(next_x, sim_vel.x, screen_width)
        next_y, sim_vel.y = _handle_wall_bounce_y(next_y, sim_vel.y)

        hit, next_x, next_y, sim_vel = _handle_paddle_collision(
            next_x, next_y, sim_vel, paddle_x, paddle_y, paddle_width, screen_width, ball_speed, bricks_count
        )

        sim_bricks, sim_vel.y = _handle_brick_collisions(
            next_x, next_y, sim_bricks, sim_vel.y
        )

        sim_ball = Point(next_x, next_y)

        if next_y >= screen_height:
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

    final_x = max(BALL_RADIUS, min(max_x - BALL_RADIUS, final_x))
    return Point(int(final_x), int(paddle_y))


def _prepare_bricks_simulation(game_state: GameState) -> List[Dict[str, Any]]:
    """Подготовить список блоков для симуляции"""
    sim_bricks = []
    if not game_state.remaining_bricks:
        return sim_bricks

    for brick in game_state.remaining_bricks:
        brick_left = getattr(brick, "left", getattr(brick, "x", 0))
        brick_right = getattr(
            brick,
            "right",
            brick_left + getattr(brick, "width", DEFAULT_BRICK_WIDTH),
        )
        brick_top = getattr(brick, "top", getattr(brick, "y", 0))
        brick_bottom = getattr(
            brick,
            "bottom",
            brick_top + getattr(brick, "height", DEFAULT_BRICK_HEIGHT),
        )
        sim_bricks.append(
            {
                "left": brick_left,
                "right": brick_right,
                "top": brick_top,
                "bottom": brick_bottom,
            }
        )

    return sim_bricks


def _handle_wall_bounce_x(
    pos_x: float, vel_x: float, screen_width: int
) -> Tuple[float, float]:
    """Обработать отскок от боковых стен (с учётом радиуса мяча)"""
    min_x = BALL_RADIUS
    max_x = screen_width - BALL_RADIUS
    if pos_x <= min_x or pos_x >= max_x:
        vel_x *= -1
        pos_x = max(min_x, min(max_x, pos_x))
    return pos_x, vel_x


def _handle_wall_bounce_y(pos_y: float, vel_y: float) -> Tuple[float, float]:
    """Обработать отскок от верхней стены (с учётом радиуса мяча)"""
    if pos_y <= BALL_RADIUS:
        vel_y *= -1
        pos_y = max(BALL_RADIUS, pos_y)
    return pos_y, vel_y


def _handle_brick_collisions(
    next_x: float, next_y: float, sim_bricks: List[Dict[str, Any]], vel_y: float
) -> Tuple[List[Dict[str, Any]], float]:
    """Обработать столкновения мяча с блоками"""
    if not sim_bricks:
        return sim_bricks, vel_y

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
            distance_to_brick = math.sqrt(
                (next_x - closest_x) ** 2 + (next_y - closest_y) ** 2
            )

            if center_in_brick or distance_to_brick <= BALL_RADIUS:
                vel_y *= -1
                sim_bricks.remove(brick_data)
                break

    return sim_bricks, vel_y


def _handle_paddle_collision(
    next_x: float, next_y: float, sim_vel: Point,
    paddle_x: float, paddle_y: float, paddle_width: int, screen_width: int,
    ball_speed: int = 5, bricks_count: int = 50
) -> Tuple[bool, float, float, Point]:
    """
    Обработать столкновение мяча с платформой в симуляции траектории.
    ✅ ПОЛНОСТЬЮ СОВПАДАЕТ С game_loop_physics_paddle.py handle_paddle_top_bounce.
    
    Все этапы расчёта vel_x/vel_y повторяют игровую физику:
    1. vel_x = int(offset * ball_speed)
    2. min_horizontal_speed — если vel_x слишком мал, форсируем
    3. clamp vel_x = max(-ball_speed, min(ball_speed, vel_x))
    4. vel_y = -ball_speed (всегда полная скорость вверх)
    
    Returns: (hit, next_x, next_y, sim_vel)
    """
    if sim_vel.y <= 0:
        return False, next_x, next_y, sim_vel

    # game_state.paddle_position = (paddle.rect.centerx, paddle.rect.centery)
    # Convert center coords to rect edges to match actual game collision physics
    paddle_rect_left = paddle_x - paddle_width // 2
    paddle_rect_top = paddle_y - PADDLE_HEIGHT // 2
    paddle_rect_right = paddle_x + paddle_width // 2
    paddle_rect_bottom = paddle_y + PADDLE_HEIGHT // 2

    ball_bottom = next_y + BALL_RADIUS
    ball_top = next_y - BALL_RADIUS

    if ball_bottom < paddle_rect_top or ball_top > paddle_rect_bottom:
        return False, next_x, next_y, sim_vel

    edge_tolerance = 8

    if paddle_rect_left - edge_tolerance <= next_x <= paddle_rect_right + edge_tolerance:
        paddle_center = paddle_x
        relative_offset = (next_x - paddle_center) / (paddle_width / 2)
        relative_offset = max(-0.88, min(0.88, relative_offset))

        # Этап 1: базовый vel_x — зоны платформы (RED/CENTER/BLUE)
        zone_half = paddle_width / 6
        if relative_offset < -zone_half:
            sim_vel.x = -int(ball_speed * PADDLE_ZONE_OUTER_K)
        elif relative_offset > zone_half:
            sim_vel.x = int(ball_speed * PADDLE_ZONE_OUTER_K)
        else:
            direction = 1 if relative_offset >= 0 else -1
            sim_vel.x = direction * int(ball_speed * PADDLE_ZONE_CENTER_K)

        # Этап 2: min_horizontal_speed — адаптивный: увеличивается при малом кол-ве блоков
        brick_ratio = 1 - bricks_count / 50 if bricks_count > 0 else 1
        min_horizontal_speed = max(2, int(ball_speed * (0.5 + 0.3 * brick_ratio)))
        if abs(sim_vel.x) < min_horizontal_speed:
            # Идентично game: direction = 1 if offset >= 0 else -1
            should_go_right = relative_offset >= 0
            sim_vel.x = min_horizontal_speed if should_go_right else -min_horizontal_speed
            sim_vel.x += random.choice([-1, 0, 1])

        # Этап 3: clamp vel_x = max(-ball_speed, min(ball_speed, vel_x))
        # Идентично game: max_horizontal = ball.get_speed()
        sim_vel.x = max(-ball_speed, min(ball_speed, sim_vel.x))

        # Этап 4: vel_y = -ball_speed — идентично game: ball.vel_y = -ball.get_speed()
        sim_vel.y = -ball_speed

        next_y = paddle_rect_top - BALL_RADIUS

        return True, next_x, next_y, sim_vel

    return False, next_x, next_y, sim_vel
