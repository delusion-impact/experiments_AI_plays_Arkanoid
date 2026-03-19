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
from ai.utils.loggers import (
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
import logging
from typing import Any

# Создаем локальный logger
_logger = logging.getLogger("reaction_metrics")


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
        separation_zone_top <= ball_y <= separation_zone_bottom and ball.vel_y > 0
    )

    # Используем атрибут экземпляра для отслеживания предыдущего состояния
    if not hasattr(integrate_with_game_state, "_last_in_zone"):
        integrate_with_game_state._last_in_zone = False

    # ДЛЯ ОТЛАДКИ: логируем информацию о состоянии зоны
    if in_separation_zone or integrate_with_game_state._last_in_zone:
        _logger.debug(
            f"[INTEGRATE] frame={frame_number}, in_zone={in_separation_zone}, last_in_zone={integrate_with_game_state._last_in_zone}, events_count={len(tracker._metrics.events)}"
        )

    # Если мяч ВХОДИТ в зону разделения
    if in_separation_zone and not integrate_with_game_state._last_in_zone:
        _logger.debug(
            f"[INTEGRATE] Ball ENTERING zone! Calling on_ball_enter_separation_zone"
        )
        tracker.on_ball_enter_separation_zone(
            ball_speed=ball_speed,
            ball_position=ball_pos,
            frame_number=frame_number,
        )

        # СРАЗУ создаём событие в списке, чтобы его можно было обновить при потере мяча
        # Это критически важно: событие должно быть доступно для on_ball_lost()
        if (
            tracker._current_event
            and tracker._current_event not in tracker._metrics.events
        ):
            tracker._metrics.events.append(tracker._current_event)
            _logger.debug(
                f"[INTEGRATE] Event created on zone ENTER! Total events: {len(tracker._metrics.events)}"
            )

        # Check if paddle is already moving or target is set - record this as immediate reaction
        current_time = time.time()
        if target_position_set and hasattr(paddle, "target_x"):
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
            if (
                tracker._current_event
                and tracker._current_event.paddle_movement_start_time == 0
            ):
                tracker._current_event.paddle_movement_start_time = current_time
                tracker._current_event.reaction_time_ms = (
                    current_time - tracker._current_event.ball_entered_zone_time
                ) * 1000

    # Если мяч ВЫХОДИТ из зоны разделения (движется к платформе)
    elif not in_separation_zone and integrate_with_game_state._last_in_zone:
        _logger.debug(f"[INTEGRATE] Ball EXITING zone!")
        # Событие уже создано при входе в зону, не нужно добавлять снова
        # Просто сбрасываем состояние для следующего цикла
        tracker._ball_in_separation_zone = False
        tracker._ball_entered_zone_time = None
        tracker._target_position_set = False
        tracker._paddle_movement_started = False
        tracker._last_target_position = None
        tracker._current_event = None

    # Если мяч входит в зону разделения (в первый раз)
    elif in_separation_zone and not integrate_with_game_state._last_in_zone:
        # Сбрасываем состояние для нового события
        tracker._ball_in_separation_zone = False
        tracker._ball_entered_zone_time = None
        tracker._target_position_set = False
        tracker._paddle_movement_started = False
        tracker._last_target_position = None
        tracker._current_event = None

        # Теперь создаём новое событие
        tracker.on_ball_enter_separation_zone(
            ball_speed=ball_speed,
            ball_position=ball_pos,
            frame_number=frame_number,
        )

    # Обновляем состояние для следующего кадра
    integrate_with_game_state._last_in_zone = in_separation_zone


# Глобальная ссылка на трекер для callback функций
_tracker_ref = None


def on_ball_intercepted(ball_x: float, ball_y: float, paddle_x: float, paddle_y: float):
    """Вызывается при успешном ударе мяча о платформу. Обновляет последнее событие."""
    global _tracker_ref
    if _tracker_ref is None:
        return

    tracker = _tracker_ref

    # Ищем последнее событие со successful_intercept=None и обновляем его
    for event in reversed(tracker._metrics.events):
        if event.successful_intercept is None:
            event.successful_intercept = True
            _logger.debug(
                f"[REACTION] Ball intercepted! Updated event to SUCCESS. Total events: {len(tracker._metrics.events)}"
            )
            return

    # Если не нашли событие с None, создаём новое (на всякий случай)
    if tracker._current_event:
        tracker._current_event.successful_intercept = True
        if tracker._current_event not in tracker._metrics.events:
            tracker._metrics.events.append(tracker._current_event)
            _logger.debug(
                f"[REACTION] Created new event on intercept. Total events: {len(tracker._metrics.events)}"
            )


def on_ball_lost_callback(
    ball_x: float, ball_y: float, paddle_x: float, paddle_y: float
):
    """Вызывается при потере мяча. Обновляет последнее событие."""
    global _tracker_ref
    if _tracker_ref is None:
        return

    tracker = _tracker_ref

    # Ищем последнее событие со successful_intercept=None и обновляем его
    for event in reversed(tracker._metrics.events):
        if event.successful_intercept is None:
            event.successful_intercept = False
            _logger.debug(
                f"[REACTION] Ball LOST! Updated event to FAIL. Total events: {len(tracker._metrics.events)}"
            )
            return

    # Если не нашли событие с None, создаём новое (на всякий случай)
    if tracker._current_event:
        tracker._current_event.successful_intercept = False
        if tracker._current_event not in tracker._metrics.events:
            tracker._metrics.events.append(tracker._current_event)
            _logger.debug(
                f"[REACTION] Created new event on loss. Total events: {len(tracker._metrics.events)}"
            )


def set_tracker_reference(tracker):
    """Устанавливает глобальную ссылку на трекер для callback функций."""
    global _tracker_ref
    _tracker_ref = tracker
    # Сбрасываем состояние отслеживания зоны при смене трекера
    if hasattr(integrate_with_game_state, "_last_in_zone"):
        integrate_with_game_state._last_in_zone = False


# Константы для совместимости с существующим кодом
SEPARATION_ZONE_TOP_DEFAULT = 200
SEPARATION_ZONE_BOTTOM_DEFAULT = 400


__all__ = _utils_all + [
    "integrate_with_game_state",
    "set_tracker_reference",
    "SEPARATION_ZONE_TOP_DEFAULT",
    "SEPARATION_ZONE_BOTTOM_DEFAULT",
]
