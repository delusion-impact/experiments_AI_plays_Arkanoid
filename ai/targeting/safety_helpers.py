"""
Модуль вспомогательных функций для обеспечения безопасной позиции платформы.

Содержит логику предотвращения попадания мяча в углы платформы
и проверки границ экрана.
"""

import math
from typing import Optional

from ai.config import PaddleConfig

# Константы безопасности позиционирования
SAFE_EDGE_DISTANCE: int = (
    25  # Минимальное расстояние от края платформы до точки попадания мяча
)
SAFE_SCREEN_MARGIN: int = 30


def ensure_safe_paddle_position(
    paddle_center_x: float,
    landing_x: float,
    paddle_half_width: float,
    screen_width: int,
    boundary_offset: Optional[int] = None,
) -> float:
    """
    Обеспечивает безопасную позицию платформы, предотвращая попадание мяча в углы.

    Если предсказанная точка приземления (landing_x) слишком близко к краю платформы,
    смещает позицию платформы так, чтобы мяч попадал в безопасную зону (минимум 25px от края).

    Args:
        paddle_center_x: Текущая позиция центра платформы
        landing_x: Предсказанная X-координата приземления мяча
        paddle_half_width: Половина ширины платформы
        screen_width: Ширина экрана игры
        boundary_offset: Отступ от границы экрана (если None используется дефолтный)

    Returns:
        Скорректированная позиция центра платформы
    """
    # Валидация входных параметров
    if paddle_center_x is None:
        return 0.0
    if landing_x is None:
        return paddle_center_x
    if paddle_half_width is None or paddle_half_width <= 0:
        return paddle_center_x
    if screen_width is None or screen_width <= 0:
        return paddle_center_x

    # Приведение типов и защита от некорректных значений
    try:
        paddle_center_x = float(paddle_center_x)
        landing_x = float(landing_x)
        paddle_half_width = float(paddle_half_width)
        screen_width = int(screen_width)
    except (TypeError, ValueError):
        return paddle_center_x

    safe_edge_distance = SAFE_EDGE_DISTANCE

    # Вычисляем края платформы при текущей позиции
    paddle_left_edge = paddle_center_x - paddle_half_width
    paddle_right_edge = paddle_center_x + paddle_half_width

    # Вычисляем расстояние от точки приземления до краев платформы
    distance_to_left_edge = landing_x - paddle_left_edge
    distance_to_right_edge = paddle_right_edge - landing_x

    # Если мяч попадает слишком близко к левому краю
    if distance_to_left_edge < safe_edge_distance:
        # Смещаем платформу вправо, чтобы мяч попадал в безопасную зону
        adjustment = safe_edge_distance - distance_to_left_edge
        paddle_center_x += adjustment

    # Если мяч попадает слишком близко к правому краю
    elif distance_to_right_edge < safe_edge_distance:
        # Смещаем платформу влево, чтобы мяч попадал в безопасную зону
        adjustment = safe_edge_distance - distance_to_right_edge
        paddle_center_x -= adjustment

    # Ограничиваем границами экрана
    min_position = paddle_half_width + SAFE_SCREEN_MARGIN

    if boundary_offset is None:
        boundary_offset = PaddleConfig.boundary_offset

    max_position = screen_width - paddle_half_width - boundary_offset
    paddle_center_x = max(min_position, min(max_position, paddle_center_x))

    return paddle_center_x
