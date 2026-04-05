"""
Module: few_bricks_optimizer
Логика точного прицеливания при малом количестве оставшихся блоков.
Ответственность: агрессивное прицеливание для завершения уровня.
"""

import math
from typing import Optional

from ai.game_state import GameState
from ai.trajectory.trajectory_prediction import TrajectoryPredictor


def calculate_precise_position_for_few_bricks(
    game_state: GameState,
    landing_x: float,
    screen_width: int,
    paddle_width: int,
    boundary_offset: int,
    ball_radius: int,
    trajectory_predictor: TrajectoryPredictor
) -> Optional[float]:
    """
    Вычисляет точную позицию платформы для попадания в оставшиеся блоки (1-10 блоков).
    При 1 кубике использует максимально агрессивное прицеливание.
    """
    if not game_state.remaining_bricks:
        return None

    bricks = game_state.remaining_bricks
    bricks_count = len(bricks)

    if bricks_count > 10:
        return None

    is_critical = bricks_count == 1

    paddle_y = game_state.paddle_position.y
    paddle_half_width = paddle_width / 2

    intersection_point = trajectory_predictor.predict_paddle_intersection(
        game_state, paddle_y
    )

    if intersection_point is None:
        return None

    best_position = None
    best_score = -float("inf")

    critical_multiplier = 10.0 if is_critical else 1.0

    for brick in bricks:
        brick_x = getattr(brick, "x", 0)
        brick_y = getattr(brick, "y", 0)
        brick_width = getattr(brick, "width", 60)
        brick_height = getattr(brick, "height", 20)
        brick_center_x = brick_x + brick_width / 2
        brick_center_y = brick_y + brick_height / 2

        dx = brick_center_x - intersection_point.x
        dy = brick_center_y - paddle_y

        if dy <= 0:
            continue

        target_angle = math.atan2(dx, dy)
        max_angle = math.atan2(paddle_half_width, 50)
        normalized_angle = max(-max_angle, min(max_angle, target_angle))
        required_offset = normalized_angle / max_angle if max_angle > 0 else 0

        bounce_x = intersection_point.x - (required_offset * paddle_half_width)

        min_position = paddle_half_width
        max_position = screen_width - paddle_half_width - boundary_offset
        paddle_position = max(min_position, min(max_position, bounce_x))

        after_bounce_trajectory = trajectory_predictor.predict_after_bounce_trajectory(
            game_state, intersection_point, bounce_x
        )

        will_hit = False
        hit_confidence = 0.0

        for point in after_bounce_trajectory:
            if not hasattr(point, "x") or not hasattr(point, "y"):
                continue

            if (
                brick_x - brick_width / 2 - ball_radius
                <= point.x
                <= brick_x + brick_width / 2 + ball_radius
                and brick_y - ball_radius
                <= point.y
                <= brick_y + brick_height + ball_radius
            ):
                will_hit = True
                center_x = brick_x + brick_width / 2
                center_y = brick_y + brick_height / 2
                distance_to_center = math.sqrt(
                    (point.x - center_x) ** 2 + (point.y - center_y) ** 2
                )
                max_distance = math.sqrt(
                    (brick_width / 2 + ball_radius) ** 2
                    + (brick_height / 2 + ball_radius) ** 2
                )
                hit_confidence = max(
                    hit_confidence, 1.0 - (distance_to_center / max_distance)
                )
                break

        if is_critical and not will_hit:
            min_distance_to_brick = float("inf")
            for point in after_bounce_trajectory:
                if not hasattr(point, "x") or not hasattr(point, "y"):
                    continue
                closest_x = max(brick_x, min(point.x, brick_x + brick_width))
                closest_y = max(brick_y, min(point.y, brick_y + brick_height))
                distance = math.sqrt(
                    (point.x - closest_x) ** 2 + (point.y - closest_y) ** 2
                )
                min_distance_to_brick = min(min_distance_to_brick, distance)

            if min_distance_to_brick <= 30:
                will_hit = True
                hit_confidence = max(0.3, 1.0 - (min_distance_to_brick / 30.0))

        if will_hit:
            distance_to_paddle = paddle_y - brick_y
            score = 10000.0 / max(distance_to_paddle, 1)

            if brick_y > 200:
                score += 5000.0

            center_distance = abs(brick_center_x - screen_width // 2)
            score -= center_distance * 0.1

            if is_critical:
                score *= critical_multiplier
                score += hit_confidence * 50000.0
                if hit_confidence > 0.2:
                    score += 100000.0

            if score > best_score:
                best_score = score
                best_position = paddle_position

    return best_position
