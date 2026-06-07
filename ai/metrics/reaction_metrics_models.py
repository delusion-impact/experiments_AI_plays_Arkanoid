"""
Модуль с моделями данных для метрик времени реакции.

Содержит константы для сравнения с человеком и датаклассы:
- ReactionEvent: событие реакции платформы на мяч
- ReactionMetrics: агрегированные метрики реакции за игру
"""

from dataclasses import dataclass, field
from typing import List

# Константы для сравнения с человеком
# Среднее время реакции человека: ~250ms (диапазон 150-400ms)
# Время реакции спортсмена: ~150-200ms
HUMAN_REACTION_TIME_MIN_MS = 150  # Минимальное время реакции (спортсмен)
HUMAN_REACTION_TIME_AVG_MS = 250  # Среднее время реакции (обычный человек)
HUMAN_REACTION_TIME_MAX_MS = 400  # Максимальное время реакции

# FPS игры (типичное значение для pygame)
DEFAULT_FPS = 60


@dataclass
class ReactionEvent:
    """Событие реакции платформы на мяч."""

    # Время входа мяча в зону разделения (timestamp)
    ball_entered_zone_time: float = 0.0

    # Время начала движения платформы (timestamp)
    paddle_movement_start_time: float = 0.0

    # Время реакции в секундах
    reaction_time_ms: float = 0.0

    # Скорость мяча в момент входа в зону
    ball_speed: int = 0

    # Позиция мяча при входе в зону (x, y)
    ball_position: tuple = (0, 0)

    # Расстояние до целевой позиции (пиксели)
    distance_to_target: float = 0.0

    # Время до перехвата (секунды)
    time_to_intercept: float = 0.0

    # Флаг: успела ли платформа перехватить мяч
    successful_intercept: bool | None = None

    # Номер кадра
    frame_number: int = 0


@dataclass
class ReactionMetrics:
    """Агрегированные метрики реакции за игру."""

    # Количество событий реакции
    total_events: int = 0

    # Список всех событий
    events: List[ReactionEvent] = field(default_factory=list)

    # Среднее время реакции (ms)
    avg_reaction_time_ms: float = 0.0

    # Минимальное время реакции (ms)
    min_reaction_time_ms: float = float("inf")

    # Максимальное время реакции (ms)
    max_reaction_time_ms: float = 0.0

    # Стандартное отклонение времени реакции (ms)
    std_reaction_time_ms: float = 0.0

    # Средняя скорость мяча
    avg_ball_speed: float = 0.0

    # Успешность перехватов (0.0 - 1.0)
    intercept_success_rate: float = 0.0

    # Среднее время до перехвата
    avg_time_to_intercept: float = 0.0

    # Комплексная оценка реакции (0-100)
    reaction_score: float = 0.0

    # Относительная производительность к человеку (1.0 = как человек)
    relative_performance: float = 0.0

    # Оценка по шкале: отлично/хорошо/удовлетворительно/плохо
    performance_grade: str = "N/A"
