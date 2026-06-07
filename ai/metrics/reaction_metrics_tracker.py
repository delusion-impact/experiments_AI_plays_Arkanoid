"""
Модуль трекера времени реакции платформы.

Содержит ReactionTimeTracker — класс для отслеживания времени
реакции платформы от момента входа мяча в зону разделения до
начала движения, а также фабричную функцию create_reaction_time_tracker.
"""

from typing import Optional

import pygame  # pyright: ignore[reportMissingImports]

from .reaction_metrics_models import (
    DEFAULT_FPS,
    ReactionEvent,
    ReactionMetrics,
)
from .reaction_metrics_tracker_stats import (
    calculate_metrics as _calculate_metrics,
    print_summary as _print_summary,
)


class ReactionTimeTracker:
    """
    Трекер времени реакции платформы.

    Отслеживает время реакции платформы от момента входа мяча в зону
    разделения до начала движения. Позволяет оценить производительность
    как AI, так и человека.
    """

    def __init__(self, fps: int = DEFAULT_FPS):
        """
        Инициализирует трекер времени реакции.

        Args:
            fps: Частота кадров в секунду (по умолчанию 60)
        """
        self._fps = fps
        self._frame_time = 1.0 / fps

        # Текущее состояние отслеживания
        self._ball_in_separation_zone: bool = False
        self._ball_entered_zone_time: Optional[float] = (
            None  # Время входа в зону в мс
        )
        self._ball_entered_zone_frame: int = 0  # Номер кадра при входе в зону
        self._target_position_set: bool = False
        self._paddle_movement_started: bool = False
        self._last_ball_speed: int = 0
        self._last_ball_position: tuple = (0, 0)
        self._last_target_position: Optional[float] = None

        # Метрики за игру
        self._metrics = ReactionMetrics()

        # Текущее событие
        self._current_event: Optional[ReactionEvent] = None

    def on_ball_enter_separation_zone(
        self,
        ball_speed: int,
        ball_position: tuple,
        frame_number: int = 0,
        separation_zone_top: int = 0,
        separation_zone_bottom: int = 0,
    ) -> None:
        """
        Обработка входа мяча в зону разделения.

        Вызывается когда мяч входит в зону разделения (separation zone),
        т.е. когда платформа должна начать реагировать на мяч.

        Args:
            ball_speed: Текущая скорость мяча (пикселей за кадр)
            ball_position: Позиция мяча (x, y)
            frame_number: Номер текущего кадра
        """
        if not self._ball_in_separation_zone:
            self._ball_in_separation_zone = True
            # Используем pygame time для более точного измерения времени в игре
            self._ball_entered_zone_time = pygame.time.get_ticks()
            self._ball_entered_zone_frame = frame_number
            self._last_ball_speed = ball_speed
            self._last_ball_position = ball_position
            self._paddle_movement_started = False

            # Создаем новое событие
            self._current_event = ReactionEvent(
                ball_entered_zone_time=self._ball_entered_zone_time
                / 1000.0,  # Конвертируем в секунды для совместимости
                ball_speed=ball_speed,
                ball_position=ball_position,
                frame_number=frame_number,
            )

    def on_target_position_set(
        self,
        target_x: float,
        paddle_x: float,
        ball_speed: int,
    ) -> None:
        """
        Обработка установки целевой позиции платформы.

        Вызывается когда AI или игрок определяет точку, куда нужно
        переместить платформу для перехвата мяча.

        Args:
            target_x: Целевая позиция по оси X
            paddle_x: Текущая позиция платформы по оси X
            ball_speed: Скорость мяча
        """
        if self._ball_in_separation_zone and not self._target_position_set:
            self._target_position_set = True
            self._last_target_position = target_x

            # Вычисляем расстояние до цели
            distance = abs(target_x - paddle_x)

            # Вычисляем время до перехвата
            # time_to_intercept = distance / paddle_speed
            # Но у нас нет точной скорости платформы, используем оценку
            time_to_intercept = distance / max(ball_speed * 2, 1)

            if self._current_event:
                self._current_event.distance_to_target = distance
                self._current_event.time_to_intercept = time_to_intercept

    def on_paddle_movement_start(
        self,
        paddle_x: float,
        ball_speed: int,
        current_frame: int = 0,
    ) -> None:
        """
        Обработка начала движения платформы.

        Вызывается когда платформа начинает движение к целевой позиции.
        Это момент, когда заканчивается "время реакции".

        Args:
            paddle_x: Текущая позиция платформы по оси X
            ball_speed: Скорость мяча
            current_frame: Текущий номер кадра
        """
        if self._ball_in_separation_zone and not self._paddle_movement_started:
            # Используем pygame time для более точного измерения времени в игре
            movement_start_time = pygame.time.get_ticks()

            if self._ball_entered_zone_time is not None:
                # Вычисляем время реакции в миллисекундах
                reaction_time_ms = (
                    movement_start_time - self._ball_entered_zone_time
                )
            else:
                reaction_time_ms = 0.0

            self._paddle_movement_started = True

            if self._current_event:
                self._current_event.paddle_movement_start_time = (
                    movement_start_time / 1000.0
                )  # Конвертируем в секунды
                self._current_event.reaction_time_ms = reaction_time_ms

    def on_ball_intercepted(self, success: bool = True) -> None:
        """
        Обработка результата перехвата мяча.

        Вызывается после столкновения мяча с платформой.

        Args:
            success: True если перехват был успешным (мяч отбит)
        """
        import logging

        logger = logging.getLogger("reaction_debug")

        logger.debug(f"CALL on_ball_intercepted(success={success}) called")
        logger.debug(
            f"_current_event exists: {self._current_event is not None}"
        )

        if self._current_event:
            logger.debug(
                f"Before set: successful_intercept = {self._current_event.successful_intercept}"
            )
            self._current_event.successful_intercept = success
            logger.debug(
                f"After set: successful_intercept = {self._current_event.successful_intercept}"
            )

            self._metrics.events.append(self._current_event)
            logger.debug(
                f"✅ Event ADDED! Total events now: {len(self._metrics.events)}, success={success}"
            )

            # Проверяем добавилось ли значение правильно
            last_event = self._metrics.events[-1]
            logger.debug(
                f"Last event in array: successful_intercept = {last_event.successful_intercept}"
            )

            # Принудительно пересчитываем метрики сразу после добавления события
            self.calculate_metrics()
            logger.debug(
                f"✅ Metrics recalculated. intercept_success_rate = {self._metrics.intercept_success_rate:.1%}"
            )

            self._current_event = None
        else:
            logger.debug(f"❌ FAILED: _current_event is None!")

        # Сбрасываем состояние
        self._reset_state()

    def on_ball_lost(self) -> None:
        """
        Обработка потери мяча (мяч упал ниже платформы).

        Вызывается когда мяч не был перехвачен и упал.
        """
        import logging

        logger = logging.getLogger("reaction_debug")

        logger.debug(f"CALL on_ball_lost() called")
        logger.debug(
            f"_current_event exists: {self._current_event is not None}"
        )

        if self._current_event:
            logger.debug(f"Setting successful_intercept = False")
            self._current_event.successful_intercept = False
            self._metrics.events.append(self._current_event)
            logger.debug(
                f"✅ Event added! Total events: {len(self._metrics.events)}"
            )

            self.calculate_metrics()
            logger.debug(
                f"✅ Metrics recalculated. intercept_success_rate = {self._metrics.intercept_success_rate:.1%}"
            )

            self._current_event = None
        else:
            logger.debug(f"❌ _current_event is None!")

        # Сбрасываем состояние
        self._reset_state()

    def on_ball_bounce(self) -> None:
        """
        Обработка отскока мяча от платформы.

        Вызывается когда мяч отскакивает от платформы.
        """
        # ✅ ИСПРАВЛЕНИЕ: НЕ сбрасываем состояние здесь!
        # Сброс состояния происходит ТОЛЬКО в on_ball_intercepted и on_ball_lost
        # Этот метод оставлен для обратной совместимости
        pass

    def _reset_state(self) -> None:
        """Сбрасывает состояние отслеживания для нового цикла."""
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time = None
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_target_position = None

    def calculate_metrics(self) -> ReactionMetrics:
        self._metrics = _calculate_metrics(self._metrics.events)
        return self._metrics

    def get_metrics(self) -> ReactionMetrics:
        return self._metrics

    def reset(self) -> None:
        self._metrics = ReactionMetrics()
        self._current_event = None
        self._reset_state()

    def print_summary(self) -> None:
        if self._metrics.total_events == 0 and self._metrics.events:
            self.calculate_metrics()
        _print_summary(self._metrics)


def create_reaction_time_tracker(
    fps: int = DEFAULT_FPS,
) -> ReactionTimeTracker:
    """
    Фабричная функция для создания трекера времени реакции.

    Args:
        fps: Частота кадров в секунду

    Returns:
        ReactionTimeTracker: Настроенный трекер
    """
    return ReactionTimeTracker(fps=fps)
