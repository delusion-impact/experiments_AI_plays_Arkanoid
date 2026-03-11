"""
Модуль для оценки времени реакции платформы.

Содержит метрики для оценки скорости реакции платформы (AI или человека)
с привязкой к скорости мяча. Позволяет сравнить производительность платформы
со скоростью реакции человека.

Основные метрики:
1. Reaction Time (время реакции) - время от момента входа мяча в зону
   разделения до начала движения платформы к целевой позиции.
2. Time to Intercept (время до перехвата) - время, которое есть у платформы
   для достижения точки перехвата мяча.
3. Reaction Score (оценка реакции) - комплексная оценка, учитывающая скорость
   мяча и время реакции.
4. Relative Performance (относительная производительность) - сравнение времени
   реакции платформы с эталонным временем реакции человека.

УСТАРЕЛО: Используйте utils.logging.ReactionTimeTracker
"""

# Реэкспорт из нового модуля для обратной совместимости
from utils.logging import (
    ReactionEvent,
    ReactionMetrics,
    ReactionTimeTracker,
    create_reaction_time_tracker,
    HUMAN_REACTION_TIME_MIN_MS,
    HUMAN_REACTION_TIME_AVG_MS,
    HUMAN_REACTION_TIME_MAX_MS,
    DEFAULT_FPS,
    __all__ as _utils_all,
)

# Дополнительные функции из этого модуля (для обратной совместимости)
import time
from typing import Any


def integrate_with_game_state(
    tracker: ReactionTimeTracker,
    ball: Any,
    paddle: Any,
    separation_zone_top: int,
    separation_zone_bottom: int,
    frame_number: int,
    paddle_moving: bool,
    target_position_set: bool,
) -> None:
    """
    Интегрирует трекер с состоянием игры.
    
    Вызывается каждый кадр для обновления состояния трекера.
    """
    ball_y = ball.rect.centery
    ball_speed = ball.get_speed()
    ball_pos = (ball.rect.centerx, ball_y)
    paddle_x = paddle.rect.centerx
    
    in_separation_zone = (
        separation_zone_top <= ball_y <= separation_zone_bottom
        and ball.vel_y > 0
    )
    
    if in_separation_zone:
        tracker.on_ball_enter_separation_zone(
            ball_speed=ball_speed,
            ball_position=ball_pos,
            frame_number=frame_number,
        )
        
        if target_position_set and hasattr(paddle, 'target_x'):
            tracker.on_target_position_set(
                target_x=paddle.target_x,
                paddle_x=paddle_x,
                ball_speed=ball_speed,
            )
        
        if paddle_moving:
            tracker.on_paddle_movement_start(
                paddle_x=paddle_x,
                ball_speed=ball_speed,
                current_frame=frame_number,
            )


# Константы для совместимости с существующим кодом
SEPARATION_ZONE_TOP_DEFAULT = 200
SEPARATION_ZONE_BOTTOM_DEFAULT = 400


__all__ = _utils_all + [
    "integrate_with_game_state",
    "SEPARATION_ZONE_TOP_DEFAULT",
    "SEPARATION_ZONE_BOTTOM_DEFAULT",
]
