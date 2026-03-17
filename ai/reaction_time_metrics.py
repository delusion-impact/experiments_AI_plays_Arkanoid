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
    # ОТЛАДКА: Записываем в лог файл
    import os
    import time
    
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs", "reaction_debug.log")
    try:
        os.makedirs(os.path.dirname(log_dir), exist_ok=True)
        with open(log_dir, "a") as f:
            f.write(f"[{time.time()}] frame={frame_number}, in_function=True\n")
    except Exception:
        pass
    
    ball_y = ball.rect.centery
    ball_speed = ball.get_speed()
    ball_pos = (ball.rect.centerx, ball_y)
    paddle_x = paddle.rect.centerx
    
    in_separation_zone = (
        separation_zone_top <= ball_y <= separation_zone_bottom
        and ball.vel_y > 0
    )
    
    # ОТЛАДКА: Записываем состояние
    try:
        with open(log_dir, "a") as f:
            f.write(f"[{time.time()}] ball_y={ball_y:.1f}, vel_y={ball.vel_y}, in_zone={in_separation_zone}\n")
    except Exception:
        pass
    
    # ОТЛАДКА: Добавляем вывод в консоль для диагностики
    print(f"[REACTION DEBUG] in_separation_zone={in_separation_zone}, ball_y={ball_y}, vel_y={ball.vel_y}")
    
    # Используем атрибут экземпляра для отслеживания предыдущего состояния
    if not hasattr(integrate_with_game_state, '_last_in_zone'):
        integrate_with_game_state._last_in_zone = False
    
    # Если мяч ВХОДИТ в зону разделения
    if in_separation_zone and not integrate_with_game_state._last_in_zone:
        print(f"[REACTION DEBUG] Calling on_ball_enter_separation_zone...")
        tracker.on_ball_enter_separation_zone(
            ball_speed=ball_speed,
            ball_position=ball_pos,
            frame_number=frame_number,
        )
        print(f"[REACTION DEBUG] on_ball_enter_separation_zone called, _current_event={tracker._current_event}")
        
        # Check if paddle is already moving or target is set - record this as immediate reaction
        current_time = time.time()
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
            # Also update the event time immediately since movement already started
            if tracker._current_event and tracker._current_event.paddle_movement_start_time == 0:
                tracker._current_event.paddle_movement_start_time = current_time
                tracker._current_event.reaction_time_ms = (current_time - tracker._current_event.ball_entered_zone_time) * 1000
                print(f"[REACTION DEBUG] Updated paddle_movement_start_time to {current_time}, reaction_time_ms={tracker._current_event.reaction_time_ms}")
    
    # Если мяч ВЫХОДИТ из зоны разделения (движется к платформе)
    elif not in_separation_zone and integrate_with_game_state._last_in_zone:
        # Мяч покинул зону - записываем событие как успешный перехват
        # (если мяч не был потерян, он будет перехвачен платформой)
        print(f"[REACTION DEBUG] Ball exiting separation zone, recording event...")
        print(f"[REACTION DEBUG] tracker._current_event at exit: {tracker._current_event}")
        
        if tracker._current_event and not tracker._current_event.successful_intercept:
            # Мяч покинул зону и движется к платформе - считаем это успешным
            tracker._current_event.successful_intercept = True
            tracker._metrics.events.append(tracker._current_event)
            print(f"[REACTION DEBUG] Event recorded on zone exit! Total events now: {len(tracker._metrics.events)}")
        
        # Сбрасываем состояние для следующего цикла
        tracker._ball_in_separation_zone = False
        tracker._ball_entered_zone_time = None
        tracker._target_position_set = False
        tracker._paddle_movement_started = False
        tracker._last_target_position = None
        tracker._current_event = None
    
    # Обновляем состояние для следующего кадра
    integrate_with_game_state._last_in_zone = in_separation_zone


# Константы для совместимости с существующим кодом
SEPARATION_ZONE_TOP_DEFAULT = 200
SEPARATION_ZONE_BOTTOM_DEFAULT = 400


__all__ = _utils_all + [
    "integrate_with_game_state",
    "SEPARATION_ZONE_TOP_DEFAULT",
    "SEPARATION_ZONE_BOTTOM_DEFAULT",
]
