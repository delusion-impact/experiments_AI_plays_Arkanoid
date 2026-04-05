"""
Модуль расчёта позиций для малого количества оставшихся кирпичей (1-10 штук).

Содержит логику точного прицеливания когда осталось мало блоков,
в том числе для критического случая одного последнего кирпича.
"""

import math
from typing import Any, Optional

from ai.game_state import GameState
from ai.trajectory.trajectory_prediction import TrajectoryPredictor
from ai.targeting.safety_helpers import ensure_safe_paddle_position


def calculate_precise_position_for_few_bricks(
    landing_x: float,
    game_state: GameState,
    screen_width: int,
    paddle_width: int,
    config: Any,
    trajectory_predictor: TrajectoryPredictor
) -> Optional[float]:
    """
    Вычисляет точную позицию платформы для попадания в оставшиеся блоки (1-10 блоков).

    Args:
        landing_x: X-координата приземления мяча
        game_state: Текущее состояние игры
        screen_width: Ширина экрана
        paddle_width: Ширина платформы
        config: Конфигурация AI
        trajectory_predictor: Предиктор траектории

    Returns:
        Оптимальная X-координата центра платформы или None
    """
    if not game_state or not game_state.remaining_bricks:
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
        return _calculate_fallback_position(
            landing_x, bricks, is_critical,
            paddle_half_width, screen_width, config
        )

    best_position = _find_best_position_by_simulation(
        bricks, is_critical, intersection_point,
        paddle_half_width, screen_width, config,
        trajectory_predictor, game_state
    )

    if best_position is None:
        best_position = _calculate_fallback_position(
            landing_x, bricks, is_critical,
            paddle_half_width, screen_width, config
        )

    if best_position is not None:
        best_position = ensure_safe_paddle_position(
            best_position, landing_x, paddle_half_width,
            screen_width, config.paddle.boundary_offset
        )

    return best_position


def _calculate_fallback_position(
    landing_x: float,
    bricks: list,
    is_critical: bool,
    paddle_half_width: float,
    screen_width: int,
    config: Any
) -> float:
    """Рассчитывает упрощённую позицию когда предсказание траектории не доступно."""
    if is_critical:
        brick = bricks[0]
        brick_x = getattr(brick, "x", 0)
        brick_width = getattr(brick, "width", config.brick.default_width)
        brick_center_x = brick_x + brick_width / 2

        dx = brick_center_x - landing_x
        max_offset = 1.5
        required_offset = max(
            -max_offset, min(max_offset, dx / (paddle_half_width * max_offset))
        )

        optimal_position = landing_x - (required_offset * paddle_half_width)
    else:
        closest_brick = min(
            bricks,
            key=lambda b: (
                game_state.paddle_position.y - getattr(b, "y", 0),
                abs((getattr(b, "x", 0) + getattr(b, "width", 60) / 2) - landing_x),
            ),
        )
        brick_center_x = (
            getattr(closest_brick, "x", 0)
            + getattr(closest_brick, "width", 60) / 2
        )
        dx = brick_center_x - landing_x
        required_offset = max(-1.0, min(1.0, dx / (paddle_half_width * 1.5)))
        optimal_position = landing_x - (required_offset * paddle_half_width)

    min_position = paddle_half_width
    max_position = screen_width - paddle_half_width - config.paddle.boundary_offset
    optimal_position = max(min_position, min(max_position, optimal_position))

    return float(optimal_position)


def _find_best_position_by_simulation(
    bricks: list,
    is_critical: bool,
    intersection_point: Any,
    paddle_half_width: float,
    screen_width: int,
    config: Any,
    trajectory_predictor: TrajectoryPredictor,
    game_state: GameState
) -> Optional[float]:
    """Ищет лучшую позицию платформы через симуляцию траекторий."""
    best_position = None
    best_score = -float("inf")

    for brick in bricks:
        brick_x = getattr(brick, "x", 0)
        brick_y = getattr(brick, "y", 0)
        brick_width = getattr(brick, "width", config.brick.default_width)
        brick_height = getattr(brick, "height", 20)
        brick_center_x = brick_x + brick_width / 2
        brick_center_y = brick_y + brick_height / 2

        dx = brick_center_x - intersection_point.x
        dy = brick_center_y - game_state.paddle_position.y

        if dy <= 0:
            continue

        target_angle = math.atan2(dx, dy)
        max_angle = math.atan2(paddle_half_width, 50)
        normalized_angle = max(-max_angle, min(max_angle, target_angle))
        required_offset = normalized_angle / max_angle if max_angle > 0 else 0

        bounce_x = intersection_point.x - (required_offset * paddle_half_width)
        paddle_position = bounce_x

        min_position = paddle_half_width
        max_position = screen_width - paddle_half_width - config.paddle.boundary_offset
        paddle_position = max(min_position, min(max_position, paddle_position))

        after_bounce_trajectory = trajectory_predictor.predict_after_bounce_trajectory(
            game_state, intersection_point, bounce_x
        )

        hit_confidence = _calculate_hit_confidence(
            after_bounce_trajectory, brick_x, brick_y,
            brick_width, brick_height, config.ball.radius
        )

        if hit_confidence > 0:
            score = _calculate_position_score(
                brick_y, brick_center_x, screen_width,
                hit_confidence, is_critical
            )

            if score > best_score:
                best_score = score
                best_position = paddle_position

    return best_position


def _calculate_hit_confidence(
    trajectory: list,
    brick_x: float,
    brick_y: float,
    brick_width: float,
    brick_height: float,
    ball_radius: float
) -> float:
    """Рассчитывает уверенность в попадании по кирпичу для данной траектории."""
    hit_confidence = 0.0

    for point in trajectory:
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

    return hit_confidence


def _calculate_position_score(
    brick_y: float,
    brick_center_x: float,
    screen_width: int,
    hit_confidence: float,
    is_critical: bool
) -> float:
    """Рассчитывает рейтинг позиции для выбора оптимального варианта."""
    paddle_y = game_state.paddle_position.y
    distance_to_paddle = paddle_y - brick_y
    score = 10000.0 / max(distance_to_paddle, 1)

    if brick_y > 200:
        score += 5000.0

    center_distance = abs(brick_center_x - screen_width // 2)
    score -= center_distance * 0.1

    if is_critical:
        score += hit_confidence * 50000.0
        if hit_confidence > 0.2:
            score += 100000.0

    return score
