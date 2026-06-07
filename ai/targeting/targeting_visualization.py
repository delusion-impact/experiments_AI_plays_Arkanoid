"""
Модуль визуализации векторов прицеливания для отладки.

Рисует на экране:
- Векторы от точки падения до центра каждого блока
- Угол отскока мяча при текущей позиции платформы
- Целевой блок (выбранный TargetSelector)
"""

import math
from typing import Any, List, Optional, Tuple

try:
    import pygame
except ImportError:
    pygame = None

COLOR_TARGET_BRICK = (255, 0, 0)
COLOR_BRICK_VECTOR = (100, 200, 100)
COLOR_BOUNCE_VECTOR = (0, 255, 255)
COLOR_DOT_LANDING = (255, 255, 0)

VECTOR_DOT_RADIUS = 3
VECTOR_TIP_LENGTH = 8
VECTOR_TIP_ANGLE = 0.5


def _draw_arrow(
    screen: Any,
    start: Tuple[float, float],
    end: Tuple[float, float],
    color: Tuple[int, int, int],
    width: int = 1,
) -> None:
    if pygame is None:
        return
    pygame.draw.line(screen, color, start, end, width)
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    angle = math.atan2(dy, dx)
    tip1 = (
        end[0] - VECTOR_TIP_LENGTH * math.cos(angle - VECTOR_TIP_ANGLE),
        end[1] - VECTOR_TIP_LENGTH * math.sin(angle - VECTOR_TIP_ANGLE),
    )
    tip2 = (
        end[0] - VECTOR_TIP_LENGTH * math.cos(angle + VECTOR_TIP_ANGLE),
        end[1] - VECTOR_TIP_LENGTH * math.sin(angle + VECTOR_TIP_ANGLE),
    )
    pygame.draw.line(screen, color, end, tip1, width)
    pygame.draw.line(screen, color, end, tip2, width)


def draw_targeting_vectors(
    screen: Any,
    landing_x: float,
    paddle_top_y: float,
    bricks: List[Any],
    target_brick: Optional[Any] = None,
    target_bounce_angle: Optional[float] = None,
    paddle_width: int = 120,
    ball_speed: int = 5,
    bricks_count: int = 0,
) -> None:
    if pygame is None or screen is None:
        return
    landing_point = (int(landing_x), int(paddle_top_y))
    pygame.draw.circle(
        screen, COLOR_DOT_LANDING, landing_point, VECTOR_DOT_RADIUS + 2
    )

    for brick in bricks:
        brick_cx = getattr(brick, "x", 0) + getattr(brick, "width", 60) / 2
        brick_cy = getattr(brick, "y", 0)
        end = (int(brick_cx), int(brick_cy))

        is_target = False
        if target_brick is not None:
            tcx = (
                getattr(target_brick, "x", 0)
                + getattr(target_brick, "width", 60) / 2
            )
            tcy = getattr(target_brick, "y", 0)
            is_target = abs(brick_cx - tcx) < 1 and abs(brick_cy - tcy) < 1

        color = COLOR_TARGET_BRICK if is_target else COLOR_BRICK_VECTOR
        width = 2 if is_target else 1
        _draw_arrow(screen, landing_point, end, color, width)

        # Показываем угол вектора
        dx = brick_cx - landing_x
        dy = brick_cy - paddle_top_y
        if abs(dy) > 1:
            angle = math.atan2(dy, dx)
            label = f"{math.degrees(angle):.0f} deg"
            font_color = (255, 255, 255) if is_target else (150, 150, 150)
            if pygame.font is not None:
                try:
                    font = pygame.font.Font(None, 18)
                    text = font.render(label, True, font_color)
                    screen.blit(text, (int(brick_cx) + 5, int(brick_cy) - 10))
                except Exception:
                    pass

    # Вектор угла отскока при текущей позиции платформы
    if target_bounce_angle is not None:
        arrow_len = 100
        end_x = landing_x + arrow_len * math.cos(target_bounce_angle)
        end_y = paddle_top_y + arrow_len * math.sin(target_bounce_angle)
        _draw_arrow(
            screen,
            landing_point,
            (int(end_x), int(end_y)),
            COLOR_BOUNCE_VECTOR,
            2,
        )
