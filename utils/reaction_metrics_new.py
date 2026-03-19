"""
Метрики времени реакции.
"""

import os
import time
import json
import statistics
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional

# Константы для сравнения с человеком
HUMAN_REACTION_TIME_MIN_MS = 150
HUMAN_REACTION_TIME_AVG_MS = 250
HUMAN_REACTION_TIME_MAX_MS = 400
DEFAULT_FPS = 60


@dataclass
class ReactionEvent:
    """Событие реакции платформы на мяч."""
    ball_entered_zone_time: float = 0.0
    paddle_movement_start_time: float = 0.0
    reaction_time_ms: float = 0.0
    ball_speed: int = 0
    ball_position: tuple = (0, 0)
    distance_to_target: float = 0.0
    time_to_intercept: float = 0.0
    successful_intercept: Optional[bool] = None
    frame_number: int = 0


@dataclass
class ReactionMetrics:
    """Агрегированные метрики реакции за игру."""
    total_events: int = 0
    events: List[ReactionEvent] = field(default_factory=list)
    avg_reaction_time_ms: float = 0.0
    min_reaction_time_ms: float = float("inf")
    max_reaction_time_ms: float = 0.0
    std_reaction_time_ms: float = 0.0
    avg_ball_speed: float = 0.0
    intercept_success_rate: float = 0.0
    avg_time_to_intercept: float = 0.0
    reaction_score: float = 0.0
    relative_performance: float = 0.0
    performance_grade: str = "N/A"


class ReactionTimeTracker:
    """Трекер времени реакции платформы."""

    def __init__(self, fps: int = DEFAULT_FPS):
        self._fps = fps
        self._frame_time = 1.0 / fps
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time: Optional[float] = None
        self._ball_entered_zone_frame: int = 0
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_ball_speed: int = 0
        self._last_ball_position: tuple = (0, 0)
        self._last_target_position: Optional[float] = None
        self._metrics = ReactionMetrics()
        self._current_event: Optional[ReactionEvent] = None

    def on_ball_enter_separation_zone(
        self,
        ball_speed: int,
        ball_position: tuple,
        frame_number: int = 0,
        separation_zone_top: int = 0,
        separation_zone_bottom: int = 0,
    ) -> None:
        """Обработка входа мяча в зону разделения."""
        current_time = time.time()
        if not self._ball_in_separation_zone:
            self._ball_in_separation_zone = True
            self._ball_entered_zone_time = current_time
            self._ball_entered_zone_frame = frame_number
            self._last_ball_speed = ball_speed
            self._last_ball_position = ball_position
            self._paddle_movement_started = False

            self._current_event = ReactionEvent(
                ball_entered_zone_time=current_time,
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
        """Обработка установки целевой позиции."""
        if self._ball_in_separation_zone and not self._target_position_set:
            self._target_position_set = True
            self._last_target_position = target_x

            distance = abs(target_x - paddle_x)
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
        """Обработка начала движения платформы."""
        movement_start_time = time.time()
        if self._ball_in_separation_zone and not self._paddle_movement_started:
            if self._ball_entered_zone_time is not None:
                reaction_time_ms = (
                    movement_start_time - self._ball_entered_zone_time
                ) * 1000
            else:
                reaction_time_ms = 0.0

            self._paddle_movement_started = True

            if self._current_event:
                self._current_event.paddle_movement_start_time = movement_start_time
                self._current_event.reaction_time_ms = reaction_time_ms

    def on_ball_intercepted(self, success: bool) -> None:
        """Обработка результата перехвата мяча."""
        updated = False
        for event in reversed(self._metrics.events):
            if event.successful_intercept is None:
                event.successful_intercept = success
                updated = True
                break

        if not updated:
            if self._current_event:
                self._current_event.successful_intercept = success
                self._metrics.events.append(self._current_event)
                self._current_event = None

        self._reset_state()

    def on_ball_lost(self) -> None:
        """Обработка потери мяча."""
        updated = False
        for event in reversed(self._metrics.events):
            if event.successful_intercept is None:
                event.successful_intercept = False
                updated = True
                break

        if not updated:
            for event in reversed(self._metrics.events):
                if event.successful_intercept is not True:
                    event.successful_intercept = False
                    updated = True
                    break

        self._reset_state()

    def on_ball_bounce(self) -> None:
        """Обработка отскока мяча от платформы."""
        updated = False
        for event in reversed(self._metrics.events):
            if event.successful_intercept is None:
                event.successful_intercept = True
                updated = True
                break

        if not updated:
            if self._current_event:
                self._current_event.successful_intercept = True
                if self._current_event not in self._metrics.events:
                    self._metrics.events.append(self._current_event)
                self._current_event = None

        self._reset_state()

    def _reset_state(self) -> None:
        """Сбрасывает состояние отслеживания."""
        self._ball_in_separation_zone = False
        self._ball_entered_zone_time = None
        self._target_position_set = False
        self._paddle_movement_started = False
        self._last_target_position = None

    def calculate_metrics(self) -> ReactionMetrics:
        """Вычисляет агрегированные метрики за игру."""
        events = self._metrics.events

        if not events:
            return self._metrics

        reaction_times = [e.reaction_time_ms for e in events if e.reaction_time_ms > 0]

        if reaction_times:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = statistics.mean(reaction_times)
            self._metrics.min_reaction_time_ms = min(reaction_times)
            self._metrics.max_reaction_time_ms = max(reaction_times)

            if len(reaction_times) > 1:
                self._metrics.std_reaction_time_ms = statistics.stdev(reaction_times)
            else:
                self._metrics.std_reaction_time_ms = 0.0
        else:
            self._metrics.total_events = len(events)
            self._metrics.avg_reaction_time_ms = 0.0
            self._metrics.min_reaction_time_ms = 0.0
            self._metrics.max_reaction_time_ms = 0.0
            self._metrics.std_reaction_time_ms = 0.0

        ball_speeds = [e.ball_speed for e in events]
        if ball_speeds:
            self._metrics.avg_ball_speed = statistics.mean(ball_speeds)

        successful = sum(1 for e in events if e.successful_intercept is True)
        failed = sum(1 for e in events if e.successful_intercept is False)
        defined_events = successful + failed
        if defined_events > 0:
            self._metrics.intercept_success_rate = successful / defined_events
        else:
            self._metrics.intercept_success_rate = 0.0

        time_to_intercept_list = [
            e.time_to_intercept for e in events if e.time_to_intercept > 0
        ]
        if time_to_intercept_list:
            self._metrics.avg_time_to_intercept = statistics.mean(
                time_to_intercept_list
            )

        self._metrics.reaction_score = self._calculate_reaction_score()
        self._metrics.relative_performance = self._calculate_relative_performance()
        self._metrics.performance_grade = self._get_performance_grade()

        return self._metrics

    def _calculate_reaction_score(self) -> float:
        """Вычисляет комплексную оценку реакции (0-100)."""
        if not self._metrics.events:
            return 0.0

        defined_events = [
            e for e in self._metrics.events if e.successful_intercept is not None
        ]
        if not defined_events:
            return 0.0

        successful_count = sum(
            1 for e in defined_events if e.successful_intercept is True
        )
        failure_rate = 1.0 - (successful_count / len(defined_events))

        score = 100.0
        avg_reaction = self._metrics.avg_reaction_time_ms

        if avg_reaction > 0:
            speed_factor = max(1.0, self._metrics.avg_ball_speed / 10.0)
            ideal_reaction = HUMAN_REACTION_TIME_AVG_MS / speed_factor

            if avg_reaction > ideal_reaction:
                penalty = ((avg_reaction - ideal_reaction) / ideal_reaction) * 30
                score -= min(penalty, 30.0)

        score -= failure_rate * 40

        if self._metrics.std_reaction_time_ms > 50:
            variance_penalty = (self._metrics.std_reaction_time_ms - 50) / 50 * 10
            score -= min(variance_penalty, 10.0)

        return max(0.0, min(100.0, score))

    def _calculate_relative_performance(self) -> float:
        """Вычисляет относительную производительность."""
        if self._metrics.avg_reaction_time_ms <= 0:
            return 0.0
        return HUMAN_REACTION_TIME_AVG_MS / self._metrics.avg_reaction_time_ms

    def _get_performance_grade(self) -> str:
        """Определяет оценку производительности."""
        score = self._metrics.reaction_score
        if score >= 90:
            return "Отлично"
        elif score >= 70:
            return "Хорошо"
        elif score >= 50:
            return "Удовлетворительно"
        else:
            return "Плохо"

    def get_metrics(self) -> ReactionMetrics:
        """Возвращает текущие метрики."""
        return self._metrics

    def reset(self) -> None:
        """Сбрасывает все метрики."""
        self._metrics = ReactionMetrics()
        self._current_event = None
        self._reset_state()


# Фабричная функция
def create_reaction_time_tracker(fps: int = DEFAULT_FPS) -> ReactionTimeTracker:
    """Фабричная функция для создания трекера времени реакции."""
    return ReactionTimeTracker(fps=fps)
