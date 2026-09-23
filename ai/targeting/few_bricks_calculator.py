"""Расчет точной позиции платформы для попадания в оставшиеся кирпичи."""

from typing import Any, Optional

from ..config import AIConfig
from ..game_state import GameState
from ..trajectory.trajectory_prediction import TrajectoryPredictor

MAX_FEW_BRICKS: int = 10
DEFAULT_BRICK_HEIGHT: int = 20
SAFE_MARGIN: int = 15
TRAJECTORY_ZONE_WIDTH: int = 150


def calculate_precise_position_for_few_bricks(
    landing_x: float,
    game_state: GameState,
    screen_width: int,
    paddle_width: int,
    config: AIConfig,
    trajectory_predictor: Optional[TrajectoryPredictor] = None,
) -> Optional[float]:
    """
    Вычисляет точную позицию платформы для попадания в оставшиеся блоки.

    Args:
        landing_x: Координата X мяча при столкновении с платформой.
        game_state: Состояние игры (содержит информацию о кирпичях).
        screen_width: Ширина экрана.
        paddle_width: Ширина платформы.
        config: Конфигурация AI.
        trajectory_predictor: Предиктор траектории мяча (опционально).

    Returns:
        Оптимизированная позиция центра платформы для попадания в ближайший
        кирпич, или None если точный расчет невозможен.
    """
    if game_state is None:
        return None

    bricks = game_state.remaining_bricks
    if not bricks or len(bricks) > MAX_FEW_BRICKS:
        return None

    paddle_position = getattr(game_state, "paddle_position", None)
    paddle_y = paddle_position.y if paddle_position is not None else 0.0
    brick_height = float(
        getattr(config.paddle, "brick_height", DEFAULT_BRICK_HEIGHT)
    )

    # Фильтруем кирпичи, доступные для удара (над платформой и не за экраном)
    available_bricks = [
        b
        for b in bricks
        if (getattr(b, "y", 0.0) + brick_height / 2) <= paddle_y
        and 0 <= getattr(b, "x", 0.0) < float(screen_width)
    ]
    if not available_bricks:
        return None

    closest_brick = min(
        available_bricks,
        key=lambda b: abs(getattr(b, "x", 0.0) - landing_x),
    )

    # Попытка предикции траектории для определения безопасной зоны
    points = (
        trajectory_predictor.predict_trajectory(game_state)
        if trajectory_predictor is not None
        else None
    )

    if points:
        midpoint_idx = min(len(points) // 2, 40)
        mid_point = points[midpoint_idx]
        if mid_point.x is not None and mid_point.y is not None:
            bricks_in_trajectory_zone = [
                b
                for b in available_bricks
                if abs(getattr(b, "x", 0.0) - mid_point.x)
                < TRAJECTORY_ZONE_WIDTH
                and (getattr(b, "y", 0.0) + brick_height / 2)
                <= mid_point.y
            ]
            for candidate in sorted(
                bricks_in_trajectory_zone,
                key=lambda b: getattr(b, "x", 0.0),
            ):
                safe_pos = _find_safe_hit_position(
                    landing_x,
                    candidate,
                    screen_width,
                    paddle_width,
                    config,
                )
                if safe_pos is not None:
                    return safe_pos

    # Фоллбэк: точная позиция для ближайшего кирпича
    return _find_safe_hit_position(
        landing_x,
        closest_brick,
        screen_width,
        paddle_width,
        config,
    )


def _find_safe_hit_position(
    landing_x: float,
    target_brick: Any,
    screen_width: int,
    paddle_width: int,
    config: AIConfig,
) -> Optional[float]:
    """
    Находит безопасную позицию платформы для попадания в кирпич.

    Args:
        landing_x: Координата X мяча при столкновении с платформой.
        target_brick: Целевой кирпич.
        screen_width: Ширина экрана.
        paddle_width: Ширина платформы.
        config: Конфигурация AI.

    Returns:
        Позиция центра платформы или None если расчет невозможен.
    """
    brick_x = getattr(target_brick, "x", None)
    if not isinstance(brick_x, (int, float)):
        return None
    if brick_x < 0 or brick_x >= screen_width:
        return None

    paddle_half_width = paddle_width / 2
    optimal_position = landing_x + (brick_x - paddle_half_width) * 0.3

    boundary_offset = float(getattr(config.paddle, "boundary_offset", 0))
    min_position = paddle_half_width + SAFE_MARGIN
    max_position = (
        screen_width - paddle_half_width - SAFE_MARGIN - boundary_offset
    )
    optimal_position = max(
        min_position, min(max_position, optimal_position)
    )

    hit_side = getattr(target_brick, "hit_side", None)
    if isinstance(hit_side, str):
        if hit_side.lower() == "top":
            optimal_position -= 3
        elif hit_side.lower() == "bottom":
            optimal_position += 2

    return round(optimal_position, 2)
