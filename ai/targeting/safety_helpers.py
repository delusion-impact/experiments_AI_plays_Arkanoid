"""
Модуль вспомогательных функций для обеспечения позиции платформы
в пределах экрана.
"""

from typing import Optional

from ai.config import PaddleConfig

SAFE_SCREEN_MARGIN: int = 15


def ensure_safe_paddle_position(
    paddle_center_x: float,
    landing_x: float,
    paddle_half_width: float,
    screen_width: int,
    boundary_offset: Optional[int] = None,
) -> float:
    """Ограничивает позицию платформы границами экрана."""
    if paddle_center_x is None:
        return 0.0
    if paddle_half_width is None or paddle_half_width <= 0:
        return paddle_center_x
    if screen_width is None or screen_width <= 0:
        return paddle_center_x

    try:
        paddle_center_x = float(paddle_center_x)
        paddle_half_width = float(paddle_half_width)
        screen_width = int(screen_width)
    except (TypeError, ValueError):
        return paddle_center_x

    min_position = paddle_half_width + SAFE_SCREEN_MARGIN
    if boundary_offset is None:
        from ai.config import PaddleConfig
        boundary_offset = PaddleConfig.boundary_offset
    max_position = screen_width - paddle_half_width - boundary_offset
    return max(min_position, min(max_position, paddle_center_x))
