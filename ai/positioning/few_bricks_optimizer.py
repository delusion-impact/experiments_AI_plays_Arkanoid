"""
Module: few_bricks_optimizer
Логика точного прицеливания при малом количестве оставшихся блоков.
Ответственность: агрессивное прицеливание для завершения уровня.
"""

import math
from typing import Optional

from ..game_state import GameState
from ..trajectory.trajectory_prediction import TrajectoryPredictor

# Константы оптимизатора малого количества блоков
MAX_BRICKS_COUNT: int = 10
CRITICAL_BRICK_COUNT: int = 1

# Константы размеров блоков
DEFAULT_BRICK_WIDTH: int = 60
DEFAULT_BRICK_HEIGHT: int = 20

# Константы расчёта угла
ANGLE_CALCULATION_DISTANCE: int = 50

# Константы допусков попадания
MISS_DISTANCE_THRESHOLD: int = 30
MIN_HIT_CONFIDENCE: float = 0.3
CRITICAL_HIT_CONFIDENCE: float = 0.2

# Константы весов скоринга
CRITICAL_SCORE_MULTIPLIER: float = 10.0
BASE_HIT_SCORE: float = 10000.0
LOW_BRICK_BONUS_SCORE: float = 5000.0
CENTER_PENALTY_FACTOR: float = 0.1
CRITICAL_HIT_BONUS_SCORE: float = 50000.0
CRITICAL_SPECIAL_BONUS: float = 100000.0

# Порог высоты блока для бонуса
LOW_BRICK_THRESHOLD: int = 200


def calculate_precise_position_for_few_bricks(
    game_state: GameState,
    landing_x: float,
    screen_width: int,
    paddle_width: int,
    boundary_offset: int,
    ball_radius: int,
    trajectory_predictor: TrajectoryPredictor,
) -> Optional[float]:
    """
    Вычисляет точную позицию платформы для попадания в оставшиеся блоки (1-10 блоков).
    При 1 кубике использует максимально агрессивное прицеливание.
    """
    if not game_state.remaining_bricks:
        return None

    bricks = game_state.remaining_bricks
    bricks_count = len(bricks)

    if bricks_count > MAX_BRICKS_COUNT:
        return None

    is_critical = bricks_count == CRITICAL_BRICK_COUNT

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
        brick_width = getattr(brick, "width", DEFAULT_BRICK_WIDTH)
        brick_height = getattr(brick, "height", DEFAULT_BRICK_HEIGHT)
        brick_center_x = brick_x + brick_width / 2
        brick_center_y = brick_y + brick_height / 2

        dx = brick_center_x - intersection_point.x
        dy = brick_center_y - paddle_y

        if dy <= 0:
            continue

        target_angle = math.atan2(dx, dy)
        max_angle = math.atan2(paddle_half_width, ANGLE_CALCULATION_DISTANCE)
        normalized_angle = max(-max_angle, min(max_angle, target_angle))
        required_offset = normalized_angle / max_angle if max_angle > 0 else 0

        bounce_x = intersection_point.x - (required_offset * paddle_half_width)

        min_position = paddle_half_width
        max_position = screen_width - paddle_half_width - boundary_offset
        paddle_position = max(min_position, min(max_position, bounce_x))

        after_bounce_trajectory = (
            trajectory_predictor.predict_after_bounce_trajectory(
                game_state,
                intersection_point,
                intersection_point.x,
                paddle_center_x=paddle_position,
            )
        )

        will_hit = False
        hit_confidence = 0.0

        for point in after_bounce_trajectory:
            if not hasattr(point, "x") or not hasattr(point, "y"):
                continue

            brick_left = brick_x
            brick_right = brick_x + brick_width
            if (
                brick_left - ball_radius
                <= point.x
                <= brick_right + ball_radius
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

            if min_distance_to_brick <= MISS_DISTANCE_THRESHOLD:
                will_hit = True
                hit_confidence = max(
                    MIN_HIT_CONFIDENCE,
                    1.0 - (min_distance_to_brick / MISS_DISTANCE_THRESHOLD),
                )

        if will_hit:
            distance_to_paddle = paddle_y - brick_y
            score = BASE_HIT_SCORE / max(distance_to_paddle, 1)

            if brick_y > LOW_BRICK_THRESHOLD:
                score += LOW_BRICK_BONUS_SCORE

            center_distance = abs(brick_center_x - screen_width // 2)
            score -= center_distance * CENTER_PENALTY_FACTOR

            if is_critical:
                score *= critical_multiplier
                score += hit_confidence * CRITICAL_HIT_BONUS_SCORE
                if hit_confidence > CRITICAL_HIT_CONFIDENCE:
                    score += CRITICAL_SPECIAL_BONUS

            if score > best_score:
                best_score = score
                best_position = paddle_position

    return best_position
